# Market Research Data Collector

Open source tool for collecting market research data from Reddit and Hacker News.

## Setup

```bash
pip install -r requirements.txt
```

## Environment Variables

```bash
# Reddit API (get from https://www.reddit.com/prefs/apps)
export REDDIT_CLIENT_ID=your_client_id
export REDDIT_CLIENT_SECRET=your_client_secret
```

## Usage

```bash
python scrape.py
python validate_raw.py
```

## Data Sources

- Reddit (via PRAW)
- Hacker News (via Algolia API)

## License

MIT