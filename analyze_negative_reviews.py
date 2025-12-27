"""
Analyze negative reviews (1-3 stars) to identify issues and improvement opportunities
"""

import sys
import re
from collections import Counter, defaultdict
from url_parser import (
    extract_app_id,
    fetch_review_rss,
    strip_html
)
from export_reports import export_report
import xml.etree.ElementTree as ET
import urllib.request


def fetch_all_reviews_pages(app_id: str) -> list:
    """
    Fetch all available reviews by trying multiple RSS feed pages.
    """
    all_reviews = []
    page = 1
    max_pages = 10  # Limit to prevent infinite loops
    
    while page <= max_pages:
        rss_url = f"https://itunes.apple.com/rss/customerreviews/page={page}/id={app_id}/sortby=mostrecent/xml?l=en&cc=us"
        
        try:
            with urllib.request.urlopen(rss_url, timeout=10) as response:
                xml_content = response.read()
                rss_root = ET.fromstring(xml_content)
        except Exception as e:
            # If we get an error, we've probably reached the end
            break
        
        # Namespace handling
        namespaces = {
            'atom': 'http://www.w3.org/2005/Atom',
            'im': 'http://itunes.apple.com/rss'
        }
        
        # Find all entry elements (reviews)
        entries = rss_root.findall('.//atom:entry', namespaces)
        
        page_reviews = []
        for entry in entries:
            # Check if this is a review (has rating) or app info
            rating = entry.find('.//im:rating', namespaces)
            if rating is not None:
                review_data = parse_review_entry(entry, namespaces)
                if review_data:
                    page_reviews.append(review_data)
        
        if not page_reviews:
            # No more reviews on this page
            break
        
        all_reviews.extend(page_reviews)
        print(f"  Fetched page {page}: {len(page_reviews)} reviews (total: {len(all_reviews)})")
        page += 1
        
        # If we got fewer than expected, we might be at the end
        if len(page_reviews) < 10:
            break
    
    return all_reviews


def parse_review_entry(review_entry: ET.Element, namespaces: dict) -> dict:
    """Parse a single review entry from RSS feed."""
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
    
    # Reviewer
    author_elem = review_entry.find('atom:author/atom:name', namespaces)
    review_data['reviewer_name'] = author_elem.text if author_elem is not None else None
    
    # Dates
    updated_elem = review_entry.find('atom:updated', namespaces)
    review_data['review_date'] = updated_elem.text if updated_elem is not None else None
    
    # Version
    version_elem = review_entry.find('.//im:version', namespaces)
    review_data['app_version'] = version_elem.text if version_elem is not None else None
    
    # IDs
    id_elem = review_entry.find('atom:id', namespaces)
    review_data['review_id'] = id_elem.text if id_elem is not None else None
    
    return review_data


