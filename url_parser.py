"""
App Store Review Fetcher
Fetches actual review data from App Store URLs
"""

import re
import json
import xml.etree.ElementTree as ET
from urllib.parse import urlparse, parse_qs
from typing import Dict, Optional
import urllib.request
import urllib.error
import textwrap
import html


def extract_app_id(url: str) -> Optional[str]:
    """
    Extract app ID from various App Store URL formats.
    """
    # Format 1: https://apps.apple.com/app/id{app_id}
    match = re.search(r'/app/id(\d+)', url)
    if match:
        return match.group(1)
    
    # Format 2: https://apps.apple.com/app/{app_name}/id{app_id}
    match = re.search(r'/id(\d+)', url)
    if match:
        return match.group(1)
    
    # Format 3: Query parameter ?id={app_id}
    parsed_url = urlparse(url)
    query_params = parse_qs(parsed_url.query)
    if 'id' in query_params:
        return query_params['id'][0]
    
    return None


def fetch_review_rss(app_id: str) -> Optional[ET.Element]:
    """
    Fetch the RSS feed for app reviews from iTunes.
    """
    rss_url = f"https://itunes.apple.com/rss/customerreviews/page=1/id={app_id}/sortby=mostrecent/xml?l=en&cc=us"
    
    try:
        with urllib.request.urlopen(rss_url, timeout=10) as response:
            xml_content = response.read()
            root = ET.fromstring(xml_content)
            return root
    except urllib.error.HTTPError as e:
        print(f"Error fetching reviews: HTTP {e.code}")
        if e.code == 404:
            print("App ID not found or reviews not available.")
        return None
    except urllib.error.URLError as e:
        print(f"Error fetching reviews: {e.reason}")
        return None
    except ET.ParseError as e:
        print(f"Error parsing XML: {e}")
        return None
    except Exception as e:
        print(f"Unexpected error: {e}")
        return None


def strip_html(html_text: str) -> str:
    """
    Remove HTML tags and decode entities from text.
    
    Args:
        html_text: Text that may contain HTML markup
    
    Returns:
        Plain text with HTML tags removed
    """
    if not html_text:
        return ""
    
    # Decode HTML entities first (like &amp;, &lt;, &nbsp;, etc.)
    text = html.unescape(html_text)
    
    # Remove HTML tags using regex
    # This pattern matches <...> tags, including attributes
    text = re.sub(r'<[^>]+>', '', text)
    
    # Replace common HTML whitespace entities and normalize
    text = text.replace('\n', ' ').replace('\r', ' ')
    text = text.replace('\t', ' ')
    
    # Collapse multiple spaces into single space
    text = ' '.join(text.split())
    
    return text.strip()


