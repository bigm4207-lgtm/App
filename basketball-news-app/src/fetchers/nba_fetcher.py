"""NBA data fetcher using balldontlie.io API."""
import logging
from datetime import datetime, timedelta
from typing import List, Optional

from .base import BaseFetcher, FetchError
from ..models import Game, Team
from ..config import config


logger = logging.getLogger(__name__)


class NBAFetcher(BaseFetcher):
    """Fetcher for NBA game data using balldontlie.io API."""
    
    def __init__(self):
        """Initialize the NBA fetcher."""
        api_config = config.get("apis.balldontlie", {})
        base_url = api_config.get("base_url", "https://api.balldontlie.io/v1")
        rate_limit = api_config.get("rate_limit", 30)
        
        super().__init__(base_url=base_url, rate_limit=rate_limit)
        
        # balldontlie.io API may require an API key in headers
        # Free tier works without it but with stricter rate limits
        self.session.headers.update({
            "Accept": "application/json",
        })
    
    def fetch_games(self, date: str = None) -> List[Game]:
        """Fetch NBA games for a given date.
        
        Args:
            date: Date string in YYYY-MM-DD format. If None, fetch yesterday's games.
        
        Returns:
            List of Game objects
        """
        if date is None:
            # Default to yesterday's games
            yesterday = datetime.now() - timedelta(days=1)
            date = yesterday.strftime("%Y-%m-%d")
        
        logger.info(f"Fetching NBA games for {date}")
        
        try:
            games = self._fetch_games_from_api(date)
            logger.info(f"Found {len(games)} NBA games for {date}")
            return games
        except Exception as e:
            logger.error(f"Failed to fetch NBA games: {e}")
            raise FetchError(f"Failed to fetch NBA games: {e}")
    
    def _fetch_games_from_api(self, date: str) -> List[Game]:
        """Fetch games from the balldontlie.io API.
        
        Args:
            date: Date string in YYYY-MM-DD format
        
        Returns:
            List of Game objects
        """
        games = []
        page = 1
        per_page = 100
        
        while True:
            response = self._make_request(
                endpoint="/games",
                params={
                    "dates[]": date,
                    "page": page,
                    "per_page": per_page,
                }
            )
            
            data = response.json()
            game_data = data.get("data", [])
            
            for game_json in game_data:
                game = self._parse_game(game_json)
                if game:
                    games.append(game)
            
            # Check if there are more pages
            meta = data.get("meta", {})
            next_page = meta.get("next_page")
            
            if not next_page or not game_data:
                break
            
            page = next_page
        
        return games
    
    def _parse_game(self, game_json: dict) -> Optional[Game]:
        """Parse game JSON into Game object.
        
        Args:
            game_json: Game data from API
        
        Returns:
            Game object or None if parsing fails
        """
        try:
            home_team_data = game_json.get("home_team", {})
            away_team_data = game_json.get("visitor_team", {})
            
            home_team = Team(
                id=str(home_team_data.get("id", "")),
                name=home_team_data.get("full_name", "Unknown"),
                abbreviation=home_team_data.get("abbreviation", "UNK"),
            )
            
            away_team = Team(
                id=str(away_team_data.get("id", "")),
                name=away_team_data.get("full_name", "Unknown"),
                abbreviation=away_team_data.get("abbreviation", "UNK"),
            )
            
            # Determine game status
            status = game_json.get("status", "scheduled")
            if status == "Final":
                status = "final"
            elif "Q" in str(status) or "Half" in str(status):
                status = "in_progress"
            else:
                status = "scheduled"
            
            # Parse date
            date_str = game_json.get("date", "")
            try:
                game_date = datetime.fromisoformat(date_str.replace("Z", "+00:00"))
            except (ValueError, AttributeError):
                game_date = datetime.now()
            
            # Check if playoff game
            is_playoff = game_json.get("postseason", False)
            
            return Game(
                id=str(game_json.get("id", "")),
                league="NBA",
                home_team=home_team,
                away_team=away_team,
                home_score=game_json.get("home_team_score", 0),
                away_score=game_json.get("visitor_team_score", 0),
                status=status,
                game_date=game_date,
                is_playoff=is_playoff,
            )
        except Exception as e:
            logger.warning(f"Failed to parse game: {e}")
            return None
    
    def fetch_teams(self) -> List[Team]:
        """Fetch all NBA teams.
        
        Returns:
            List of Team objects
        """
        logger.info("Fetching NBA teams")
        
        response = self._make_request(endpoint="/teams")
        data = response.json()
        
        teams = []
        for team_json in data.get("data", []):
            team = Team(
                id=str(team_json.get("id", "")),
                name=team_json.get("full_name", "Unknown"),
                abbreviation=team_json.get("abbreviation", "UNK"),
            )
            teams.append(team)
        
        logger.info(f"Found {len(teams)} NBA teams")
        return teams