def analyze_negative_reviews(reviews: list) -> dict:
    """
    Analyze negative reviews (1-3 stars) to identify common issues.
    """
    # Filter to 1-3 star reviews
    negative_reviews = [r for r in reviews if r.get('rating') and r.get('rating') <= 3]
    
    if not negative_reviews:
        return {'error': 'No negative reviews found'}
    
    # Categorize issues
    issue_categories = {
        'bugs_crashes': [],
        'performance': [],
        'usability': [],
        'features': [],
        'content_quality': [],
        'pricing': [],
        'customer_service': [],
        'other': []
    }
    
    # Keywords for each category
    category_keywords = {
        'bugs_crashes': ['crash', 'bug', 'error', 'broken', 'freeze', 'glitch', 'not work', "doesn't work", "won't work"],
        'performance': ['slow', 'lag', 'laggy', 'freeze', 'loading', 'performance', 'speed'],
        'usability': ['confusing', 'difficult', 'hard to use', 'complicated', 'unclear', 'interface', 'ui', 'design'],
        'features': ['missing', 'need', 'want', 'wish', 'should have', 'lack of', 'no option'],
        'content_quality': ['poor quality', 'bad content', 'not good', 'disappointing', 'low quality'],
        'pricing': ['expensive', 'price', 'cost', 'money', 'waste', 'refund', 'overpriced'],
        'customer_service': ['support', 'customer service', 'help', 'response', 'contact']
    }
    
    # Analyze each review
    for review in negative_reviews:
        text = ((review.get('review_text', '') or '') + ' ' + (review.get('title', '') or '')).lower()
        
        categorized = False
        for category, keywords in category_keywords.items():
            for keyword in keywords:
                if keyword in text:
                    issue_categories[category].append({
                        'review': review.get('review_text', '')[:200],
                        'rating': review.get('rating'),
                        'version': review.get('app_version')
                    })
                    categorized = True
                    break
            if categorized:
                break
        
        if not categorized:
            issue_categories['other'].append({
                'review': review.get('review_text', '')[:200],
                'rating': review.get('rating'),
                'version': review.get('app_version')
            })
    
    # Extract common complaints
    all_complaints = []
    for review in negative_reviews:
        text = review.get('review_text', '') or ''
        if text:
            # Extract sentences with negative sentiment words
            negative_words = ['not', "don't", "doesn't", "won't", 'no', 'bad', 'poor', 'terrible', 'awful', 'hate', 'disappointed', 'frustrated', 'annoying', 'problem', 'issue']
            sentences = re.split(r'[.!?]+\s+', text)
            for sentence in sentences:
                if any(word in sentence.lower() for word in negative_words):
                    all_complaints.append(sentence.strip())
    
    # Count common phrases in complaints
    complaint_phrases = Counter()
    for complaint in all_complaints:
        words = re.findall(r'\b\w+\b', complaint.lower())
        # Extract 2-3 word phrases
        for i in range(len(words) - 1):
            phrase = f"{words[i]} {words[i+1]}"
            complaint_phrases[phrase] += 1
    
    return {
        'total_negative_reviews': len(negative_reviews),
        'rating_breakdown': {
            '1_star': sum(1 for r in negative_reviews if r.get('rating') == 1),
            '2_star': sum(1 for r in negative_reviews if r.get('rating') == 2),
            '3_star': sum(1 for r in negative_reviews if r.get('rating') == 3)
        },
        'issue_categories': {k: len(v) for k, v in issue_categories.items()},
        'issue_details': issue_categories,
        'common_complaints': complaint_phrases.most_common(10),
        'sample_reviews': negative_reviews[:10]
    }


