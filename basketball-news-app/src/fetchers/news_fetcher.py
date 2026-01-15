"""News fetcher using NewsAPI and RSS feeds."""
import hashlib
import logging
from datetime import datetime, timedelta
from typing import List, Optional
from urllib.parse import urlparse

import feedparser

from .base import BaseFetcher, FetchError
from ..models import NewsArticle
from ..config import config


logger = logging.getLogger(__name__)


class NewsFetcher(BaseFetcher):
    """Fetcher for basketball news using NewsAPI and RSS feeds."""
    
    def __init__(self):
        """Initialize the news fetcher."""
        api_config = config.get("apis.newsapi", {})
        base_url = api_config.get("base_url", "https://newsapi.org/v2")
        
        super().__init__(base_url=base_url, rate_limit=10)
        
        self.api_key = api_config.get("api_key")
        self.rss_feeds = config.get("apis.rss_feeds", [])
        
        if self.api_key:
            self.session.headers.update({
                "X-Api-Key": self.api_key,
            })
    
    def fetch_news(self, days_back: int = 1) -> List[NewsArticle]:
        """Fetch basketball news from multiple sources.
        
        Args:
            days_back: Number of days back to search for news
        
        Returns:
            List of NewsArticle objects
        """
        logger.info(f"Fetching basketball news from the last {days_back} day(s)")
        
        articles = []
        
        # Try NewsAPI first if we have an API key
        if self.api_key:
            try:
                newsapi_articles = self._fetch_from_newsapi(days_back)
                articles.extend(newsapi_articles)
                logger.info(f"Found {len(newsapi_articles)} articles from NewsAPI")
            except Exception as e:
                logger.warning(f"Failed to fetch from NewsAPI: {e}")
        else:
            logger.info("No NewsAPI key configured, skipping NewsAPI")
        
        # Always try RSS feeds as they don't require API keys
        try:
            rss_articles = self._fetch_from_rss_feeds(days_back)
            articles.extend(rss_articles)
            logger.info(f"Found {len(rss_articles)} articles from RSS feeds")
        except Exception as e:
            logger.warning(f"Failed to fetch from RSS feeds: {e}")
        
        # Deduplicate articles
        articles = self._deduplicate_articles(articles)
        
        logger.info(f"Total unique articles: {len(articles)}")
        return articles
    
    def _fetch_from_newsapi(self, days_back: int) -> List[NewsArticle]:
        """Fetch news from NewsAPI.
        
        Args:
            days_back: Number of days back to search
        
        Returns:
            List of NewsArticle objects
        """
        articles = []
        from_date = (datetime.now() - timedelta(days=days_back)).strftime("%Y-%m-%d")
        
        # Search queries for basketball news
        queries = [
            "NBA basketball",
            "NBL basketball Australia",
            "NBA trade",
            "NBA injury",
            "NBA playoffs",
        ]
        
        for query in queries:
            try:
                response = self._make_request(
                    endpoint="/everything",
                    params={
                        "q": query,
                        "from": from_date,
                        "language": "en",
                        "sortBy": "relevancy",
                        "pageSize": 20,
                    }
                )
                
                data = response.json()
                
                if data.get("status") != "ok":
                    logger.warning(f"NewsAPI error for query '{query}': {data.get('message')}")
                    continue
                
                for article_data in data.get("articles", []):
                    article = self._parse_newsapi_article(article_data)
                    if article:
                        articles.append(article)
                        
            except Exception as e:
                logger.warning(f"Failed to fetch NewsAPI for query '{query}': {e}")
        
        return articles
    
    def _parse_newsapi_article(self, data: dict) -> Optional[NewsArticle]:
        """Parse NewsAPI article data into NewsArticle object.
        
        Args:
            data: Article data from NewsAPI
        
        Returns:
            NewsArticle object or None
        """
        try:
            title = data.get("title", "")
            description = data.get("description", "") or ""
            
            # Skip articles with missing essential data
            if not title or title == "[Removed]":
                return None
            
            # Generate unique ID from URL
            url = data.get("url", "")
            article_id = hashlib.md5(url.encode()).hexdigest()[:12]
            
            # Parse published date
            published_str = data.get("publishedAt", "")
            try:
                published_at = datetime.fromisoformat(published_str.replace("Z", "+00:00"))
            except (ValueError, AttributeError):
                published_at = datetime.now()
            
            # Extract source name
            source = data.get("source", {}).get("name", "Unknown")
            
            return NewsArticle(
                id=article_id,
                title=title,
                description=description,
                source=source,
                url=url,
                published_at=published_at,
                image_url=data.get("urlToImage"),
            )
            
        except Exception as e:
            logger.debug(f"Failed to parse NewsAPI article: {e}")
            return None
    
    def _fetch_from_rss_feeds(self, days_back: int) -> List[NewsArticle]:
        """Fetch news from RSS feeds.
        
        Args:
            days_back: Number of days back to include
        
        Returns:
            List of NewsArticle objects
        """
        articles = []
        cutoff_date = datetime.now() - timedelta(days=days_back)
        
        # Default feeds if none configured
        feeds = self.rss_feeds or [
            {"name": "ESPN NBA", "url": "https://www.espn.com/espn/rss/nba/news"},
        ]
        
        for feed_config in feeds:
            try:
                feed_url = feed_config.get("url", "")
                feed_name = feed_config.get("name", urlparse(feed_url).netloc)
                
                logger.debug(f"Fetching RSS feed: {feed_name}")
                
                feed = feedparser.parse(feed_url)
                
                for entry in feed.entries:
                    article = self._parse_rss_entry(entry, feed_name)
                    
                    if article and article.published_at >= cutoff_date:
                        articles.append(article)
                        
            except Exception as e:
                logger.warning(f"Failed to fetch RSS feed {feed_config}: {e}")
        
        return articles
    
    def _parse_rss_entry(self, entry: dict, source: str) -> Optional[NewsArticle]:
        """Parse RSS feed entry into NewsArticle object.
        
        Args:
            entry: RSS feed entry from feedparser
            source: Name of the RSS feed source
        
        Returns:
            NewsArticle object or None
        """
        try:
            title = entry.get("title", "")
            
            # Skip if no title
            if not title:
                return None
            
            # Get description/summary
            description = entry.get("summary", "") or entry.get("description", "")
            # Strip HTML tags from description
            if description:
                from html import unescape
                import re
                description = unescape(description)
                description = re.sub(r"<[^>]+>", "", description)
                description = description[:500]  # Limit length
            
            # Get URL
            url = entry.get("link", "")
            article_id = hashlib.md5(url.encode()).hexdigest()[:12]
            
            # Parse published date
            published_at = datetime.now()
            if pub_parsed := entry.get("published_parsed"):
                try:
                    from time import mktime
                    published_at = datetime.fromtimestamp(mktime(pub_parsed))
                except (ValueError, TypeError, OverflowError):
                    pass
            
            # Get image URL if available
            image_url = None
            if media := entry.get("media_content"):
                if isinstance(media, list) and media:
                    image_url = media[0].get("url")
            elif enclosures := entry.get("enclosures"):
                for enc in enclosures:
                    if "image" in enc.get("type", ""):
                        image_url = enc.get("href")
                        break
            
            return NewsArticle(
                id=article_id,
                title=title,
                description=description,
                source=source,
                url=url,
                published_at=published_at,
                image_url=image_url,
            )
            
        except Exception as e:
            logger.debug(f"Failed to parse RSS entry: {e}")
            return None
    
    def _deduplicate_articles(self, articles: List[NewsArticle]) -> List[NewsArticle]:
        """Remove duplicate articles based on URL and title similarity.
        
        Args:
            articles: List of articles to deduplicate
        
        Returns:
            Deduplicated list of articles
        """
        seen_urls = set()
        seen_titles = set()
        unique_articles = []
        
        for article in articles:
            # Skip if we've seen this URL
            if article.url in seen_urls:
                continue
            
            # Skip if title is too similar to one we've seen
            title_lower = article.title.lower()
            title_words = set(title_lower.split())
            
            is_duplicate = False
            for seen_title in seen_titles:
                seen_words = set(seen_title.split())
                # Check word overlap
                overlap = len(title_words & seen_words)
                if overlap >= min(len(title_words), len(seen_words)) * 0.7:
                    is_duplicate = True
                    break
            
            if is_duplicate:
                continue
            
            seen_urls.add(article.url)
            seen_titles.add(title_lower)
            unique_articles.append(article)
        
        return unique_articles
    
    def fetch_games(self, date: str = None) -> List:
        """Not implemented for news fetcher."""
        raise NotImplementedError("NewsFetcher does not fetch games")
