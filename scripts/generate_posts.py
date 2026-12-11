"""Main script to generate blog posts automatically from trending Google News topics"""
import datetime
import os
import sys

from article_generator import generate_article
from config import *
from google_news_fetcher import GoogleNewsFetcher
from image_generator import generate_image_freepik
from webpushr_notifier import send_blog_post_notification


def main():
    print("=" * 60)
    print("🚀 Starting AI Blog Generator - Google News Mode")
    print("=" * 60)

    if not GEMINI_API_KEY:
        print("❌ GEMINI_API_KEY not found")
        sys.exit(1)
    print("✅ GEMINI_API_KEY found")

    if not GOOGLE_SEARCH_API_KEY or not GOOGLE_SEARCH_ENGINE_ID:
        print("❌ Google Custom Search API credentials not found")
        print("   Required: GOOGLE_SEARCH_API_KEY and GOOGLE_SEARCH_ENGINE_ID")
        print("   Image generation will fail without these keys")
        sys.exit(1)
    print("✅ GOOGLE_SEARCH_API_KEY found")
    print("✅ GOOGLE_SEARCH_ENGINE_ID found")

    print(f"\n📊 Posts to generate this run: {POSTS_PER_RUN}")

    posts_generated = 0
    urls_to_index = []
    news_fetcher = GoogleNewsFetcher()

    for post_num in range(1, POSTS_PER_RUN + 1):
        print(f"\n{'=' * 60}")
        print(f"📝 Processing Post {post_num}/{POSTS_PER_RUN}")
        print("=" * 60)

        print("\n🔥 Fetching trending Elon Musk ecosystem topic from Google News...")
        keyword_data = news_fetcher.get_trending_topic_for_blog()
        if not keyword_data:
            print("❌ Failed to fetch trending topic")
            continue

        title = keyword_data["title"]
        focus_kw = keyword_data["focus_kw"]
        permalink = keyword_data["permalink"]
        semantic_kw = keyword_data["semantic_kw"]
        affiliate_links = keyword_data.get("affiliate_links", "")
        hook_kw = keyword_data.get("hook_kw", "")
        search_kw = keyword_data.get("search_kw", "")
        source_link = keyword_data.get("source_link", "")

        print(f"✅ Topic selected: {title[:60]}...")

        today = datetime.date.today().isoformat()
        post_path = f"{POSTS_DIR}/{today}-{permalink}.md"
        image_file = f"{IMAGES_DIR}/featured_{permalink}.webp"

        if os.path.exists(post_path):
            print(f"\n⚠️ Post already exists: {post_path}")
            print("   This topic may have already been covered")
            continue

        try:
            print(f"\n{'=' * 60}")
            print("Step 1: Generating Article")
            print("=" * 60)
            print(f"📰 Source: {source_link}")
            article = generate_article(
                title, focus_kw, permalink, semantic_kw, affiliate_links, hook_kw, search_kw
            )
            print(f"✅ Article generated ({len(article)} characters)")

            print(f"\n{'=' * 60}")
            print("Step 2: Creating AI-Powered Collage with Relevant Images")
            print("=" * 60)
            try:
                generate_image_freepik(title, image_file)
                print("✅ Featured image collage created successfully")
                if os.path.exists(image_file):
                    os.system(f"git add {image_file}")
                    print(f"✅ Image added to git: {image_file}")
            except Exception as img_error:
                print(f"❌ Image creation failed: {img_error}")
                print("⚠️ Skipping this post - will try a different topic next run")
                import traceback

                traceback.print_exc()
                continue

            print(f"\n{'=' * 60}")
            print("Step 3: Saving Post")
            print("=" * 60)
            with open(post_path, "w", encoding="utf-8") as f:
                f.write(article)
            print(f"✅ Post saved: {post_path}")

            post_url = f"{SITE_DOMAIN}/{permalink}"
            print(f"\n{'=' * 60}")
            print(f"✅ SUCCESS! Post {post_num} Generated")
            print("=" * 60)
            print(f"📰 Title: {title}")
            print(f"🌐 URL: {post_url}")
            print(f"📰 Source: {source_link}")

            posts_generated += 1
            urls_to_index.append(post_url)

            if post_num == POSTS_PER_RUN or post_num == posts_generated:
                print(f"\n{'=' * 60}")
                print("Step 4: Sending Push Notification")
                print("=" * 60)
                try:
                    send_blog_post_notification(title, permalink, focus_kw)
                    print("✅ Push notification sent")
                except Exception as e:
                    print(f"⚠️ Push notification failed (non-critical): {e}")

        except Exception as e:
            print(f"\n{'=' * 60}")
            print(f"❌ FAILED: {e}")
            print("=" * 60)
            print("⚠️ Will try a different topic next run")
            import traceback

            traceback.print_exc()
            continue

    print(f"\n{'=' * 60}")
    print("🎉 WORKFLOW COMPLETE")
    print("=" * 60)
    print(f"✅ Posts generated: {posts_generated}")
    print("📰 Source: Google News (Trending Topics)")

    if urls_to_index:
        print(f"🔍 URLs ready: {len(urls_to_index)}")

    if posts_generated == 0:
        print("\n⚠️ No posts were generated this run")
        print("💡 Check the logs above for errors")
        sys.exit(1)


if __name__ == "__main__":
    main()