def generate_improvements(analysis: dict) -> list:
    """
    Generate improvement suggestions based on negative review analysis.
    """
    improvements = []
    
    issue_categories = analysis.get('issue_categories', {})
    issue_details = analysis.get('issue_details', {})
    
    # Bugs and Crashes
    if issue_categories.get('bugs_crashes', 0) > 0:
        bug_count = issue_categories['bugs_crashes']
        improvements.append({
            'priority': 'HIGH',
            'category': 'Bugs & Stability',
            'issue': f'{bug_count} reviews mention bugs, crashes, or errors',
            'suggestions': [
                'Prioritize bug fixes in the next update',
                'Add crash reporting to identify specific issues',
                'Test app on multiple devices and iOS versions',
                'Review error logs and user reports',
                'Consider a beta testing program before releases'
            ],
            'sample_reviews': issue_details.get('bugs_crashes', [])[:3]
        })
    
    # Performance
    if issue_categories.get('performance', 0) > 0:
        perf_count = issue_categories['performance']
        improvements.append({
            'priority': 'HIGH',
            'category': 'Performance',
            'issue': f'{perf_count} reviews mention slow performance or lag',
            'suggestions': [
                'Optimize app loading times',
                'Reduce memory usage',
                'Improve network request efficiency',
                'Add loading indicators for better UX',
                'Profile app performance and identify bottlenecks'
            ],
            'sample_reviews': issue_details.get('performance', [])[:3]
        })
    
    # Usability
    if issue_categories.get('usability', 0) > 0:
        usability_count = issue_categories['usability']
        improvements.append({
            'priority': 'MEDIUM',
            'category': 'Usability & Design',
            'issue': f'{usability_count} reviews mention confusing interface or difficult to use',
            'suggestions': [
                'Conduct user testing sessions',
                'Simplify navigation and user flows',
                'Add onboarding tutorial for new users',
                'Improve visual design and clarity',
                'Gather feedback on specific confusing features'
            ],
            'sample_reviews': issue_details.get('usability', [])[:3]
        })
    
    # Missing Features
    if issue_categories.get('features', 0) > 0:
        feature_count = issue_categories['features']
        improvements.append({
            'priority': 'MEDIUM',
            'category': 'Feature Requests',
            'issue': f'{feature_count} reviews request missing features',
            'suggestions': [
                'Review feature requests and prioritize based on demand',
                'Consider adding most-requested features',
                'Communicate roadmap to users',
                'Create feature request voting system',
                'Evaluate if features align with app vision'
            ],
            'sample_reviews': issue_details.get('features', [])[:3]
        })
    
    # Pricing
    if issue_categories.get('pricing', 0) > 0:
        pricing_count = issue_categories['pricing']
        improvements.append({
            'priority': 'MEDIUM',
            'category': 'Pricing',
            'issue': f'{pricing_count} reviews mention pricing concerns',
            'suggestions': [
                'Review pricing strategy and value proposition',
                'Consider offering free trial or freemium model',
                'Add more value to justify price',
                'Provide clear pricing information upfront',
                'Consider discounts or promotional pricing'
            ],
            'sample_reviews': issue_details.get('pricing', [])[:3]
        })
    
    # Customer Service
    if issue_categories.get('customer_service', 0) > 0:
        support_count = issue_categories['customer_service']
        improvements.append({
            'priority': 'HIGH',
            'category': 'Customer Support',
            'issue': f'{support_count} reviews mention poor customer service',
            'suggestions': [
                'Improve response time to user inquiries',
                'Add in-app support chat or help center',
                'Train support team on common issues',
                'Create FAQ section for common questions',
                'Follow up with users who had negative experiences'
            ],
            'sample_reviews': issue_details.get('customer_service', [])[:3]
        })
    
    return improvements


