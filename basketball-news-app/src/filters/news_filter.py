"""News filtering and categorization for major events."""
import logging
import re
from typing import Dict, List, Set

from ..models import NewsArticle
from ..config import config


logger = logging.getLogger(__name__)


# Default keywords for major event categories
DEFAULT_KEYWORDS: Dict[str, List[str]] = {
    "trade": [
        "trade", "traded", "trading", "deal", "acquisition", 
        "sign-and-trade", "blockbuster", "swap"
    ],
    "injury": [
        "injury", "injured", "out indefinitely", "surgery", "torn", 
        "sprain", "fracture", "concussion", "sidelined", "miss",
        "ruled out", "day-to-day", "questionable", "doubtful"
    ],
    "playoff": [
        "playoff", "playoffs", "postseason", "finals", "championship",
        "eliminated", "clinch", "series", "sweep", "game 7",
        "conference finals", "first round"
    ],
    "signing": [
        "signs", "signed", "contract", "extension", "free agent",
        "max deal", "re-sign", "agrees", "agreement", "guaranteed"
    ],
    "suspension": [
        "suspended", "suspension", "fined", "ejected", "banned",
        "flagrant", "technical", "altercation"
    ],
    "milestone": [
        "record", "milestone", "historic", "all-time", "career-high",
        "triple-double", "double-double", "50 points", "60 points",
        "first player", "youngest", "oldest"
    ],
}

# NBA team names for mention detection
NBA_TEAMS: Set[str] = {
    "hawks", "celtics", "nets", "hornets", "bulls", "cavaliers",
    "mavericks", "nuggets", "pistons", "warriors", "rockets",
    "pacers", "clippers", "lakers", "grizzlies", "heat", "bucks",
    "timberwolves", "pelicans", "knicks", "thunder", "magic",
    "76ers", "sixers", "suns", "blazers", "kings", "spurs",
    "raptors", "jazz", "wizards", "trail blazers",
    # Full names
    "atlanta", "boston", "brooklyn", "charlotte", "chicago",
    "cleveland", "dallas", "denver", "detroit", "golden state",
    "houston", "indiana", "los angeles", "memphis", "miami",
    "milwaukee", "minnesota", "new orleans", "new york", "oklahoma",
    "orlando", "philadelphia", "phoenix", "portland", "sacramento",
    "san antonio", "toronto", "utah", "washington",
}

# NBL team names
NBL_TEAMS: Set[str] = {
    "melbourne united", "sydney kings", "perth wildcats",
    "brisbane bullets", "adelaide 36ers", "new zealand breakers",
    "illawarra hawks", "south east melbourne phoenix",
    "cairns taipans", "tasmania jackjumpers",
    # Short names
    "united", "kings", "wildcats", "bullets", "36ers", "breakers",
    "hawks", "phoenix", "taipans", "jackjumpers",
}


