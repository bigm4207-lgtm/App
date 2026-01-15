#!/usr/bin/env python3
"""
Basketball News Digest - Main Entry Point

Fetches NBA and NBL scores along with major basketball news,
and sends a daily digest email.

Usage:
    python -m src.main                  # Run the digest
    python -m src.main --dry-run        # Preview without sending email
    python -m src.main --test-email     # Send a test email
    python -m src.main --date 2024-01-15  # Fetch for specific date
"""
import argparse
import logging
import sys
from datetime import datetime, timedelta
from typing import List, Optional

from .config import config, setup_logging
from .fetchers import NBAFetcher, NBLFetcher, NewsFetcher, FetchError
from .filters import NewsFilter
from .delivery import EmailFormatter, EmailSender
from .models import Game, NewsArticle


logger = logging.getLogger(__name__)


class BasketballDigest:
    """Main application class for Basketball News Digest."""
    
    def __init__(self):
        """Initialize the digest application."""
        self.nba_fetcher = NBAFetcher()
        self.nbl_fetcher = NBLFetcher()
        self.news_fetcher = NewsFetcher()
        self.news_filter = NewsFilter()
        self.email_formatter = EmailFormatter()
        self.email_sender = EmailSender()
    
    def run(
        self,
        date: Optional[str] = None,
        dry_run: bool = False,
    ) -> bool:
        """Run the digest process.
        
        Args:
            date: Optional date in YYYY-MM-DD format (defaults to yesterday)
            dry_run: If True, print output instead of sending email
        
        Returns:
            True if successful
        """
        if date is None:
            yesterday = datetime.now() - timedelta(days=1)
            date = yesterday.strftime("%Y-%m-%d")
        
        logger.info(f"Running Basketball Digest for {date}")
        
        # Fetch data
        nba_games = self._fetch_nba_games(date)
        nbl_games = self._fetch_nbl_games(date)
        news = self._fetch_and_filter_news()
        
        # Log summary
        logger.info(f"Fetched {len(nba_games)} NBA games, {len(nbl_games)} NBL games, {len(news)} news articles")
        
        if dry_run:
            self._print_digest(nba_games, nbl_games, news, date)
            return True
        
        # Format and send email
        return self._send_digest_email(nba_games, nbl_games, news, date)
    
    def _fetch_nba_games(self, date: str) -> List[Game]:
        """Fetch NBA games for the given date."""
        try:
            return self.nba_fetcher.fetch_games(date)
        except FetchError as e:
            logger.error(f"Failed to fetch NBA games: {e}")
            return []
    
    def _fetch_nbl_games(self, date: str) -> List[Game]:
        """Fetch NBL games for the given date."""
        try:
            return self.nbl_fetcher.fetch_games(date)
        except FetchError as e:
            logger.error(f"Failed to fetch NBL games: {e}")
            return []
    
    def _fetch_and_filter_news(self) -> List[NewsArticle]:
        """Fetch and filter news articles."""
        try:
            # Fetch raw news
            days_back = config.get("content.days_lookback", 1)
            articles = self.news_fetcher.fetch_news(days_back=days_back)
            
            # Filter for major events
            max_items = config.get("content.max_news_items", 10)
            return self.news_filter.filter_articles(articles, max_items=max_items)
            
        except Exception as e:
            logger.error(f"Failed to fetch/filter news: {e}")
            return []
    
    def _send_digest_email(
        self,
        nba_games: List[Game],
        nbl_games: List[Game],
        news: List[NewsArticle],
        date: str,
    ) -> bool:
        """Format and send the digest email."""
        try:
            # Format date for display
            display_date = datetime.strptime(date, "%Y-%m-%d").strftime("%B %d, %Y")
            
            # Create email content
            subject = self.email_formatter.create_subject(
                nba_games, nbl_games, news, 
                datetime.strptime(date, "%Y-%m-%d").strftime("%b %d")
            )
            html_content = self.email_formatter.format_html(
                nba_games, nbl_games, news, display_date
            )
            text_content = self.email_formatter.format_text(
                nba_games, nbl_games, news, display_date
            )
            
            # Send email
            self.email_sender.send(
                subject=subject,
                html_content=html_content,
                text_content=text_content,
            )
            
            logger.info("Digest email sent successfully")
            return True
            
        except Exception as e:
            logger.error(f"Failed to send digest email: {e}")
            return False
    
    def _print_digest(
        self,
        nba_games: List[Game],
        nbl_games: List[Game],
        news: List[NewsArticle],
        date: str,
    ) -> None:
        """Print digest to console (for dry run)."""
        display_date = datetime.strptime(date, "%Y-%m-%d").strftime("%B %d, %Y")
        
        print("\n" + "=" * 60)
        print(f"BASKETBALL DAILY DIGEST - {display_date}")
        print("=" * 60)
        
        print("\n--- NBA SCORES ---")
        if nba_games:
            for game in nba_games:
                playoff = " [PLAYOFF]" if game.is_playoff else ""
                print(f"  {game.score_display} ({game.status}){playoff}")
        else:
            print("  No NBA games")
        
        print("\n--- NBL SCORES ---")
        if nbl_games:
            for game in nbl_games:
                print(f"  {game.score_display} ({game.status})")
        else:
            print("  No NBL games")
        
        print("\n--- MAJOR NEWS ---")
        if news:
            for article in news:
                print(f"  [{article.category.upper()}] {article.title[:60]}...")
                if article.teams_mentioned:
                    print(f"    Teams: {', '.join(article.teams_mentioned)}")
        else:
            print("  No major news")
        
        print("\n" + "=" * 60)
    
    def send_test_email(self) -> bool:
        """Send a test email to verify configuration."""
        logger.info("Sending test email")
        return self.email_sender.send_test_email()
    
    def close(self) -> None:
        """Clean up resources."""
        self.nba_fetcher.close()
        self.nbl_fetcher.close()
        self.news_fetcher.close()


def parse_args() -> argparse.Namespace:
    """Parse command line arguments."""
    parser = argparse.ArgumentParser(
        description="Basketball News Digest - Daily NBA/NBL scores and news",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    
    parser.add_argument(
        "--date",
        type=str,
        help="Date to fetch scores for (YYYY-MM-DD format, defaults to yesterday)",
    )
    
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print digest to console instead of sending email",
    )
    
    parser.add_argument(
        "--test-email",
        action="store_true",
        help="Send a test email to verify configuration",
    )
    
    parser.add_argument(
        "--test-connection",
        action="store_true",
        help="Test SMTP connection without sending email",
    )
    
    parser.add_argument(
        "--log-file",
        type=str,
        help="Path to log file (defaults to console only)",
    )
    
    parser.add_argument(
        "--verbose", "-v",
        action="store_true",
        help="Enable verbose (debug) logging",
    )
    
    return parser.parse_args()


def main() -> int:
    """Main entry point."""
    args = parse_args()
    
    # Set up logging
    setup_logging(log_file=args.log_file)
    
    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)
    
    logger.info("Starting Basketball News Digest")
    
    try:
        digest = BasketballDigest()
        
        if args.test_connection:
            success = digest.email_sender.test_connection()
            return 0 if success else 1
        
        if args.test_email:
            success = digest.send_test_email()
            return 0 if success else 1
        
        success = digest.run(date=args.date, dry_run=args.dry_run)
        
        digest.close()
        
        return 0 if success else 1
        
    except KeyboardInterrupt:
        logger.info("Interrupted by user")
        return 130
    except Exception as e:
        logger.exception(f"Unexpected error: {e}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