def parse_review_from_rss(rss_root: ET.Element) -> Optional[Dict]:
    """
    Parse the first review from the RSS feed and extract all available fields.
    """
    # Namespace handling for iTunes RSS
    namespaces = {
        'atom': 'http://www.w3.org/2005/Atom',
        'im': 'http://itunes.apple.com/rss'
    }
    
    # Find all entry elements (reviews)
    entries = rss_root.findall('.//atom:entry', namespaces)
    
    if not entries:
        return None
    
    # Get the first review entry (skip the app info entry if present)
    review_entry = None
    for entry in entries:
        # Check if this is a review (has rating) or app info
        rating = entry.find('.//im:rating', namespaces)
        if rating is not None:
            review_entry = entry
            break
    
    if review_entry is None:
        return None
    
    # Extract all available fields
    review_data = {}
    
    # Basic review content
    title_elem = review_entry.find('atom:title', namespaces)
    if title_elem is not None:
        # Get text content, handling both text and tail
        title_text = (title_elem.text or '') + ''.join([elem.tail or '' for elem in title_elem])
        review_data['title'] = strip_html(title_text) if title_text.strip() else None
    else:
        review_data['title'] = None
    
    content_elem = review_entry.find('atom:content', namespaces)
    if content_elem is not None:
        # Get all text content from the element and its children
        # Use itertext() which gets all text nodes recursively
        all_text_parts = []
        for text in content_elem.itertext():
            if text and text.strip():
                all_text_parts.append(text.strip())
        
        # Join all text parts
        full_text = ' '.join(all_text_parts)
        
        # Strip HTML and clean up
        cleaned_text = strip_html(full_text)
        
        # Remove duplicate sentences (common in App Store reviews)
        # Split by sentence boundaries and keep unique ones
        sentences = re.split(r'[.!?]+\s+', cleaned_text)
        unique_sentences = []
        seen = set()
        for sentence in sentences:
            sentence = sentence.strip()
            if sentence and sentence.lower() not in seen:
                unique_sentences.append(sentence)
                seen.add(sentence.lower())
        
        # Join back with periods
        review_data['review_text'] = '. '.join(unique_sentences) + '.' if unique_sentences else cleaned_text
    else:
        review_data['review_text'] = None
    
    # Rating
    rating_elem = review_entry.find('.//im:rating', namespaces)
    review_data['rating'] = int(rating_elem.text) if rating_elem is not None and rating_elem.text else None
    review_data['rating_label'] = f"{review_data['rating']} stars" if review_data['rating'] else None
    
    # Reviewer information
    author_elem = review_entry.find('atom:author/atom:name', namespaces)
    review_data['reviewer_name'] = author_elem.text if author_elem is not None else None
    
    # Timestamps
    updated_elem = review_entry.find('atom:updated', namespaces)
    review_data['review_date'] = updated_elem.text if updated_elem is not None else None
    
    published_elem = review_entry.find('atom:published', namespaces)
    review_data['published_date'] = published_elem.text if published_elem is not None else None
    
    # Review ID
    id_elem = review_entry.find('atom:id', namespaces)
    review_data['review_id'] = id_elem.text if id_elem is not None else None
    
    # Link
    link_elem = review_entry.find('atom:link[@rel="alternate"]', namespaces)
    review_data['review_url'] = link_elem.get('href') if link_elem is not None else None
    
    # Version
    version_elem = review_entry.find('.//im:version', namespaces)
    review_data['app_version'] = version_elem.text if version_elem is not None else None
    
    # Vote sum (helpfulness)
    vote_sum_elem = review_entry.find('.//im:voteSum', namespaces)
    review_data['vote_sum'] = int(vote_sum_elem.text) if vote_sum_elem is not None and vote_sum_elem.text else None
    
    # Vote count
    vote_count_elem = review_entry.find('.//im:voteCount', namespaces)
    review_data['vote_count'] = int(vote_count_elem.text) if vote_count_elem is not None and vote_count_elem.text else None
    
    # Calculate helpfulness if available
    if review_data['vote_count'] and review_data['vote_count'] > 0:
        review_data['helpfulness_score'] = (review_data['vote_sum'] / review_data['vote_count']) if review_data['vote_sum'] else None
    else:
        review_data['helpfulness_score'] = None
    
    # Extract any other fields that might be present
    # Get all child elements to see what else is available
    all_elements = {}
    for elem in review_entry.iter():
        tag = elem.tag
        # Remove namespace prefix for readability
        if '}' in tag:
            tag = tag.split('}')[1]
        if elem.text and elem.text.strip():
            if tag not in all_elements:
                all_elements[tag] = []
            all_elements[tag].append(elem.text.strip())
    
    review_data['_all_available_elements'] = all_elements
    
    return review_data


def prettify_text(text: str, width: int = 65, indent: int = 2) -> str:
    """
    Format text with proper wrapping, HTML tag removal, and entity decoding.
    
    Args:
        text: The text to format (may contain HTML)
        width: Maximum line width (default 65 to fit in 70-char terminal)
        indent: Number of spaces to indent wrapped lines
    
    Returns:
        Formatted text with proper line breaks
    """
    if not text:
        return ""
    
    # Strip HTML tags and decode entities
    text = strip_html(text)
    
    if not text:
        return ""
    
    # Wrap text to specified width
    wrapped_lines = textwrap.wrap(text, width=width)
    
    if not wrapped_lines:
        return ""
    
    # First line has no indent, subsequent lines are indented
    result = wrapped_lines[0]
    indent_str = " " * indent
    for line in wrapped_lines[1:]:
        result += "\n" + indent_str + line
    
    return result


