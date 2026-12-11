"""Fetch trending Elon Musk, Tesla, SpaceX, and xAI topics from Google News"""
from datetime import datetime, timedelta
from email.utils import parsedate_to_datetime
import json
import os
import random
import re
import time
import xml.etree.ElementTree as ET

import requests

from article_generator import TEXT_MODEL, _get_client


class GoogleNewsFetcher:
    """Fetch and process trending news about Elon Musk and his companies."""

    def __init__(self, used_topics_file="_data/used_topics.json"):
        self.base_url = "https://news.google.com/rss/search"
        self.headers = {
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/120.0.0.0 Safari/537.36"
            )
        }
        self.used_topics_file = used_topics_file
        self.used_topics = self._load_used_topics()

    def _load_used_topics(self):
        """Load previously used topics from JSON file (keeping last 30 days)."""
        if os.path.exists(self.used_topics_file):
            try:
                with open(self.used_topics_file, "r", encoding="utf-8") as f:
                    data = json.load(f)
                cutoff_date = (datetime.now() - timedelta(days=30)).isoformat()
                data = {k: v for k, v in data.items() if v.get("date", "") > cutoff_date}
                print(f"📋 Loaded {len(data)} previously used topics")
                return data
            except Exception as e:
                print(f"⚠️ Error loading used topics: {e}")
                return {}
        return {}

    def _save_used_topics(self):
        """Save used topics to JSON file."""
        try:
            os.makedirs(os.path.dirname(self.used_topics_file) or ".", exist_ok=True)
            with open(self.used_topics_file, "w", encoding="utf-8") as f:
                json.dump(self.used_topics, f, indent=2, ensure_ascii=False)
            print(f"💾 Saved used topics list ({len(self.used_topics)} topics)")
        except Exception as e:
            print(f"⚠️ Error saving used topics: {e}")

    def _is_topic_used(self, title):
        """Check if topic has been used recently."""
        normalized = title.lower().strip()
        if normalized in self.used_topics:
            return True

        for used_title in self.used_topics.keys():
            if self._calculate_similarity(normalized, used_title.lower()) > 0.8:
                print(f"⚠️ Topic too similar to already used: {used_title[:60]}...")
                return True

        return False

    def _calculate_similarity(self, str1, str2):
        """Calculate Jaccard word similarity ratio between two strings."""
        words1 = set(str1.split())
        words2 = set(str2.split())
        if not words1 or not words2:
            return 0.0
        intersection = words1.intersection(words2)
        union = words1.union(words2)
        return len(intersection) / len(union) if union else 0.0

    def _mark_topic_used(self, title, permalink):
        """Mark topic as used."""
        normalized = title.lower().strip()
        self.used_topics[normalized] = {
            "title": title,
            "permalink": permalink,
            "date": datetime.now().isoformat(),
        }
        self._save_used_topics()

    @staticmethod
    def _parse_pub_date(pub_date_str):
        """Parse RSS pubDate into timestamp for reliable sorting."""
        if not pub_date_str:
            return 0.0
        try:
            return parsedate_to_datetime(pub_date_str).timestamp()
        except Exception:
            return 0.0

    def fetch_trending_topics(self, max_results=15):
        """Fetch trending Elon Musk / Tesla / SpaceX / xAI news from Google News RSS."""
        print("📰 Fetching trending Elon Musk ecosystem news from Google News...")

        queries = [
            "Elon Musk",
            "Tesla stock TSLA",
            "SpaceX news",
            "xAI Grok Elon Musk",
        ]

        all_news = []
        seen_titles = set()

        for query in queries:
            try:
                params = {
                    "q": query,
                    "hl": "en-US",
                    "gl": "US",
                    "ceid": "US:en",
                }
                print(f"🔍 Searching: {query}")
                response = requests.get(
                    self.base_url, params=params, headers=self.headers, timeout=15
                )
                response.raise_for_status()

                root = ET.fromstring(response.content)
                items = root.findall(".//item")

                for item in items[:max_results]:
                    title = (item.findtext("title") or "").strip()
                    link = (item.findtext("link") or "").strip()
                    pub_date = (item.findtext("pubDate") or "").strip()
                    raw_desc = (item.findtext("description") or "").strip()
                    description = re.sub(r"<[^>]+>", " ", raw_desc).strip()

                    if not title or not link:
                        continue
                    if self._is_topic_used(title):
                        print(f"⏭️ Skipping already used: {title[:60]}...")
                        continue
                    if title in seen_titles:
                        continue

                    seen_titles.add(title)
                    all_news.append(
                        {
                            "title": title,
                            "description": description,
                            "link": link,
                            "pub_date": pub_date,
                            "pub_ts": self._parse_pub_date(pub_date),
                            "source_query": query,
                        }
                    )

                print(f"✅ Found {len(items)} news items for '{query}'")
                time.sleep(random.uniform(0.5, 1.5))
            except Exception as e:
                print(f"❌ Error fetching news for '{query}': {e}")
                continue

        all_news.sort(key=lambda x: x["pub_ts"], reverse=True)
        print(f"✅ Total unique NEW news items fetched: {len(all_news)}")
        return all_news[:max_results]

    def filter_suitable_topics(self, news_items):
        """Use Gemini AI to pick the best news items for 2000+ word blog posts."""
        if not news_items:
            return []

        print("🤖 Using AI to filter suitable blog topics...")
        news_lines = [f"{i}. {item['title']}" for i, item in enumerate(news_items[:20])]
        news_text = "\n".join(news_lines)

        prompt = f"""
You are a blog content strategist for an Elon Musk stocks, innovation, and tech ecosystem website (covering Tesla, SpaceX, Starlink, xAI, Neuralink, and investing).

Here are recent news headlines:
{news_text}

Task: Select the 5 BEST headlines for creating engaging, informative blog posts.

Criteria for selection:
- High interest for investors, tech enthusiasts, and Elon Musk followers
- Has enough substance for a 2000+ word deep-dive article
- Recent and relevant to Tesla, SpaceX, xAI, Neuralink, or Elon Musk's ventures
- Avoids purely clickbait or personal gossip without business/tech substance
- Strong SEO and search intent potential

Return ONLY the numbers (0-19) of the 5 best headlines, separated by commas.
Example response: 0,3,7,12,15

Your response (only numbers):
"""

        try:
            response = _get_client().models.generate_content(
                model=TEXT_MODEL, contents=prompt
            )
            selected = response.text.strip()
            indices = [
                int(x.strip()) for x in selected.split(",") if x.strip().isdigit()
            ]
            indices = [i for i in indices if i < len(news_items)][:5]
            if not indices:
                indices = list(range(min(5, len(news_items))))

            filtered_news = [news_items[i] for i in indices]
            print(f"✅ AI selected {len(filtered_news)} suitable topics")
            for i, news in enumerate(filtered_news, 1):
                print(f"   {i}. {news['title'][:80]}...")
            return filtered_news
        except Exception as e:
            print(f"⚠️ AI filtering failed: {e}")
            return news_items[:5]

    def generate_blog_metadata_from_news(self, news_item):
        """Generate SEO blog post metadata from a news item using Gemini AI."""
        print(f"🤖 Generating blog metadata for: {news_item['title'][:60]}...")

        prompt = f"""
You are creating a blog post for an Elon Musk stocks and technology analysis website.

News Headline: {news_item['title']}
News Description: {news_item.get('description', 'N/A')}
Source: {news_item.get('link', 'N/A')}

Generate the following for a blog post:

1. Blog Title (engaging, SEO-friendly, 60-70 characters, relevant to Elon Musk, Tesla, SpaceX, xAI, or Starlink)
2. Focus Keyword (main SEO keyword, 2-5 words)
3. URL Permalink (lowercase, hyphens, no special chars, descriptive)
4. Semantic Keywords (5-8 LSI keywords, comma-separated)
5. Hook Keyword (catchy phrase for social media, 3-6 words)
6. Search Intent Keywords (what users search for, comma-separated)

Format your response EXACTLY like this (one per line, no extra text):
TITLE: Your blog title here
FOCUS_KW: your focus keyword
PERMALINK: your-url-permalink
SEMANTIC_KW: keyword1, keyword2, keyword3, keyword4, keyword5
HOOK_KW: Your catchy hook here
SEARCH_KW: search term1, search term2, search term3

Return ONLY these 6 lines, nothing else.
"""

        try:
            response = _get_client().models.generate_content(
                model=TEXT_MODEL, contents=prompt
            )
            lines = response.text.strip().split("\n")
            metadata = {}

            for line in lines:
                if ":" in line:
                    key, value = line.split(":", 1)
                    key = key.strip().lower().replace("_", "")
                    value = value.strip()

                    if key == "title":
                        metadata["title"] = value
                    elif key == "focuskw":
                        metadata["focus_kw"] = value
                    elif key == "permalink":
                        metadata["permalink"] = value
                    elif key == "semantickw":
                        metadata["semantic_kw"] = value
                    elif key == "hookkw":
                        metadata["hook_kw"] = value
                    elif key == "searchkw":
                        metadata["search_kw"] = value

            required = ["title", "focus_kw", "permalink", "semantic_kw"]
            if not all(k in metadata for k in required):
                raise ValueError(f"Missing required fields. Got: {list(metadata.keys())}")

            metadata["permalink"] = self._clean_permalink(metadata["permalink"])
            if not metadata["permalink"]:
                raise ValueError("Generated empty permalink")

            metadata["affiliate_links"] = ""
            metadata["source_link"] = news_item.get("link", "")

            print("✅ Generated metadata:")
            print(f"   Title: {metadata['title'][:70]}...")
            print(f"   Focus KW: {metadata['focus_kw']}")
            print(f"   Permalink: {metadata['permalink']}")
            return metadata
        except Exception as e:
            print(f"❌ Metadata generation failed: {e}")
            import traceback

            traceback.print_exc()
            return None

    def _clean_permalink(self, permalink):
        """Clean permalink to ensure it is URL-safe."""
        permalink = re.sub(r"[^a-z0-9\-]", "", permalink.lower().replace(" ", "-"))
        permalink = re.sub(r"-+", "-", permalink)
        return permalink.strip("-")

    def get_trending_topic_for_blog(self):
        """Fetch trending news and return one topic ready for blog generation."""
        print("=" * 60)
        print("🔥 FETCHING TRENDING ELON MUSK ECOSYSTEM TOPIC")
        print("=" * 60)

        news_items = self.fetch_trending_topics(max_results=20)
        if not news_items:
            print("❌ No NEW news items found (all may have been used already)")
            return None

        suitable_topics = self.filter_suitable_topics(news_items)
        if not suitable_topics:
            print("❌ No suitable topics found")
            return None

        for i, selected_news in enumerate(suitable_topics):
            print(f"\n✅ Attempting topic {i + 1}/{len(suitable_topics)}:")
            print(f"   {selected_news['title']}")
            print(f"   Published: {selected_news.get('pub_date', 'Unknown')}")

            metadata = self.generate_blog_metadata_from_news(selected_news)
            if metadata:
                self._mark_topic_used(selected_news["title"], metadata["permalink"])
                print("\n✅ Topic ready for blog generation!")
                return metadata

            print("⚠️ Metadata generation failed, trying next topic...")

        print("❌ All suitable topics failed metadata generation")
        return None


if __name__ == "__main__":
    fetcher = GoogleNewsFetcher()
    items = fetcher.fetch_trending_topics(max_results=5)
    print(f"Fetched {len(items)} items")
