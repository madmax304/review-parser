"""
Main script to fetch and analyze App Store reviews
"""

import sys
from url_parser import (
    extract_app_id,
    fetch_review_rss,
    parse_review_from_rss,
    strip_html
)
from review_analyzer import ReviewAnalyzer, display_insights
import xml.etree.ElementTree as ET


def fetch_all_reviews(app_id: str, max_reviews: int = 50) -> list:
    """
    Fetch multiple reviews from the App Store RSS feed.
    """
    reviews = []
    
    # Fetch RSS feed
    rss_root = fetch_review_rss(app_id)
    if rss_root is None:
        return reviews
    
    # Namespace handling
    namespaces = {
        'atom': 'http://www.w3.org/2005/Atom',
        'im': 'http://itunes.apple.com/rss'
    }
    
    # Find all entry elements (reviews)
    entries = rss_root.findall('.//atom:entry', namespaces)
    
    # Parse each review entry
    for entry in entries:
        # Check if this is a review (has rating) or app info
        rating = entry.find('.//im:rating', namespaces)
        if rating is not None:
            review_data = parse_review_entry(entry, namespaces)
            if review_data:
                reviews.append(review_data)
            
            if len(reviews) >= max_reviews:
                break
    
    return reviews


def parse_review_entry(review_entry: ET.Element, namespaces: dict) -> dict:
    """
    Parse a single review entry from RSS feed.
    """
    review_data = {}
    
    # Title
    title_elem = review_entry.find('atom:title', namespaces)
    if title_elem is not None:
        title_text = (title_elem.text or '') + ''.join([elem.tail or '' for elem in title_elem])
        review_data['title'] = strip_html(title_text) if title_text.strip() else None
    else:
        review_data['title'] = None
    
    # Content
    content_elem = review_entry.find('atom:content', namespaces)
    if content_elem is not None:
        all_text_parts = []
        for text in content_elem.itertext():
            if text and text.strip():
                all_text_parts.append(text.strip())
        
        full_text = ' '.join(all_text_parts)
        cleaned_text = strip_html(full_text)
        
        # Remove duplicate sentences
        import re
        sentences = re.split(r'[.!?]+\s+', cleaned_text)
        unique_sentences = []
        seen = set()
        for sentence in sentences:
            sentence = sentence.strip()
            if sentence and sentence.lower() not in seen:
                unique_sentences.append(sentence)
                seen.add(sentence.lower())
        
        review_data['review_text'] = '. '.join(unique_sentences) + '.' if unique_sentences else cleaned_text
    else:
        review_data['review_text'] = None
    
    # Rating
    rating_elem = review_entry.find('.//im:rating', namespaces)
    review_data['rating'] = int(rating_elem.text) if rating_elem is not None and rating_elem.text else None
    review_data['rating_label'] = f"{review_data['rating']} stars" if review_data['rating'] else None
    
    # Reviewer
    author_elem = review_entry.find('atom:author/atom:name', namespaces)
    review_data['reviewer_name'] = author_elem.text if author_elem is not None else None
    
    # Dates
    updated_elem = review_entry.find('atom:updated', namespaces)
    review_data['review_date'] = updated_elem.text if updated_elem is not None else None
    
    published_elem = review_entry.find('atom:published', namespaces)
    review_data['published_date'] = published_elem.text if published_elem is not None else None
    
    # IDs
    id_elem = review_entry.find('atom:id', namespaces)
    review_data['review_id'] = id_elem.text if id_elem is not None else None
    
    link_elem = review_entry.find('atom:link[@rel="alternate"]', namespaces)
    review_data['review_url'] = link_elem.get('href') if link_elem is not None else None
    
    # Version
    version_elem = review_entry.find('.//im:version', namespaces)
    review_data['app_version'] = version_elem.text if version_elem is not None else None
    
    # Votes
    vote_sum_elem = review_entry.find('.//im:voteSum', namespaces)
    review_data['vote_sum'] = int(vote_sum_elem.text) if vote_sum_elem is not None and vote_sum_elem.text else None
    
    vote_count_elem = review_entry.find('.//im:voteCount', namespaces)
    review_data['vote_count'] = int(vote_count_elem.text) if vote_count_elem is not None and vote_count_elem.text else None
    
    if review_data['vote_count'] and review_data['vote_count'] > 0:
        review_data['helpfulness_score'] = (review_data['vote_sum'] / review_data['vote_count']) if review_data['vote_sum'] else None
    else:
        review_data['helpfulness_score'] = None
    
    return review_data


def main():
    print("App Store Review Analyzer")
    print("=" * 70)
    
    # Get URL from user
    url = input("\nEnter App Store URL: ").strip()
    
    if not url:
        print("No URL provided. Exiting.")
        sys.exit(1)
    
    # Extract app ID
    app_id = extract_app_id(url)
    
    if not app_id:
        print("❌ Could not extract App ID from URL.")
        print("Please provide a valid App Store URL like:")
        print("  https://apps.apple.com/app/id1234567890")
        sys.exit(1)
    
    print(f"\n✓ Extracted App ID: {app_id}")
    print("Fetching reviews...")
    
    # Fetch reviews
    reviews = fetch_all_reviews(app_id, max_reviews=50)
    
    if not reviews:
        print("❌ No reviews found for this app.")
        sys.exit(1)
    
    print(f"✓ Fetched {len(reviews)} reviews")
    print("Analyzing reviews...\n")
    
    # Analyze reviews
    analyzer = ReviewAnalyzer()
    analyzer.add_reviews(reviews)
    insights = analyzer.analyze_all()
    
    # Display insights
    display_insights(insights)
    
    # Show sample reviews by sentiment
    print(f"{'='*70}")
    print("SAMPLE REVIEWS BY SENTIMENT")
    print(f"{'='*70}\n")
    
    # Show a positive review
    positive_reviews = [r for r in reviews if r.get('rating', 0) >= 4]
    if positive_reviews:
        print("👍 POSITIVE REVIEW EXAMPLE:")
        print("-" * 70)
        sample = positive_reviews[0]
        print(f"Rating: {sample.get('rating')} stars")
        print(f"Review: {sample.get('review_text', '')[:200]}...")
        print()
    
    # Show a negative review
    negative_reviews = [r for r in reviews if r.get('rating', 0) <= 2]
    if negative_reviews:
        print("👎 NEGATIVE REVIEW EXAMPLE:")
        print("-" * 70)
        sample = negative_reviews[0]
        print(f"Rating: {sample.get('rating')} stars")
        print(f"Review: {sample.get('review_text', '')[:200]}...")
        print()


if __name__ == "__main__":
    main()

