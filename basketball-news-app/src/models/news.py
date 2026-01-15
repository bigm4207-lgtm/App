"""News article data model."""
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional, List


@dataclass
class NewsArticle:
    """Represents a news article about basketball."""
    id: str
    title: str
    description: str
    source: str
    url: str
    published_at: datetime
    category: str = "general"  # trade, injury, playoff, signing, suspension, milestone, general
    relevance_score: float = 0.0  # 0.0 to 1.0
    teams_mentioned: List[str] = field(default_factory=list)
    image_url: Optional[str] = None
    
    @property
    def is_major_event(self) -> bool:
        """Check if this is a major event based on category."""
        major_categories = {"trade", "injury", "playoff", "signing", "suspension", "milestone"}
        return self.category in major_categories
    
    @property
    def category_emoji(self) -> str:
        """Get emoji for the article category."""
        emojis = {
            "trade": "🔄",
            "injury": "🏥",
            "playoff": "🏆",
            "signing": "✍️",
            "suspension": "🚫",
            "milestone": "⭐",
            "general": "📰",
        }
        return emojis.get(self.category, "📰")
    
    def to_dict(self) -> dict:
        """Convert to dictionary for serialization."""
        return {
            "id": self.id,
            "title": self.title,
            "description": self.description,
            "source": self.source,
            "url": self.url,
            "published_at": self.published_at.isoformat(),
            "category": self.category,
            "relevance_score": self.relevance_score,
            "teams_mentioned": self.teams_mentioned,
            "image_url": self.image_url,
        }
    
    @classmethod
    def from_dict(cls, data: dict) -> "NewsArticle":
        """Create NewsArticle from dictionary."""
        return cls(
            id=data["id"],
            title=data["title"],
            description=data["description"],
            source=data["source"],
            url=data["url"],
            published_at=datetime.fromisoformat(data["published_at"]),
            category=data.get("category", "general"),
            relevance_score=data.get("relevance_score", 0.0),
            teams_mentioned=data.get("teams_mentioned", []),
            image_url=data.get("image_url"),
        )
    
    def __str__(self) -> str:
        return f"[{self.category_emoji} {self.category.upper()}] {self.title}"
