#!/usr/bin/env python3
"""Utility script to manage used topics tracking."""
import argparse
from datetime import datetime, timedelta
import json
import os


USED_TOPICS_FILE = "_data/used_topics.json"


def load_topics():
    """Load used topics from file."""
    if not os.path.exists(USED_TOPICS_FILE):
        return {}
    with open(USED_TOPICS_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def save_topics(topics):
    """Save topics to file."""
    os.makedirs(os.path.dirname(USED_TOPICS_FILE) or ".", exist_ok=True)
    with open(USED_TOPICS_FILE, "w", encoding="utf-8") as f:
        json.dump(topics, f, indent=2, ensure_ascii=False)


def list_topics(topics):
    """List all used topics."""
    if not topics:
        print("📋 No used topics found")
        return

    print(f"\n📋 Used Topics ({len(topics)}):")
    print("=" * 80)

    sorted_topics = sorted(
        topics.items(), key=lambda x: x[1].get("date", ""), reverse=True
    )
    for i, (key, data) in enumerate(sorted_topics, 1):
        title = data.get("title", key)
        date = data.get("date", "Unknown")
        permalink = data.get("permalink", "N/A")
        try:
            dt = datetime.fromisoformat(date)
            date_str = dt.strftime("%Y-%m-%d %H:%M")
            age_str = f"({(datetime.now() - dt).days}d ago)"
        except Exception:
            date_str = date
            age_str = ""
        print(f"\n{i}. {title[:70]}")
        print(f"   Permalink: {permalink}")
        print(f"   Date: {date_str} {age_str}")


def clean_old_topics(topics, days=30):
    """Remove topics older than specified days."""
    cutoff_str = (datetime.now() - timedelta(days=days)).isoformat()
    original_count = len(topics)
    topics = {k: v for k, v in topics.items() if v.get("date", "") > cutoff_str}
    print(f"🧹 Cleaned {original_count - len(topics)} topics older than {days} days")
    print(f"📊 Remaining topics: {len(topics)}")
    return topics


def main():
    parser = argparse.ArgumentParser(description="Manage used topics for blog generator")
    parser.add_argument("action", choices=["list", "clean", "clear", "stats"])
    parser.add_argument("--days", type=int, default=30)
    args = parser.parse_args()

    topics = load_topics()
    if args.action == "list":
        list_topics(topics)
    elif args.action == "clean":
        save_topics(clean_old_topics(topics, args.days))
    elif args.action == "clear":
        if os.path.exists(USED_TOPICS_FILE):
            os.remove(USED_TOPICS_FILE)
        print("✅ All topics cleared!")
    elif args.action == "stats":
        print(f"Total tracked topics: {len(topics)}")


if __name__ == "__main__":
    main()
