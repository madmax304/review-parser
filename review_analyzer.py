"""
Review Analysis Module
Analyzes app reviews to uncover insights, sentiment, themes, and patterns
"""

import re
from typing import Dict, List, Optional
from collections import Counter, defaultdict
from datetime import datetime


class ReviewAnalyzer:
    """
    Analyzes reviews to extract insights, sentiment, themes, and patterns.
    """
    
    # Sentiment keywords
    POSITIVE_WORDS = [
        'love', 'great', 'excellent', 'amazing', 'wonderful', 'fantastic',
        'perfect', 'awesome', 'best', 'good', 'nice', 'helpful', 'useful',
        'easy', 'simple', 'intuitive', 'beautiful', 'smooth', 'fast',
        'recommend', 'enjoy', 'satisfied', 'happy', 'pleased', 'impressed'
    ]
    
    NEGATIVE_WORDS = [
        'hate', 'terrible', 'awful', 'horrible', 'worst', 'bad', 'poor',
        'disappointed', 'frustrated', 'annoying', 'broken', 'crash', 'bug',
        'slow', 'laggy', 'glitch', 'error', 'problem', 'issue', 'difficult',
        'confusing', 'complicated', 'useless', 'waste', 'refund', 'delete'
    ]
    
    # Feature request patterns
    FEATURE_REQUEST_PATTERNS = [
        r'wish.*?(?:had|would|could|should)',
        r'would.*?love.*?(?:if|to|for)',
        r'please.*?add',
        r'need.*?(?:feature|option|setting)',
        r'would.*?be.*?great.*?if',
        r'suggest.*?add',
        r'request.*?feature',
        r'missing.*?feature',
        r'would.*?like.*?to.*?see'
    ]
    
    # Bug report patterns
    BUG_PATTERNS = [
        r'bug',
        r'crash',
        r'error',
        r'broken',
        r'not.*?work',
        r'doesn\'?t.*?work',
        r'won\'?t.*?work',
        r'glitch',
        r'freeze',
        r'freezing',
        r'issue',
        r'problem',
        r'fault'
    ]
    
    def __init__(self):
        self.reviews = []
    
    def add_review(self, review: Dict):
        """Add a review to the analysis set."""
        self.reviews.append(review)
    
    def add_reviews(self, reviews: List[Dict]):
        """Add multiple reviews to the analysis set."""
        self.reviews.extend(reviews)
    
    def analyze_sentiment(self, text: str) -> Dict:
        """
        Analyze sentiment of a review text.
        Returns sentiment label and score.
        """
        if not text:
            return {'sentiment': 'neutral', 'score': 0.0, 'confidence': 0.0}
        
        text_lower = text.lower()
        
        # Count positive and negative words
        positive_count = sum(1 for word in self.POSITIVE_WORDS if word in text_lower)
        negative_count = sum(1 for word in self.NEGATIVE_WORDS if word in text_lower)
        
        # Calculate sentiment score (-1 to 1)
        total_words = len(text.split())
        if total_words == 0:
            score = 0.0
        else:
            score = (positive_count - negative_count) / max(total_words, 1) * 10
        
        # Normalize score to -1 to 1 range
        score = max(-1.0, min(1.0, score))
        
        # Determine sentiment label
        if score > 0.1:
            sentiment = 'positive'
        elif score < -0.1:
            sentiment = 'negative'
        else:
            sentiment = 'neutral'
        
        # Calculate confidence based on word count
        confidence = min(1.0, (positive_count + negative_count) / max(total_words / 10, 1))
        
        return {
            'sentiment': sentiment,
            'score': round(score, 3),
            'confidence': round(confidence, 3),
            'positive_words_found': positive_count,
            'negative_words_found': negative_count
        }
    
    def extract_feature_requests(self, text: str) -> List[str]:
        """Extract feature requests from review text."""
        if not text:
            return []
        
        text_lower = text.lower()
        requests = []
        
        for pattern in self.FEATURE_REQUEST_PATTERNS:
            matches = re.finditer(pattern, text_lower, re.IGNORECASE)
            for match in matches:
                # Extract full sentence containing the match
                # Find sentence boundaries
                match_start = match.start()
                match_end = match.end()
                
                # Find start of sentence (look for . ! ? before match)
                sentence_start = 0
                for i in range(match_start - 1, max(0, match_start - 200), -1):
                    if text[i] in '.!?':
                        sentence_start = i + 1
                        break
                
                # Find end of sentence (look for . ! ? after match)
                sentence_end = len(text)
                for i in range(match_end, min(len(text), match_end + 200)):
                    if text[i] in '.!?':
                        sentence_end = i + 1
                        break
                
                context = text[sentence_start:sentence_end].strip()
                # Only add if it's a reasonable length and contains actual content
                if context and len(context) > 20 and context not in requests:
                    requests.append(context)
        
        return requests
    
    def extract_bug_reports(self, text: str) -> List[str]:
        """Extract bug reports from review text."""
        if not text:
            return []
        
        text_lower = text.lower()
        bugs = []
        
        for pattern in self.BUG_PATTERNS:
            matches = re.finditer(pattern, text_lower, re.IGNORECASE)
            for match in matches:
                # Extract full sentence containing the match
                match_start = match.start()
                match_end = match.end()
                
                # Find start of sentence
                sentence_start = 0
                for i in range(match_start - 1, max(0, match_start - 200), -1):
                    if text[i] in '.!?':
                        sentence_start = i + 1
                        break
                
                # Find end of sentence
                sentence_end = len(text)
                for i in range(match_end, min(len(text), match_end + 200)):
                    if text[i] in '.!?':
                        sentence_end = i + 1
                        break
                
                context = text[sentence_start:sentence_end].strip()
                # Only add if it's a reasonable length and contains actual content
                if context and len(context) > 20 and context not in bugs:
                    bugs.append(context)
        
        return bugs
    
    def extract_themes(self, reviews: List[Dict], top_n: int = 10) -> List[Dict]:
        """
        Extract common themes/topics from reviews.
        Uses keyword frequency and context.
        """
        # Common app-related keywords to track
        theme_keywords = [
            'interface', 'ui', 'design', 'layout', 'navigation',
            'feature', 'functionality', 'performance', 'speed',
            'bug', 'crash', 'error', 'issue', 'problem',
            'update', 'version', 'new', 'improvement',
            'customer service', 'support', 'help',
            'price', 'cost', 'free', 'purchase', 'subscription',
            'content', 'quality', 'value'
        ]
        
        theme_counts = defaultdict(int)
        theme_examples = defaultdict(list)
        
        for review in reviews:
            text = (review.get('review_text', '') or '').lower()
            title = (review.get('title', '') or '').lower()
            full_text = f"{title} {text}"
            
            for keyword in theme_keywords:
                if keyword in full_text:
                    theme_counts[keyword] += 1
                    # Store example review
                    if len(theme_examples[keyword]) < 3:
                        review_text = review.get('review_text', '')[:100]
                        if review_text:
                            theme_examples[keyword].append(review_text)
        
        # Sort by frequency and return top themes
        sorted_themes = sorted(theme_counts.items(), key=lambda x: x[1], reverse=True)
        
        themes = []
        for keyword, count in sorted_themes[:top_n]:
            themes.append({
                'theme': keyword,
                'frequency': count,
                'percentage': round((count / len(reviews)) * 100, 1) if reviews else 0,
                'examples': theme_examples[keyword]
            })
        
        return themes
    
    def analyze_all(self) -> Dict:
        """
        Perform comprehensive analysis on all reviews.
        Returns insights dictionary.
        """
        if not self.reviews:
            return {'error': 'No reviews to analyze'}
        
        insights = {
            'total_reviews': len(self.reviews),
            'rating_distribution': self._get_rating_distribution(),
            'sentiment_analysis': self._analyze_sentiment_distribution(),
            'feature_requests': self._collect_feature_requests(),
            'bug_reports': self._collect_bug_reports(),
            'themes': self.extract_themes(self.reviews),
            'version_analysis': self._analyze_by_version(),
            'time_analysis': self._analyze_by_time(),
            'top_phrases': self._extract_top_phrases()
        }
        
        return insights
    
    def _get_rating_distribution(self) -> Dict:
        """Get distribution of ratings."""
        ratings = [r.get('rating') for r in self.reviews if r.get('rating')]
        if not ratings:
            return {}
        
        distribution = Counter(ratings)
        total = len(ratings)
        
        return {
            '1_star': distribution.get(1, 0),
            '2_star': distribution.get(2, 0),
            '3_star': distribution.get(3, 0),
            '4_star': distribution.get(4, 0),
            '5_star': distribution.get(5, 0),
            'average': round(sum(ratings) / total, 2),
            'total': total
        }
    
    def _analyze_sentiment_distribution(self) -> Dict:
        """Analyze sentiment across all reviews."""
        sentiments = []
        scores = []
        
        for review in self.reviews:
            text = review.get('review_text', '') or review.get('title', '')
            if text:
                sentiment_result = self.analyze_sentiment(text)
                sentiments.append(sentiment_result['sentiment'])
                scores.append(sentiment_result['score'])
        
        sentiment_counts = Counter(sentiments)
        total = len(sentiments)
        
        return {
            'positive': sentiment_counts.get('positive', 0),
            'negative': sentiment_counts.get('negative', 0),
            'neutral': sentiment_counts.get('neutral', 0),
            'average_score': round(sum(scores) / len(scores), 3) if scores else 0,
            'total_analyzed': total
        }
    
    def _collect_feature_requests(self) -> List[Dict]:
        """Collect all feature requests from reviews."""
        all_requests = []
        
        for review in self.reviews:
            text = review.get('review_text', '') or ''
            requests = self.extract_feature_requests(text)
            for req in requests:
                all_requests.append({
                    'request': req,
                    'rating': review.get('rating'),
                    'review_id': review.get('review_id')
                })
        
        return all_requests[:20]  # Return top 20
    
    def _collect_bug_reports(self) -> List[Dict]:
        """Collect all bug reports from reviews."""
        all_bugs = []
        
        for review in self.reviews:
            text = review.get('review_text', '') or ''
            bugs = self.extract_bug_reports(text)
            for bug in bugs:
                all_bugs.append({
                    'bug': bug,
                    'rating': review.get('rating'),
                    'review_id': review.get('review_id')
                })
        
        return all_bugs[:20]  # Return top 20
    
    def _analyze_by_version(self) -> Dict:
        """Analyze reviews by app version."""
        version_ratings = defaultdict(list)
        
        for review in self.reviews:
            version = review.get('app_version')
            rating = review.get('rating')
            if version and rating:
                version_ratings[version].append(rating)
        
        version_analysis = {}
        for version, ratings in version_ratings.items():
            version_analysis[version] = {
                'count': len(ratings),
                'average_rating': round(sum(ratings) / len(ratings), 2)
            }
        
        return version_analysis
    
    def _analyze_by_time(self) -> Dict:
        """Analyze reviews over time (if dates available)."""
        # This would require parsing dates - simplified for now
        return {
            'note': 'Time analysis requires date parsing',
            'reviews_with_dates': sum(1 for r in self.reviews if r.get('review_date'))
        }
    
    def _extract_top_phrases(self, n: int = 10) -> List[Dict]:
        """Extract most common phrases (2-3 word combinations)."""
        all_text = ' '.join([
            (r.get('review_text', '') or '') + ' ' + (r.get('title', '') or '')
            for r in self.reviews
        ]).lower()
        
        # Clean up contractions and common words
        # Replace contractions with full words for better phrases
        all_text = re.sub(r"i'?ve\b", "i have", all_text)
        all_text = re.sub(r"it'?s\b", "it is", all_text)
        all_text = re.sub(r"that'?s\b", "that is", all_text)
        all_text = re.sub(r"don'?t\b", "do not", all_text)
        all_text = re.sub(r"won'?t\b", "will not", all_text)
        all_text = re.sub(r"can'?t\b", "cannot", all_text)
        all_text = re.sub(r"isn'?t\b", "is not", all_text)
        all_text = re.sub(r"wasn'?t\b", "was not", all_text)
        
        # Extract 2-word phrases, filtering out common stop words
        stop_words = {'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for', 'of', 'with', 'by', 'is', 'are', 'was', 'were', 'be', 'been', 'have', 'has', 'had', 'do', 'does', 'did', 'will', 'would', 'could', 'should', 'may', 'might', 'must', 'can', 'this', 'that', 'these', 'those', 'i', 'you', 'he', 'she', 'it', 'we', 'they'}
        
        words = re.findall(r'\b\w+\b', all_text)
        phrases = []
        
        # 2-word phrases, skip if both are stop words
        for i in range(len(words) - 1):
            word1 = words[i]
            word2 = words[i + 1]
            # Skip if both are stop words or single characters
            if (word1 not in stop_words or word2 not in stop_words) and len(word1) > 1 and len(word2) > 1:
                phrase = f"{word1} {word2}"
                phrases.append(phrase)
        
        # Count and return top phrases
        phrase_counts = Counter(phrases)
        top_phrases = phrase_counts.most_common(n)
        
        return [{'phrase': phrase, 'count': count} for phrase, count in top_phrases]


