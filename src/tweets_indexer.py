#!/usr/bin/env python3
"""
tweets_indexer.py

Reads the "Twitter US Airline Sentiment" CSV (Tweets.csv), cleans each row,
and bulk-inserts the tweets into an Elasticsearch 9.x index with a geo_point field.

Usage examples (Bash/Zsh):

    pip install "elasticsearch>=9,<10"

    # start-local / Docker Compose setup (plain HTTP on localhost)
    python src/tweets_indexer.py --csv Tweets.csv --es-url http://localhost:9200 \
        --user elastic --password "$ES_LOCAL_PASSWORD" --recreate

    # API key instead of a password
    python src/tweets_indexer.py --csv Tweets.csv --api-key "$ES_LOCAL_API_KEY" --recreate

    # native install (HTTPS with the auto-generated CA certificate)
    python src/tweets_indexer.py --csv Tweets.csv --es-url https://localhost:9200 \
        --user elastic --password "$ELASTIC_PASSWORD" \
        --ca-cert /path/to/elasticsearch-9.5.5/config/certs/http_ca.crt --recreate

    # no cluster needed: write the bulk body to a file to inspect it
    python src/tweets_indexer.py --csv Tweets.csv --dry-run bulk_preview.ndjson
"""

import argparse
import csv
import html
import json
import re
import sys
from datetime import datetime

from elasticsearch import Elasticsearch, helpers

INDEX_SETTINGS = {
    "number_of_shards": 1,
    "number_of_replicas": 0,  # single-node learning cluster
}

INDEX_MAPPINGS = {
    "dynamic": "strict",
    "properties": {
        "tweet_id": {"type": "keyword"},
        # "english" stems words for search; "std" keeps them intact for exact phrases
        "text": {
            "type": "text",
            "analyzer": "english",
            "fields": {"std": {"type": "text", "analyzer": "standard"}},
        },
        "airline": {"type": "keyword"},
        "airline_sentiment": {"type": "keyword"},
        "airline_sentiment_confidence": {"type": "float"},
        "negativereason": {"type": "keyword"},
        "negativereason_confidence": {"type": "float"},
        "user_name": {"type": "keyword"},
        "retweet_count": {"type": "integer"},
        "created_at": {"type": "date"},
        "user_location": {
            "type": "text",
            "fields": {"keyword": {"type": "keyword", "ignore_above": 256}},
        },
        "user_timezone": {"type": "keyword"},
        "hashtags": {"type": "keyword"},
        "mentions": {"type": "keyword"},
        "location": {"type": "geo_point"},
        "has_location": {"type": "boolean"},
    },
}

HASHTAG_RE = re.compile(r"#(\w+)")
MENTION_RE = re.compile(r"@(\w+)")


def clean(value):
    """Return None for empty CSV cells, otherwise the stripped string."""
    if value is None:
        return None
    value = value.strip()
    return value or None


def to_float(value):
    value = clean(value)
    return float(value) if value is not None else None


def to_int(value):
    value = clean(value)
    return int(value) if value is not None else None


def parse_coord(value):
    """'[40.748, -73.992]' -> {'lat': 40.748, 'lon': -73.992}.

    Returns None for empty cells, unparsable text, out-of-range values and the
    placeholder [0.0, 0.0] that appears in the dataset.
    """
    value = clean(value)

    if value is None:
        return None

    try:
        parts = value.strip("[]").split(",")

        if len(parts) != 2:
            return None

        lat = float(parts[0].strip())
        lon = float(parts[1].strip())

        if not (-90 <= lat <= 90 and -180 <= lon <= 180):
            return None

        if lat == 0.0 and lon == 0.0:
            return None

        return {"lat": lat, "lon": lon}

    except (ValueError, TypeError):
        return None


def parse_date(value):
    """'2015-02-24 11:35:52 -0800' -> '2015-02-24T11:35:52-08:00' (ISO 8601)."""
    value = clean(value)

    if value is None:
        return None

    try:
        return datetime.strptime(value, "%Y-%m-%d %H:%M:%S %z").isoformat()
    except ValueError:
        return None


def row_to_doc(row):
    """Convert one CSV row (dict) into the document stored in Elasticsearch."""
    text = html.unescape(clean(row.get("text")) or "")

    hashtags = sorted({tag.lower() for tag in HASHTAG_RE.findall(text)})

    mentions = sorted({mention.lower() for mention in MENTION_RE.findall(text)})

    location = parse_coord(row.get("tweet_coord"))

    doc = {
        "tweet_id": clean(row.get("tweet_id")),
        "text": text,
        "airline": clean(row.get("airline")),
        "airline_sentiment": clean(row.get("airline_sentiment")),
        "airline_sentiment_confidence": to_float(
            row.get("airline_sentiment_confidence")
        ),
        "negativereason": clean(row.get("negativereason")),
        "negativereason_confidence": to_float(row.get("negativereason_confidence")),
        "user_name": clean(row.get("name")),
        "retweet_count": to_int(row.get("retweet_count")),
        "created_at": parse_date(row.get("tweet_created")),
        "user_location": clean(row.get("tweet_location")),
        "user_timezone": clean(row.get("user_timezone")),
        "hashtags": hashtags,
        "mentions": mentions,
        "location": location,
        "has_location": location is not None,
    }

    return {
        key: value
        for key, value in doc.items()
        if value is not None and value != [] and value != ""
    }


