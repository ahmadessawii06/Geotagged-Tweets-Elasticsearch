# 🛫 Geotagged Tweets in Elasticsearch

[![CI](https://img.shields.io/github/actions/workflow/status/ahmadessawii06/Geotagged-Tweets-Elasticsearch/ci.yml?branch=main&style=for-the-badge&label=CI&logo=githubactions&logoColor=white)](https://github.com/ahmadessawii06/Geotagged-Tweets-Elasticsearch/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/Python-3-3776AB?style=for-the-badge&logo=python&logoColor=white)
![Elasticsearch 9](https://img.shields.io/badge/Elasticsearch-9-005571?style=for-the-badge&logo=elasticsearch&logoColor=white)

> **What do people complain about when they fly, and where are they when they do?** 🔎

A Python indexer that cleans 14,640 real tweets about six US airlines and loads them into Elasticsearch, plus 14 tasks answered with full-text, aggregation and geographic queries.

| 📄&nbsp;CSV&nbsp;rows | 🗂️&nbsp;Unique&nbsp;tweets | 😠&nbsp;Negative | 📍&nbsp;With&nbsp;location |
| :---: | :---: | :---: | :---: |
| **14,640** | **14,485** | **9,088** | **847** |

*155 rows repeat an earlier tweet ID, so they update that tweet instead of duplicating it.*

---

## ✨ Key Features

- 🧹 **Clean documents**: HTML entities decoded, dates in ISO 8601, empty cells left out.
- 📍 **Real locations only**: invalid coordinates and the `[0.0, 0.0]` placeholder are dropped.
- 🔁 **Safe to rerun**: the tweet ID is the document ID, so nothing is indexed twice.
- 📦 **Bulk loading**: 500 documents per request, with failures counted and reported.
- 🧪 **Dry run**: inspect the exact bulk body without a cluster.

## 🏆 Results

| Airline | Tweets | Negative | Top complaint |
| :--- | :---: | :---: | :--- |
| United | 3,822 | 69% | Customer service |
| US Airways | 2,913 | 78% | Customer service |
| American | 2,604 | 72% | Customer service |
| Southwest | 2,420 | 49% | Customer service |
| Delta | 2,222 | 43% | Late flights |
| Virgin America | 504 | 36% | Customer service |

- 📅 **Busiest day:** 22 February 2015, with 3,073 tweets (Pacific time)
- 🗽 **Near JFK:** 83 tweets within 25 km
- 🌴 **In a box around California:** 80 negative tweets, 43 of them about United

📖 [Full Report](docs/report.pdf) · 🔎 [All Queries](queries.txt)
