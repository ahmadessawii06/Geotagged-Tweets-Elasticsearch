![Geotagged Tweets: search the tweets, map the complaints. 14,485 airline tweets in Elasticsearch 9.](docs/images/hero-banner.jpg)

# 🛫 Geotagged Tweets in Elasticsearch

[![CI](https://img.shields.io/github/actions/workflow/status/ahmadessawii06/Geotagged-Tweets-Elasticsearch/ci.yml?branch=main&style=for-the-badge&label=CI&logo=githubactions&logoColor=white)](https://github.com/ahmadessawii06/Geotagged-Tweets-Elasticsearch/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/Python-3-3776AB?style=for-the-badge&logo=python&logoColor=white)
![Elasticsearch](https://img.shields.io/badge/Elasticsearch-9-005571?style=for-the-badge&logo=elasticsearch&logoColor=white)
![Kibana](https://img.shields.io/badge/Kibana-Console-0F7196?style=for-the-badge&logo=kibana&logoColor=white)
![Information Retrieval](https://img.shields.io/badge/Information-Retrieval-DB6A2C?style=for-the-badge)

> **Search the tweets. Map the complaints.** 📍

What do people complain about when they fly, and where are they when they do? A Python indexer cleans real tweets about six US airlines and loads them into Elasticsearch, then 14 questions are answered with text, statistics and map queries.

| 📄&nbsp;CSV&nbsp;rows | 🗂️&nbsp;Unique&nbsp;tweets | ✈️&nbsp;Airlines | 😠&nbsp;Negative | 📍&nbsp;With&nbsp;location | 🔎&nbsp;Questions |
| :---: | :---: | :---: | :---: | :---: | :---: |
| **14,640** | **14,485** | **6** | **9,088** | **847** | **14** |

*155 rows repeat an earlier tweet ID, so they update that tweet instead of duplicating it.*

---

## 📊 Dataset

| Attribute | Details |
| --- | --- |
| 📦&nbsp;Dataset | [Twitter US Airline Sentiment](https://www.kaggle.com/datasets/crowdflower/twitter-airline-sentiment) by CrowdFlower |
| 📅&nbsp;Period | 16 to 24 February 2015 |
| 😀&nbsp;Labels | Positive, neutral or negative, with a reason for negative tweets |
| 📍&nbsp;Coordinates | 1,019 rows, of which 164 hold the invalid `[0.0, 0.0]` |
| ⚖️&nbsp;License | CC BY-NC-SA 4.0 |

## ✨ Key Features

- 🧹 **Clean documents**: HTML entities decoded, dates in ISO 8601, empty cells left out.
- 📍 **Real locations only**: invalid coordinates and the `[0.0, 0.0]` placeholder are dropped.
- 🔁 **Safe to rerun**: the tweet ID is the document ID, so nothing is indexed twice.
- 📦 **Bulk loading**: 500 documents per request, with failures counted and reported.
- 🧪 **Dry run**: see exactly what will be sent, without a cluster.

## ⚙️ How It Works

```text
Tweets.csv → Clean each row → Bulk API → Elasticsearch index → Queries in Kibana
```

| 🏷️&nbsp;Field | Type | Used for |
| --- | --- | --- |
| `text` | `text`, English analyzer | Search that also matches word forms: *bag* finds *bags* |
| `text.std` | `text`, standard analyzer | Exact phrases such as *customer service* |
| `airline`, `hashtags`, … | `keyword` | Filters and counts |
| `created_at` | `date` | Tweets per day |
| `location` | `geo_point` | Distance, map areas and map cells |

🧠 The whole indexer is one file: [`src/tweets_indexer.py`](src/tweets_indexer.py)

## 🏆 Results

![Share of negative tweets per airline: US Airways 78%, American 72%, United 69%, Southwest 49%, Delta 43%, Virgin America 36%.](docs/images/results-banner.jpg)

| Airline | Tweets | Top complaint | Tweets about it |
| :--- | :---: | :--- | :---: |
| United | 3,822 | Customer service | 681 |
| US Airways | 2,913 | Customer service | **811** |
| American | 2,604 | Customer service | 741 |
| Southwest | 2,420 | Customer service | 391 |
| Delta | 2,222 | Late flights | 269 |
| Virgin America | 504 | Customer service | 60 |

### 🗺️ On the map

| 📍&nbsp;Where | Result |
| --- | --- |
| 🗽&nbsp;**JFK&nbsp;airport** | 83 tweets within 25 km |
| 🌆&nbsp;**Chicago&nbsp;O'Hare** | 47 tweets within 50 km |
| 🌴&nbsp;**California&nbsp;area** | 80 negative tweets, 43 of them about United |

📅 The busiest day was **22 February 2015**, with 3,073 tweets (Pacific time).

> ⚖️ **Keep in mind:** only 5.85% of the tweets have a location, so the map shows a small part of the picture.

📖 [Full Report](docs/report.pdf) · 🔎 [All Queries](queries.txt)

---

## 🚀 Getting Started

**Requirements:** Python 3 · Elasticsearch 9 and Kibana (not needed for the dry run)

### 1️⃣ Clone and install

```bash
git clone https://github.com/ahmadessawii06/Geotagged-Tweets-Elasticsearch.git
cd Geotagged-Tweets-Elasticsearch
pip install -r requirements.txt
```

### 2️⃣ Try it without a cluster

```bash
python src/tweets_indexer.py --csv data/sample_tweets.csv --dry-run preview.ndjson
```

```text
Rows read: 5, skipped: 0, with valid coordinates: 2
Bulk body written to preview.ndjson
```

### 3️⃣ Index the full dataset

Download [`Tweets.csv`](https://huggingface.co/datasets/osanseviero/twitter-airline-sentiment/resolve/main/Tweets.csv) (3.4 MB) into the project folder, then:

```bash
python src/tweets_indexer.py --csv Tweets.csv --user elastic --password "<your-password>" --recreate
```

> ⚠️ `--recreate` deletes the existing `tweets` index first.

<details>
<summary><b>🔐 HTTPS or an API key</b></summary>

For HTTPS add `--es-url https://localhost:9200 --ca-cert <path>/http_ca.crt`. To use an API key, replace the user and password with `--api-key`.

</details>

### 4️⃣ Ask a question

Paste any request from [`queries.txt`](queries.txt) into Kibana → Dev Tools → Console. This one counts the tweets that have a location:

```text
GET /tweets/_count
{"query":{"term":{"has_location":true}}}
```

🎉 The answer is 847.

### 5️⃣ Run the tests

```bash
pip install pytest
pytest
```

## 📁 Project Structure

```text
Geotagged-Tweets-Elasticsearch/
├── src/            # tweets_indexer.py
├── tests/          # Test suite, no cluster needed
├── data/           # Five sample rows
├── docs/           # Report and images
├── assignment/     # Original brief and starter code
└── queries.txt     # Q1 to Q14 in Kibana Console format
```

---

## 👥 Credits

| | |
| --- | --- |
| 🧠&nbsp;**My&nbsp;work** | Mapping, cleaning, bulk indexing, queries and report |
| 🎓&nbsp;**Starter&nbsp;code** | Command line, connection and dry run: [`assignment/`](assignment) |

Found it useful? Leave a ⭐ [on the repo](https://github.com/ahmadessawii06/Geotagged-Tweets-Elasticsearch), or [report a bug or an idea](https://github.com/ahmadessawii06/Geotagged-Tweets-Elasticsearch/issues).
