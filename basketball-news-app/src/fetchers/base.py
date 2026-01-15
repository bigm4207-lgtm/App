"""Base fetcher class with common functionality."""
import logging
import time
from abc import ABC, abstractmethod
from functools import wraps
from typing import Any, Callable, List, TypeVar

import requests
from requests.exceptions import RequestException

from ..models import Game, NewsArticle


logger = logging.getLogger(__name__)

T = TypeVar("T")


class FetchError(Exception):
    """Raised when data fetching fails after all retries."""
    pass


def retry_with_backoff(max_retries: int = 3, base_delay: float = 1.0) -> Callable:
    """Decorator to retry a function with exponential backoff.
    
    Args:
        max_retries: Maximum number of retry attempts
        base_delay: Initial delay in seconds between retries
    
    Returns:
        Decorated function with retry logic
    """
    def decorator(func: Callable[..., T]) -> Callable[..., T]:
        @wraps(func)
        def wrapper(*args: Any, **kwargs: Any) -> T:
            last_exception = None
            
            for attempt in range(max_retries):
                try:
                    return func(*args, **kwargs)
                except (RequestException, FetchError) as e:
                    last_exception = e
                    if attempt < max_retries - 1:
                        delay = base_delay * (2 ** attempt)
                        logger.warning(
                            f"Attempt {attempt + 1}/{max_retries} failed: {e}. "
                            f"Retrying in {delay:.1f}s..."
                        )
                        time.sleep(delay)
                    else:
                        logger.error(f"All {max_retries} attempts failed: {e}")
            
            raise FetchError(
                f"Failed after {max_retries} attempts: {last_exception}"
            )
        return wrapper
    return decorator


class BaseFetcher(ABC):
    """Abstract base class for data fetchers."""
    
    def __init__(self, base_url: str, rate_limit: int = 30):
        """Initialize the fetcher.
        
        Args:
            base_url: Base URL for API/website
            rate_limit: Maximum requests per minute
        """
        self.base_url = base_url.rstrip("/")
        self.rate_limit = rate_limit
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": "BasketballNewsDigest/1.0",
            "Accept": "application/json",
        })
        self._last_request_time = 0.0
    
    def _rate_limit_wait(self) -> None:
        """Wait if necessary to respect rate limits."""
        if self.rate_limit <= 0:
            return
        
        min_interval = 60.0 / self.rate_limit
        elapsed = time.time() - self._last_request_time
        
        if elapsed < min_interval:
            sleep_time = min_interval - elapsed
            time.sleep(sleep_time)
        
        self._last_request_time = time.time()
    
    @retry_with_backoff(max_retries=3, base_delay=1.0)
    def _make_request(
        self,
        endpoint: str,
        method: str = "GET",
        params: dict = None,
        headers: dict = None,
        timeout: int = 30,
    ) -> requests.Response:
        """Make an HTTP request with rate limiting and retries.
        
        Args:
            endpoint: API endpoint (will be appended to base_url)
            method: HTTP method
            params: Query parameters
            headers: Additional headers
            timeout: Request timeout in seconds
        
        Returns:
            Response object
        
        Raises:
            FetchError: If request fails after all retries
        """
        self._rate_limit_wait()
        
        url = f"{self.base_url}{endpoint}" if not endpoint.startswith("http") else endpoint
        
        request_headers = dict(self.session.headers)
        if headers:
            request_headers.update(headers)
        
        logger.debug(f"Making {method} request to {url}")
        
        response = self.session.request(
            method=method,
            url=url,
            params=params,
            headers=request_headers,
            timeout=timeout,
        )
        
        response.raise_for_status()
        return response
    
    @abstractmethod
    def fetch_games(self, date: str = None) -> List[Game]:
        """Fetch games for a given date.
        
        Args:
            date: Date string in YYYY-MM-DD format. If None, fetch yesterday's games.
        
        Returns:
            List of Game objects
        """
        pass
    
    def close(self) -> None:
        """Close the session."""
        self.session.close()
    
    def __enter__(self) -> "BaseFetcher":
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        self.close()