class NewsFilter:
    """Filter and categorize news articles for major basketball events."""
    
    def __init__(self):
        """Initialize the news filter with configuration."""
        filter_config = config.get("news_filter", {})
        
        # Load keywords from config or use defaults
        self.keywords = filter_config.get("keywords", DEFAULT_KEYWORDS)
        self.min_relevance = filter_config.get("minimum_relevance_score", 0.4)
        
        # Compile regex patterns for efficiency
        self._compile_patterns()
    
    def _compile_patterns(self) -> None:
        """Compile regex patterns for keyword matching."""
        self.category_patterns: Dict[str, re.Pattern] = {}
        
        for category, keywords in self.keywords.items():
            # Create pattern that matches any keyword (case-insensitive)
            pattern = r"\b(" + "|".join(re.escape(kw) for kw in keywords) + r")\b"
            self.category_patterns[category] = re.compile(pattern, re.IGNORECASE)
    
    def filter_articles(
        self, 
        articles: List[NewsArticle],
        max_items: int = 10,
    ) -> List[NewsArticle]:
        """Filter and rank articles by relevance to major events.
        
        Args:
            articles: List of articles to filter
            max_items: Maximum number of articles to return
        
        Returns:
            Filtered and ranked list of major event articles
        """
        logger.info(f"Filtering {len(articles)} articles for major events")
        
        categorized_articles = []
        
        for article in articles:
            # Categorize and score the article
            category, score = self._categorize_article(article)
            
            if score >= self.min_relevance:
                article.category = category
                article.relevance_score = score
                article.teams_mentioned = self._extract_teams(article)
                categorized_articles.append(article)
        
        # Sort by relevance score (descending) and recency
        categorized_articles.sort(
            key=lambda a: (a.relevance_score, a.published_at),
            reverse=True
        )
        
        # Take top N articles
        filtered = categorized_articles[:max_items]
        
        logger.info(f"Filtered to {len(filtered)} major event articles")
        return filtered
    
    def _categorize_article(self, article: NewsArticle) -> tuple[str, float]:
        """Categorize an article and calculate its relevance score.
        
        Args:
            article: Article to categorize
        
        Returns:
            Tuple of (category, relevance_score)
        """
        text = f"{article.title} {article.description}".lower()
        
        # Count matches for each category
        category_scores: Dict[str, float] = {}
        
        for category, pattern in self.category_patterns.items():
            matches = pattern.findall(text)
            if matches:
                # Base score from number of keyword matches
                base_score = min(len(matches) * 0.2, 0.6)
                
                # Bonus for title matches (more important)
                title_matches = pattern.findall(article.title.lower())
                title_bonus = min(len(title_matches) * 0.15, 0.3)
                
                # Bonus for specific high-value keywords
                high_value_bonus = self._calculate_high_value_bonus(matches, category)
                
                category_scores[category] = base_score + title_bonus + high_value_bonus
        
        if not category_scores:
            return "general", 0.0
        
        # Get the category with highest score
        best_category = max(category_scores, key=category_scores.get)
        best_score = min(category_scores[best_category], 1.0)
        
        return best_category, best_score
    
    def _calculate_high_value_bonus(
        self, 
        matches: List[str], 
        category: str
    ) -> float:
        """Calculate bonus for high-value keyword matches.
        
        Args:
            matches: List of matched keywords
            category: The category being scored
        
        Returns:
            Bonus score
        """
        high_value_keywords = {
            "trade": {"blockbuster", "deal", "acquisition"},
            "injury": {"torn", "surgery", "out indefinitely"},
            "playoff": {"finals", "championship", "eliminated", "clinch"},
            "signing": {"max deal", "extension"},
            "suspension": {"suspended", "banned"},
            "milestone": {"all-time", "record", "historic"},
        }
        
        bonus = 0.0
        high_value = high_value_keywords.get(category, set())
        
        for match in matches:
            if match.lower() in high_value:
                bonus += 0.1
        
        return min(bonus, 0.2)
    
    def _extract_teams(self, article: NewsArticle) -> List[str]:
        """Extract mentioned team names from article.
        
        Args:
            article: Article to analyze
        
        Returns:
            List of mentioned team names
        """
        text = f"{article.title} {article.description}".lower()
        mentioned = []
        
        # Check NBA teams
        for team in NBA_TEAMS:
            if team in text:
                mentioned.append(team.title())
        
        # Check NBL teams
        for team in NBL_TEAMS:
            if team in text:
                mentioned.append(team.title())
        
        # Deduplicate while preserving order
        seen = set()
        unique = []
        for team in mentioned:
            if team not in seen:
                seen.add(team)
                unique.append(team)
        
        return unique[:5]  # Limit to 5 teams
    
    def get_category_summary(
        self, 
        articles: List[NewsArticle]
    ) -> Dict[str, int]:
        """Get a summary of articles by category.
        
        Args:
            articles: List of categorized articles
        
        Returns:
            Dictionary mapping category to count
        """
        summary: Dict[str, int] = {}
        
        for article in articles:
            category = article.category
            summary[category] = summary.get(category, 0) + 1
        
        return summary