def display_insights(insights: Dict):
    """Display analysis insights in a readable format."""
    print(f"\n{'='*70}")
    print("REVIEW ANALYSIS INSIGHTS")
    print(f"{'='*70}\n")
    
    print(f"📊 OVERVIEW")
    print("-" * 70)
    print(f"Total Reviews Analyzed: {insights.get('total_reviews', 0)}")
    print()
    
    # Rating Distribution
    rating_dist = insights.get('rating_distribution', {})
    if rating_dist:
        print(f"⭐ RATING DISTRIBUTION")
        print("-" * 70)
        print(f"5 Stars: {rating_dist.get('5_star', 0)}")
        print(f"4 Stars: {rating_dist.get('4_star', 0)}")
        print(f"3 Stars: {rating_dist.get('3_star', 0)}")
        print(f"2 Stars: {rating_dist.get('2_star', 0)}")
        print(f"1 Star:  {rating_dist.get('1_star', 0)}")
        print(f"Average Rating: {rating_dist.get('average', 0)}")
        print()
    
    # Sentiment Analysis
    sentiment = insights.get('sentiment_analysis', {})
    if sentiment:
        print(f"😊 SENTIMENT ANALYSIS")
        print("-" * 70)
        print(f"Positive: {sentiment.get('positive', 0)}")
        print(f"Negative: {sentiment.get('negative', 0)}")
        print(f"Neutral:  {sentiment.get('neutral', 0)}")
        print(f"Average Sentiment Score: {sentiment.get('average_score', 0)}")
        print()
    
    # Themes
    themes = insights.get('themes', [])
    if themes:
        print(f"🎯 TOP THEMES")
        print("-" * 70)
        for theme in themes[:5]:
            print(f"  • {theme['theme']}: {theme['frequency']} mentions ({theme['percentage']}%)")
        print()
    
    # Feature Requests
    feature_requests = insights.get('feature_requests', [])
    if feature_requests:
        print(f"💡 FEATURE REQUESTS ({len(feature_requests)})")
        print("-" * 70)
        for i, req in enumerate(feature_requests[:5], 1):
            print(f"{i}. {req['request'][:80]}...")
        print()
    
    # Bug Reports
    bug_reports = insights.get('bug_reports', [])
    if bug_reports:
        print(f"🐛 BUG REPORTS ({len(bug_reports)})")
        print("-" * 70)
        for i, bug in enumerate(bug_reports[:5], 1):
            print(f"{i}. {bug['bug'][:80]}...")
        print()
    
    # Top Phrases
    top_phrases = insights.get('top_phrases', [])
    if top_phrases:
        print(f"📝 COMMON PHRASES")
        print("-" * 70)
        for phrase in top_phrases[:5]:
            print(f"  • \"{phrase['phrase']}\" ({phrase['count']} times)")
        print()