def display_review(review_data: Dict, app_id: str) -> None:
    """
    Display a review showing all available data fields.
    """
    print(f"\n{'='*70}")
    print(f"ACTUAL REVIEW DATA - All Available Fields")
    print(f"{'='*70}\n")
    
    if not review_data:
        print("No review data available.")
        return
    
    print("📝 REVIEW CONTENT")
    print("-" * 70)
    if review_data.get('title'):
        title = prettify_text(review_data['title'])
        print(f"Title:")
        print(f"  {title}")
    if review_data.get('review_text'):
        review_text = prettify_text(review_data['review_text'])
        print(f"\nReview Text:")
        print(f"  {review_text}")
    if review_data.get('rating') is not None:
        print(f"\nRating: {review_data['rating']} stars")
    print()
    
    print("👤 REVIEWER INFORMATION")
    print("-" * 70)
    if review_data.get('reviewer_name'):
        print(f"Reviewer Name: {review_data['reviewer_name']}")
    print()
    
    print("📅 TIMESTAMP INFORMATION")
    print("-" * 70)
    if review_data.get('review_date'):
        print(f"Review Date (Updated): {review_data['review_date']}")
    if review_data.get('published_date'):
        print(f"Published Date: {review_data['published_date']}")
    print()
    
    print("📱 VERSION INFORMATION")
    print("-" * 70)
    if review_data.get('app_version'):
        print(f"App Version: {review_data['app_version']}")
    print()
    
    print("👍 ENGAGEMENT METRICS")
    print("-" * 70)
    if review_data.get('vote_sum') is not None:
        print(f"Vote Sum: {review_data['vote_sum']}")
    if review_data.get('vote_count') is not None:
        print(f"Vote Count: {review_data['vote_count']}")
    if review_data.get('helpfulness_score') is not None:
        print(f"Helpfulness Score: {review_data['helpfulness_score']:.3f}")
    print()
    
    print("🔗 IDENTIFIERS & LINKS")
    print("-" * 70)
    if review_data.get('review_id'):
        print(f"Review ID: {review_data['review_id']}")
    if review_data.get('review_url'):
        print(f"Review URL: {review_data['review_url']}")
    print(f"App ID: {app_id}")
    print()
    
    print("=" * 70)
    print("📋 ALL AVAILABLE FIELDS AS JSON:")
    print("=" * 70)
    # Remove the internal _all_available_elements for cleaner output
    display_data = {k: v for k, v in review_data.items() if not k.startswith('_')}
    # Text fields are already cleaned, so JSON output is clean
    print(json.dumps(display_data, indent=2, default=str, ensure_ascii=False))
    print()
    
    # Show what other elements might be in the XML
    if '_all_available_elements' in review_data:
        print("=" * 70)
        print("🔍 ALL XML ELEMENTS FOUND (for reference):")
        print("=" * 70)
        for tag, values in review_data['_all_available_elements'].items():
            if len(values) == 1:
                print(f"  {tag}: {values[0]}")
            else:
                print(f"  {tag}: {values}")
        print()


if __name__ == "__main__":
    print("App Store Review Fetcher")
    print("=" * 70)
    
    # Get URL from user
    url = input("\nEnter App Store URL: ").strip()
    
    if not url:
        print("No URL provided. Exiting.")
        exit(1)
    
    # Extract app ID
    app_id = extract_app_id(url)
    
    if not app_id:
        print("❌ Could not extract App ID from URL.")
        print("Please provide a valid App Store URL like:")
        print("  https://apps.apple.com/app/id1234567890")
        exit(1)
    
    print(f"\n✓ Extracted App ID: {app_id}")
    print("Fetching reviews...")
    
    # Fetch RSS feed
    rss_root = fetch_review_rss(app_id)
    
    if rss_root is None:
        print("❌ Could not fetch reviews. The app may not have reviews or the ID may be invalid.")
        exit(1)
    
    # Parse first review
    review_data = parse_review_from_rss(rss_root)
    
    if review_data is None:
        print("❌ No reviews found for this app.")
        exit(1)
    
    # Display the review
    display_review(review_data, app_id)