def generate_actions(csv_path, index_name, stats):
    """Yield one bulk action per tweet. The tweet id is used as the document _id,
    so running the indexer twice updates documents instead of duplicating them."""
    with open(csv_path, "r", encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)

        for row in reader:
            stats["read"] += 1

            try:
                doc = row_to_doc(row)

                tweet_id = doc.get("tweet_id")

                if not tweet_id:
                    stats["skipped"] += 1
                    continue

                if doc.get("has_location"):
                    stats["with_location"] += 1

                yield {
                    "_op_type": "index",
                    "_index": index_name,
                    "_id": tweet_id,
                    "_source": doc,
                }

            except (ValueError, TypeError, KeyError) as error:
                stats["skipped"] += 1
                print(f"Skipping row {stats['read']}: {error}", file=sys.stderr)


def connect(args):
    kwargs = {"request_timeout": 60}
    if args.api_key:
        kwargs["api_key"] = args.api_key
    elif args.user:
        kwargs["basic_auth"] = (args.user, args.password or "")
    if args.ca_cert:
        kwargs["ca_certs"] = args.ca_cert
    es = Elasticsearch(args.es_url, **kwargs)
    info = es.info()
    print(
        f"Connected to cluster '{info['cluster_name']}', Elasticsearch {info['version']['number']}"
    )
    return es


def prepare_index(es, index_name, recreate):
    if recreate and es.indices.exists(index=index_name):
        es.indices.delete(index=index_name)
        print(f"Deleted index '{index_name}'")

    if not es.indices.exists(index=index_name):
        es.indices.create(
            index=index_name, settings=INDEX_SETTINGS, mappings=INDEX_MAPPINGS
        )
        print(f"Created index '{index_name}'")
    else:
        print(f"Index '{index_name}' already exists")


def dry_run(args):
    stats = {"read": 0, "skipped": 0, "with_location": 0}
    with open(args.dry_run, "w", encoding="utf-8") as out:
        for action in generate_actions(args.csv, args.index, stats):
            out.write(
                json.dumps(
                    {"index": {"_index": action["_index"], "_id": action["_id"]}}
                )
                + "\n"
            )
            out.write(json.dumps(action["_source"], ensure_ascii=False) + "\n")
    print(
        f"Rows read: {stats['read']}, skipped: {stats['skipped']}, "
        f"with valid coordinates: {stats['with_location']}"
    )
    print(f"Bulk body written to {args.dry_run}")


def main():
    p = argparse.ArgumentParser(
        description="Bulk-index geotagged airline tweets into Elasticsearch."
    )
    p.add_argument("--csv", required=True, help="path to Tweets.csv")
    p.add_argument("--index", default="tweets", help="index name (default: tweets)")
    p.add_argument("--es-url", default="http://localhost:9200")
    p.add_argument("--user", help="user name for basic authentication, e.g. elastic")
    p.add_argument("--password")
    p.add_argument("--api-key", help="encoded API key (alternative to user/password)")
    p.add_argument("--ca-cert", help="CA certificate for HTTPS (native installs)")
    p.add_argument(
        "--chunk-size", type=int, default=500, help="documents per bulk request"
    )
    p.add_argument(
        "--recreate", action="store_true", help="delete and recreate the index first"
    )
    p.add_argument(
        "--dry-run",
        metavar="FILE",
        help="write the bulk body to FILE instead of indexing",
    )
    args = p.parse_args()

    if args.dry_run:
        dry_run(args)
        return

    es = connect(args)
    prepare_index(es, args.index, args.recreate)

    stats = {"read": 0, "skipped": 0, "with_location": 0}
    indexed, failed = 0, 0
    actions = generate_actions(args.csv, args.index, stats)

    for success, info in helpers.streaming_bulk(
        es,
        actions,
        chunk_size=args.chunk_size,
        raise_on_error=False,
        raise_on_exception=False,
    ):
        if success:
            indexed += 1
        else:
            failed += 1

            if failed <= 5:
                print(f"Failed document: {info}")

    es.indices.refresh(index=args.index)
    count = es.count(index=args.index)["count"]
    print(
        f"Rows read: {stats['read']}, skipped: {stats['skipped']}, "
        f"indexed: {indexed}, failed: {failed}, with valid coordinates: {stats['with_location']}"
    )
    print(f"Documents now in '{args.index}': {count}")


if __name__ == "__main__":
    main()
