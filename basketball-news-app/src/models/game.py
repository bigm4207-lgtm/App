"""Game and Team data models."""
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional


@dataclass
class Team:
    """Represents a basketball team."""
    id: str
    name: str
    abbreviation: str
    logo_url: Optional[str] = None
    
    def __str__(self) -> str:
        return f"{self.name} ({self.abbreviation})"


@dataclass
class Game:
    """Represents a basketball game with scores."""
    id: str
    league: str  # NBA or NBL
    home_team: Team
    away_team: Team
    home_score: int
    away_score: int
    status: str  # scheduled, in_progress, final
    game_date: datetime
    venue: Optional[str] = None
    is_playoff: bool = False
    
    @property
    def winner(self) -> Optional[Team]:
        """Return the winning team, or None if game not finished."""
        if self.status.lower() != "final":
            return None
        return self.home_team if self.home_score > self.away_score else self.away_team
    
    @property
    def score_display(self) -> str:
        """Format score for display."""
        return f"{self.away_team.abbreviation} {self.away_score} @ {self.home_team.abbreviation} {self.home_score}"
    
    def to_dict(self) -> dict:
        """Convert to dictionary for serialization."""
        return {
            "id": self.id,
            "league": self.league,
            "home_team": {
                "id": self.home_team.id,
                "name": self.home_team.name,
                "abbreviation": self.home_team.abbreviation,
                "logo_url": self.home_team.logo_url,
            },
            "away_team": {
                "id": self.away_team.id,
                "name": self.away_team.name,
                "abbreviation": self.away_team.abbreviation,
                "logo_url": self.away_team.logo_url,
            },
            "home_score": self.home_score,
            "away_score": self.away_score,
            "status": self.status,
            "game_date": self.game_date.isoformat(),
            "venue": self.venue,
            "is_playoff": self.is_playoff,
        }
    
    @classmethod
    def from_dict(cls, data: dict) -> "Game":
        """Create Game from dictionary."""
        return cls(
            id=data["id"],
            league=data["league"],
            home_team=Team(
                id=data["home_team"]["id"],
                name=data["home_team"]["name"],
                abbreviation=data["home_team"]["abbreviation"],
                logo_url=data["home_team"].get("logo_url"),
            ),
            away_team=Team(
                id=data["away_team"]["id"],
                name=data["away_team"]["name"],
                abbreviation=data["away_team"]["abbreviation"],
                logo_url=data["away_team"].get("logo_url"),
            ),
            home_score=data["home_score"],
            away_score=data["away_score"],
            status=data["status"],
            game_date=datetime.fromisoformat(data["game_date"]),
            venue=data.get("venue"),
            is_playoff=data.get("is_playoff", False),
        )
