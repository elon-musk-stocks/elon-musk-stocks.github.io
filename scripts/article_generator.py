"""Generate blog articles using Gemini AI"""
from google import genai
from config import TEXT_MODEL, GEMINI_API_KEY, MAIN_SUBJECT
import re

client = genai.Client(api_key=GEMINI_API_KEY) if GEMINI_API_KEY else None


def _get_client():
    """Return initialized Gemini client or raise a clear error."""
    if client is None:
        raise RuntimeError("GEMINI_API_KEY environment variable is not set")
    return client


def generate_article(title, focus_kw, permalink, semantic_kw, affiliate_links, hook_kw, search_kw):
    """Generate SEO-optimized blog article"""
    prompt = f"""
write an SEO-optimised blog on the title {title}. using the Focus keyword {focus_kw},  using LSI Keywords {semantic_kw}, also use {search_kw} for  extra search intent
use the following
Rules:
- Simple Language, a 10 year old can understand (follow title language).
- Don't write more than 3 sentences per paragraph, changes paragraph after 3 sentences
- Use "you" to address the reader
- Hook: {hook_kw}
- link other websites for external linking where relevant
- don't use H1, only Use H2 and H3, h4, h5, h6 headings 
- Use lists, tables, snippets, and other data formats
- Write more than 2000 words
- Add FAQ sections
- Write in Jekyll format article filename extension .md only
- Naturally include focused & semantic keywords
- do not add any front matter or meta data
"""
    # - also include related  affiliate links where it fits best: {affiliate_links},
    
    print("🤖 Generating article with Gemini...")
    response = _get_client().models.generate_content(
        model=TEXT_MODEL,
        contents=prompt
    )
    
    # Remove any front matter that AI might have added
    content = remove_front_matter(response.text)
    
    # Add custom front matter
    article = create_custom_front_matter(title, focus_kw, permalink) + "\n\n" + content
    
    return article

def remove_front_matter(content):
    """Remove any existing front matter or wrapping code fences from AI content"""
    text = (content or "").strip()

    # Strip wrapping ```markdown ... ``` fence if present
    text = re.sub(r'^```(?:markdown|md)?\s*\n', '', text, flags=re.IGNORECASE)
    text = re.sub(r'\n```\s*$', '', text)

    # Remove front matter between --- delimiters at the top
    text = re.sub(r'^---\s*\n.*?\n---\s*\n*', '', text, count=1, flags=re.DOTALL)

    # Remove any stray YAML front-matter lines at the very beginning
    lines = text.split('\n')
    idx = 0
    yaml_key_re = re.compile(
        r'^(?:layout|title|description|keywords|author|image|date|permalink|categories|tags|published):\s*',
        re.IGNORECASE,
    )
    while idx < len(lines):
        stripped = lines[idx].strip()
        if not stripped or yaml_key_re.match(stripped):
            idx += 1
        else:
            break

    return '\n'.join(lines[idx:]).strip()


def _escape_yaml_str(value):
    """Escape a string for double-quoted Jekyll YAML front matter."""
    return ' '.join((value or '').split()).replace('\\', '\\\\').replace('"', '\\"')


def create_custom_front_matter(title, focus_kw, permalink):
    """Create properly formatted Jekyll front matter"""
    escaped_title = _escape_yaml_str(title)
    escaped_desc = _escape_yaml_str(generate_description(title, focus_kw))
    escaped_kw = _escape_yaml_str(focus_kw)

    # Create front matter - NO LEADING SPACES!
    front_matter = f"""---
layout: post
title: "{escaped_title}"
description: "{escaped_desc}"
keywords: "{escaped_kw}"
author: alphainvestor
image: assets/images/featured_{permalink}.webp
---"""

    return front_matter

def generate_description(title, focus_kw):
    """Generate SEO-optimized meta description (160 characters)"""
    prompt = f"""
Generate a compelling meta description for this blog post.

Title: {title}
Focus Keyword: {focus_kw}

Requirements:
- EXACTLY 150-160 characters (this is critical)
- Include the focus keyword naturally
- Action-oriented and engaging
- Make readers want to click
- No quotes or special characters
- Complete sentence

Return ONLY the description text, nothing else.
"""
    
    print("📝 Generating meta description...")
    response = _get_client().models.generate_content(
        model=TEXT_MODEL,
        contents=prompt
    )

    description = ' '.join(response.text.strip().strip('"\'').split())
    
    # Ensure it's under 160 characters
    if len(description) > 160:
        description = description[:157] + "..."
    
    print(f"✅ Description generated: {description} ({len(description)} chars)")
    
    return description

def generate_image_prompt(title):
    """Generate image prompt for Freepik AI"""
    
    # Remove celebrity names from title for image generation
    title_cleaned = title.replace("Elon Musk", "tech visionary")
    title_cleaned = title_cleaned.replace("Tesla", "futuristic EV")
    title_cleaned = title_cleaned.replace("SpaceX", "aerospace company")
    
    prompt = f"""
create a search term to get a high-quality image  related to the blog post with the following from unsplash and pixel
Title: {title_cleaned}

Requirements:
- Professional tech entrepreneur or visionary leader in a modern setting
- High-tech environment (clean minimalist office, aerospace facility, or futuristic data center)
- High-quality, cinematic lighting, corporate-tech aesthetic
- Abstract representations of global innovation or financial charts
- NO text or words in the image


Return ONLY the image prompt, nothing else.
"""
    
    print("🎨 Generating image prompt...")
    response = _get_client().models.generate_content(
        model=TEXT_MODEL,
        contents=prompt
    )
    
    image_prompt = response.text.strip()
    
    # Additional safety check - remove any celebrity names from generated prompt
    image_prompt = image_prompt.replace("Elon Musk", "tech visionary")
    image_prompt = image_prompt.replace("Tesla", "modern electric vehicle")
    image_prompt = image_prompt.replace("SpaceX", "space exploration rocket")
    
    print(f"✅ Image prompt: {image_prompt[:100]}...")
    
    return image_prompt
