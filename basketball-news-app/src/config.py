"""Configuration management for Basketball News Digest App."""
import os
import logging
from pathlib import Path
from typing import Any, Dict, Optional

import yaml
from dotenv import load_dotenv


# Load environment variables from .env file
load_dotenv()


class Config:
    """Application configuration manager."""
    
    _instance: Optional["Config"] = None
    _config: Dict[str, Any] = {}
    
    def __new__(cls) -> "Config":
        """Singleton pattern to ensure only one config instance."""
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._load_config()
        return cls._instance
    
    def _load_config(self) -> None:
        """Load configuration from YAML file and environment variables."""
        config_path = self._find_config_file()
        
        if config_path and config_path.exists():
            with open(config_path, "r") as f:
                self._config = yaml.safe_load(f) or {}
        else:
            self._config = self._get_default_config()
        
        # Override with environment variables
        self._load_env_overrides()
    
    def _find_config_file(self) -> Optional[Path]:
        """Find the configuration file in various locations."""
        possible_paths = [
            Path("config/settings.yaml"),
            Path("../config/settings.yaml"),
            Path(__file__).parent.parent / "config" / "settings.yaml",
        ]
        
        for path in possible_paths:
            if path.exists():
                return path
        return None
    
    def _get_default_config(self) -> Dict[str, Any]:
        """Return default configuration if no config file found."""
        return {
            "app": {
                "name": "Basketball News Digest",
                "timezone": "UTC",
                "digest_time": "08:00",
            },
            "email": {
                "smtp_server": "smtp.gmail.com",
                "smtp_port": 587,
                "use_tls": True,
            },
            "apis": {
                "balldontlie": {
                    "base_url": "https://api.balldontlie.io/v1",
                    "rate_limit": 30,
                },
                "nbl_scraper": {
                    "base_url": "https://nbl.com.au",
                    "scores_path": "/scores",
                },
                "newsapi": {
                    "base_url": "https://newsapi.org/v2",
                },
            },
            "content": {
                "leagues": ["NBA", "NBL"],
                "max_news_items": 10,
                "include_scores": True,
                "days_lookback": 1,
            },
            "news_filter": {
                "minimum_relevance_score": 0.4,
            },
        }
    
    def _load_env_overrides(self) -> None:
        """Override config values with environment variables."""
        # Email settings
        if email_address := os.getenv("EMAIL_ADDRESS"):
            self._config.setdefault("email", {})["sender_email"] = email_address
        
        if email_password := os.getenv("EMAIL_PASSWORD"):
            self._config.setdefault("email", {})["password"] = email_password
        
        if recipient_email := os.getenv("RECIPIENT_EMAIL"):
            self._config.setdefault("email", {})["recipient_email"] = recipient_email
        
        # API keys
        if newsapi_key := os.getenv("NEWSAPI_KEY"):
            self._config.setdefault("apis", {}).setdefault("newsapi", {})["api_key"] = newsapi_key
    
    def get(self, key: str, default: Any = None) -> Any:
        """Get a configuration value using dot notation (e.g., 'email.smtp_server')."""
        keys = key.split(".")
        value = self._config
        
        for k in keys:
            if isinstance(value, dict):
                value = value.get(k)
            else:
                return default
            
            if value is None:
                return default
        
        return value
    
    @property
    def email_config(self) -> Dict[str, Any]:
        """Get email configuration."""
        return self._config.get("email", {})
    
    @property
    def api_config(self) -> Dict[str, Any]:
        """Get API configuration."""
        return self._config.get("apis", {})
    
    @property
    def content_config(self) -> Dict[str, Any]:
        """Get content configuration."""
        return self._config.get("content", {})
    
    @property
    def news_filter_config(self) -> Dict[str, Any]:
        """Get news filter configuration."""
        return self._config.get("news_filter", {})


def setup_logging(log_file: Optional[str] = None) -> None:
    """Configure logging for the application."""
    handlers = [logging.StreamHandler()]
    
    if log_file:
        log_path = Path(log_file)
        log_path.parent.mkdir(parents=True, exist_ok=True)
        handlers.append(logging.FileHandler(log_path))
    
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        handlers=handlers,
    )


# Create global config instance
config = Config()