def display_negative_analysis(analysis: dict, improvements: list):
    """Display the negative review analysis and improvements."""
    print(f"\n{'='*70}")
    print("NEGATIVE REVIEWS ANALYSIS (1-3 Stars)")
    print(f"{'='*70}\n")
    
    print(f"📊 OVERVIEW")
    print("-" * 70)
    print(f"Total Negative Reviews: {analysis.get('total_negative_reviews', 0)}")
    
    rating_breakdown = analysis.get('rating_breakdown', {})
    print(f"\nRating Breakdown:")
    print(f"  • 1 Star: {rating_breakdown.get('1_star', 0)}")
    print(f"  • 2 Star: {rating_breakdown.get('2_star', 0)}")
    print(f"  • 3 Star: {rating_breakdown.get('3_star', 0)}")
    print()
    
    # Issue Categories
    issue_categories = analysis.get('issue_categories', {})
    if issue_categories:
        print(f"🔍 ISSUE CATEGORIES")
        print("-" * 70)
        category_names = {
            'bugs_crashes': 'Bugs & Crashes',
            'performance': 'Performance Issues',
            'usability': 'Usability Problems',
            'features': 'Missing Features',
            'content_quality': 'Content Quality',
            'pricing': 'Pricing Concerns',
            'customer_service': 'Customer Service',
            'other': 'Other Issues'
        }
        for category, count in sorted(issue_categories.items(), key=lambda x: x[1], reverse=True):
            if count > 0:
                print(f"  • {category_names.get(category, category)}: {count} reviews")
        print()
    
    # Common Complaints
    common_complaints = analysis.get('common_complaints', [])
    if common_complaints:
        print(f"💬 COMMON COMPLAINT PHRASES")
        print("-" * 70)
        for phrase, count in common_complaints[:5]:
            print(f"  • \"{phrase}\" ({count} times)")
        print()
    
    # Improvement Suggestions
    if improvements:
        print(f"{'='*70}")
        print("💡 IMPROVEMENT SUGGESTIONS")
        print(f"{'='*70}\n")
        
        for i, improvement in enumerate(improvements, 1):
            priority_emoji = '🔴' if improvement['priority'] == 'HIGH' else '🟡'
            print(f"{priority_emoji} {improvement['priority']} PRIORITY: {improvement['category']}")
            print("-" * 70)
            print(f"Issue: {improvement['issue']}")
            print(f"\nSuggested Actions:")
            for suggestion in improvement['suggestions']:
                print(f"  • {suggestion}")
            
            # Show sample reviews
            if improvement.get('sample_reviews'):
                print(f"\nSample Reviews:")
                for j, sample in enumerate(improvement['sample_reviews'][:2], 1):
                    print(f"  {j}. [{sample.get('rating')} stars] {sample.get('review', '')[:150]}...")
            
            print()
    
    # Sample Negative Reviews
    sample_reviews = analysis.get('sample_reviews', [])
    if sample_reviews:
        print(f"{'='*70}")
        print("📝 SAMPLE NEGATIVE REVIEWS")
        print(f"{'='*70}\n")
        for i, review in enumerate(sample_reviews[:5], 1):
            print(f"{i}. [{review.get('rating')} stars]")
            print(f"   {review.get('review_text', '')[:300]}...")
            if review.get('version'):
                print(f"   Version: {review.get('version')}")
            print()


def main():
    print("Negative Reviews Analyzer")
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
    print("Fetching all reviews (this may take a moment)...")
    
    # Fetch all reviews
    all_reviews = fetch_all_reviews_pages(app_id)
    
    if not all_reviews:
        print("❌ No reviews found for this app.")
        sys.exit(1)
    
    print(f"\n✓ Fetched {len(all_reviews)} total reviews")
    
    # Filter to negative reviews
    negative_reviews = [r for r in all_reviews if r.get('rating') and r.get('rating') <= 3]
    
    if not negative_reviews:
        print(f"\n🎉 Great news! No negative reviews (1-3 stars) found!")
        print(f"   All {len(all_reviews)} reviews are 4-5 stars.")
        sys.exit(0)
    
    print(f"✓ Found {len(negative_reviews)} negative reviews (1-3 stars)")
    print("Analyzing negative reviews...\n")
    
    # Analyze negative reviews
    analysis = analyze_negative_reviews(all_reviews)
    
    # Generate improvements
    improvements = generate_improvements(analysis)
    
    # Display results
    display_negative_analysis(analysis, improvements)
    
    # Ask about export
    print(f"\n{'='*70}")
    print("EXPORT OPTIONS")
    print(f"{'='*70}")
    print("\nWould you like to export this analysis?")
    print("  • CSV - Spreadsheet format (no dependencies)")
    print("  • Excel - Formatted spreadsheet (requires openpyxl)")
    print("  • HTML - Web page format (no dependencies)")
    print("  • PDF - Professional report (requires reportlab)")
    print("  • JSON - Raw data format (no dependencies)")
    print("  • all - Export in all formats")
    print("  • no - Skip export")
    
    export_choice = input("\nEnter format (csv/excel/html/pdf/json/all/no): ").strip().lower()
    
    if export_choice and export_choice != 'no':
        print("\nExporting...")
        export_report(analysis, improvements, all_reviews, export_choice, app_id)


if __name__ == "__main__":
    main()

