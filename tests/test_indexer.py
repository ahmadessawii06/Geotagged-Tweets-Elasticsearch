import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

import tweets_indexer as indexer

SAMPLE = ROOT / "data" / "sample_tweets.csv"


def index_csv(path):
    stats = {"read": 0, "skipped": 0, "with_location": 0}
    return list(indexer.generate_actions(path, "tweets", stats)), stats


@pytest.mark.parametrize(
    "value",
    [None, "", "[0.0, 0.0]", "[91.0, 0.0]", "[0.0, 181.0]", "[40.7]", "[a, b]", "[nan, 1]"],
)
def test_invalid_coordinates_are_dropped(value):
    assert indexer.parse_coord(value) is None


def test_valid_coordinates_become_lat_lon():
    assert indexer.parse_coord("[40.748, -73.992]") == {"lat": 40.748, "lon": -73.992}


def test_date_becomes_iso_8601():
    assert indexer.parse_date("2015-02-24 11:35:52 -0800") == "2015-02-24T11:35:52-08:00"
    assert indexer.parse_date("yesterday") is None


def test_sample_file_counts():
    actions, stats = index_csv(SAMPLE)
    assert len(actions) == 5
    assert stats == {"read": 5, "skipped": 0, "with_location": 2}


def test_documents_are_clean():
    actions, _ = index_csv(SAMPLE)
    docs = [action["_source"] for action in actions]

    assert all(a["_id"] == a["_source"]["tweet_id"] for a in actions)
    assert all(value not in (None, "", []) for doc in docs for value in doc.values())
    assert docs[3]["hashtags"] == ["noair", "vx358"]
    assert docs[4]["text"].endswith("FLL->SFO")
    assert docs[4]["has_location"] is False
    assert "location" not in docs[4]


def test_documents_fit_the_strict_mapping():
    actions, _ = index_csv(SAMPLE)
    fields = set(indexer.INDEX_MAPPINGS["properties"])
    assert all(set(action["_source"]) <= fields for action in actions)


def test_bad_rows_are_skipped(tmp_path):
    csv_file = tmp_path / "bad.csv"
    csv_file.write_text("tweet_id,text,retweet_count\n,no id,0\n1,bad count,x\n2,ok,3\n")
    actions, stats = index_csv(csv_file)
    assert [action["_id"] for action in actions] == ["2"]
    assert stats["skipped"] == 2


def test_every_query_has_a_valid_json_body():
    lines = (ROOT / "queries.txt").read_text(encoding="utf-8").splitlines()
    bodies = [json.loads(line) for line in lines if line.startswith("{")]
    requests = [line for line in lines if line.startswith("GET ")]
    assert len(bodies) == len(requests) == 15  # Q1 has two parts
