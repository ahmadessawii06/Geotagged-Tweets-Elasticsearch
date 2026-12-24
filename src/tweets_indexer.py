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

from datetime import datetime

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
