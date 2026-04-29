"""
Raw Data Validator
Quality check for scraped data.
"""

import json
import os
import sys

RAW_DIR = os.path.join(os.path.dirname(__file__), "..", "data", "raw")

MIN_POSTS_PER_SOURCE = 10
MIN_AVG_SCORE = 2
PAIN_POINT_KEYWORDS = [
    "hate", "frustrated", "annoying", "sucks", "broken", "problem",
    "difficult", "hard", "worst", "terrible", "waste", "missing",
    "impossible", "awful", "disappointed", "unusable", "confusing",
    "slow", "bug", "crash", "fail", "wrong", "costly", "expensive",
    "overpriced", "rip off", "scam",
]
SPAM_KEYWORDS = [
    "buy now", "click here", "free money", "make money fast",
    "work from home", "earn $", "limited time offer",
]


def check_file(filepath):
    errors = []
    warnings = []

    if not os.path.exists(filepath):
        return [f"File not found: {filepath}"], []

    with open(filepath, "r", encoding="utf-8") as f:
        try:
            data = json.load(f)
        except json.JSONDecodeError as e:
            return [f"Invalid JSON: {e}"], []

    slug = data.get("slug", "unknown")
    print(f"\n{'='*50}")
    print(f"Validating: {slug}")
    print(f"{'='*50}")

    reddit_posts = data.get("reddit_posts", [])
    hn_stories = data.get("hn_stories", [])

    print(f"  Reddit posts: {len(reddit_posts)}")
    print(f"  HN stories: {len(hn_stories)}")

    if len(reddit_posts) < MIN_POSTS_PER_SOURCE:
        errors.append(f"Reddit: only {len(reddit_posts)} posts (min {MIN_POSTS_PER_SOURCE})")
    if len(hn_stories) < MIN_POSTS_PER_SOURCE:
        errors.append(f"HN: only {len(hn_stories)} stories (min {MIN_POSTS_PER_SOURCE})")

    if reddit_posts:
        scores = [p.get("score", 0) for p in reddit_posts]
        avg_score = sum(scores) / len(scores)
        max_score = max(scores)
        print(f"  Reddit avg score: {avg_score:.1f} (max: {max_score})")

        if avg_score < MIN_AVG_SCORE:
            errors.append(f"Reddit avg score too low: {avg_score:.1f}")
        if max_score < 5:
            warnings.append("All Reddit posts have low scores — may be noise")

    pain_found = 0
    for post in reddit_posts[:20]:
        title = post.get("title", "").lower()
        text = post.get("selftext", "").lower()
        combined = title + " " + text
        if any(kw in combined for kw in PAIN_POINT_KEYWORDS):
            pain_found += 1

    pain_ratio = pain_found / min(len(reddit_posts), 20)
    print(f"  Pain point ratio: {pain_ratio:.0%} ({pain_found}/{min(len(reddit_posts), 20)} posts)")

    if pain_ratio < 0.3:
        errors.append(f"Too few pain points: {pain_ratio:.0%} (expected >30%)")

    spam_count = sum(1 for p in reddit_posts if any(kw in p.get("title", "").lower() for kw in SPAM_KEYWORDS))
    spam_ratio = spam_count / max(len(reddit_posts), 1)
    print(f"  Spam ratio: {spam_ratio:.0%}")
    if spam_ratio > 0.1:
        warnings.append(f"Possible spam: {spam_ratio:.0%} of posts")

    empty_count = sum(1 for p in reddit_posts if not p.get("selftext", "").strip())
    empty_ratio = empty_count / max(len(reddit_posts), 1)
    print(f"  Empty selftext: {empty_ratio:.0%}")
    if empty_ratio > 0.8:
        errors.append(f"Most posts have no selftext: {empty_ratio:.0%}")

    return errors, warnings


def main():
    print("=" * 60)
    print("Raw Data Validator")
    print("=" * 60)

    if not os.path.exists(RAW_DIR):
        print(f"ERROR: Raw data directory not found: {RAW_DIR}")
        print("Run scrape.py first.")
        sys.exit(1)

    files = [f for f in os.listdir(RAW_DIR) if f.endswith(".json")]

    if not files:
        print(f"ERROR: No JSON files in {RAW_DIR}")
        print("Run scrape.py first.")
        sys.exit(1)

    print(f"Found {len(files)} niche files to validate\n")

    all_passed = True
    total_errors = []

    for filename in files:
        filepath = os.path.join(RAW_DIR, filename)
        errors, warnings = check_file(filepath)

        if warnings:
            print(f"  WARNINGS:")
            for w in warnings:
                print(f"    - {w}")

        if errors:
            print(f"  ERRORS:")
            for e in errors:
                print(f"    - {e}")
            all_passed = False
            total_errors.extend(errors)
        else:
            print(f"  PASSED")

    print("\n" + "=" * 60)
    if all_passed:
        print("ALL CHECKS PASSED")
    else:
        print(f"VALIDATION FAILED — {len(total_errors)} error(s) found")
    print("=" * 60)

    return 0 if all_passed else 1


if __name__ == "__main__":
    sys.exit(main())