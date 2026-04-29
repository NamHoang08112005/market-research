"""
Market Research Data Collector
Collects data from Reddit and Hacker News for research purposes.
"""

import json
import os
import time
from datetime import datetime

import praw
import requests

NICHE_SLUGS = {
    "local-database-gui-log-viewer": {
        "name": "Local Database GUI / Log Viewer",
        "reddit_keywords": [
            "sqlite gui mac windows",
            "postgresql gui client",
            "local database viewer developer",
            "log file analyzer devops",
            "database management tool programmers",
        ],
        "reddit_subreddits": ["devops", "programming", "python", "vscode"],
        "hn_keywords": ["database", "sqlite", "postgresql", "devtools", "log viewer"],
        "negative_keywords": ["enterprise", "cloud hosted", "saas platform"],
    },
    "ats-startups-under-10": {
        "name": "ATS for companies < 10 people",
        "reddit_keywords": [
            "hiring software startup small team",
            "ats affordable indie hacker",
            "recruiting tools small business cheap",
            "hiring pipeline early stage startup",
            "applicant tracking indie hacker",
        ],
        "reddit_subreddits": ["startups", "recruiting", "entrepreneur", "smallbusiness", "SaaS"],
        "hn_keywords": ["hiring", "recruiting", "startup hiring", "recruitment"],
        "negative_keywords": ["enterprise", "fortune 500", "billion dollar", "job posting"],
    },
    "client-portals-freelancer-agency": {
        "name": "Client Portals for Freelancer/Agency",
        "reddit_keywords": [
            "client file sharing freelance",
            "project portal agency client",
            "client communication tools freelancers",
            "document sharing clients contractors",
            "client dashboard freelancers agencies",
        ],
        "reddit_subreddits": ["freelance", "webdev", "graphic_design", "digitalnomad", "projectmanagement"],
        "hn_keywords": ["freelance", "client portal", "project management", "agency"],
        "negative_keywords": ["enterprise", "sharepoint", "google workspace"],
    },
    "adhd-focus-apps": {
        "name": "ADHD Focus Apps",
        "reddit_keywords": [
            "adhd productivity app",
            "focus timer app for adhd",
            "time blocking adhd tools",
            "adhd task management phone",
            "attention focus app neurodivergent",
        ],
        "reddit_subreddits": ["adhd", "productivity", "getDisciplined", "Neurodiversity"],
        "hn_keywords": ["focus app", "productivity", "adhd", "time blocking"],
        "negative_keywords": ["enterprise", "corporate", "big company"],
    },
}

OUTPUT_DIR = os.path.join(os.path.dirname(__file__), "..", "data", "raw")
os.makedirs(OUTPUT_DIR, exist_ok=True)


def init_reddit():
    reddit = praw.Reddit(
        client_id=os.environ.get("REDDIT_CLIENT_ID"),
        client_secret=os.environ.get("REDDIT_CLIENT_SECRET"),
        user_agent="DataCollectorResearch/1.0",
    )
    return reddit


def scrape_reddit(reddit, niche_config, max_results_per_keyword=30):
    results = []
    keywords = niche_config["reddit_keywords"]
    negative_filters = niche_config.get("negative_keywords", [])

    for keyword in keywords:
        try:
            pain_queries = [
                f'"{keyword}" problems',
                f'"{keyword}" sucks',
                f'"{keyword}" hate',
                f'"{keyword}" broken',
                f'"{keyword}" alternatives',
            ]

            for query in pain_queries:
                full_query = query
                if negative_filters:
                    neg_clause = " ".join([f"-{f}" for f in negative_filters])
                    full_query = f"{query} {neg_clause}"

                search_results = reddit.subreddit("all").search(
                    full_query, sort="relevance", time_filter="year", limit=max_results_per_keyword
                )

                for post in search_results:
                    if post.score < 3:
                        continue
                    if any(job_word in post.title.lower() for job_word in ["hiring", "job", "career", "resume", "interview"]):
                        continue

                    results.append(
                        {
                            "source": "reddit",
                            "post_id": post.id,
                            "title": post.title,
                            "url": post.url,
                            "score": post.score,
                            "num_comments": post.num_comments,
                            "subreddit": post.subreddit.display_name,
                            "created_utc": post.created_utc,
                            "selftext": post.selftext[:500] if post.selftext else "",
                            "query_used": query,
                            "scraped_at": datetime.utcnow().isoformat(),
                        }
                    )

                time.sleep(1)

        except Exception as e:
            print(f"  Error scraping Reddit for '{keyword}': {e}")

    return results


def scrape_hn(niche_config, max_results=30):
    results = []
    keywords = niche_config["hn_keywords"]
    negative_filters = niche_config.get("negative_keywords", [])

    for keyword in keywords:
        try:
            for kw in [keyword, f"{keyword} startup", f"{keyword} indie"]:
                url = "https://hn.algolia.com/api/v1/search"
                params = {
                    "query": kw,
                    "tags": "story",
                    "numericFilters": "created_at_i>1704067200",
                    "hitsPerPage": max_results,
                }
                resp = requests.get(url, params=params, timeout=15)
                if resp.status_code == 200:
                    data = resp.json()
                    for hit in data.get("hits", []):
                        title = hit.get("title", "").lower()
                        if any(neg in title for neg in negative_filters):
                            continue

                        results.append(
                            {
                                "source": "hackernews",
                                "object_id": hit.get("objectID"),
                                "title": hit.get("title"),
                                "url": hit.get("url") or f"https://news.ycombinator.com/item?id={hit.get('objectID')}",
                                "points": hit.get("points", 0),
                                "num_comments": hit.get("num_comments", 0),
                                "author": hit.get("author"),
                                "created_at": hit.get("created_at"),
                                "keyword_used": kw,
                                "scraped_at": datetime.utcnow().isoformat(),
                            }
                        )

                time.sleep(1)

        except Exception as e:
            print(f"  Error scraping HN for '{keyword}': {e}")

    return results


def main():
    print("=" * 60)
    print("Market Research Data Collector")
    print("=" * 60)

    if not os.environ.get("REDDIT_CLIENT_ID"):
        print("WARNING: REDDIT_CLIENT_ID not set. Reddit scraping skipped.")
        print("  Set via: export REDDIT_CLIENT_ID=your_id")
        print("  Get credentials at: https://www.reddit.com/prefs/apps")
        reddit = None
    else:
        reddit = init_reddit()
        print("Reddit: initialized")

    for slug, config in NICHE_SLUGS.items():
        print(f"\n--- Scraping: {config['name']} ---")
        niche_data = {
            "slug": slug,
            "name": config["name"],
            "scraped_at": datetime.utcnow().isoformat(),
            "reddit_posts": [],
            "hn_stories": [],
        }

        if reddit:
            print("  Reddit: scraping...")
            niche_data["reddit_posts"] = scrape_reddit(reddit, config)
            print(f"  Reddit: collected {len(niche_data['reddit_posts'])} posts")
        else:
            print("  Reddit: skipped (no credentials)")

        print("  HN: scraping...")
        niche_data["hn_stories"] = scrape_hn(config)
        print(f"  HN: collected {len(niche_data['hn_stories'])} stories")

        output_path = os.path.join(OUTPUT_DIR, f"{slug}.json")
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(niche_data, f, indent=2, ensure_ascii=False)
        print(f"  Saved: {output_path}")

    print("\n" + "=" * 60)
    print("Scraping complete.")
    print("=" * 60)


if __name__ == "__main__":
    main()