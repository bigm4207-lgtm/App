"""NBL (Australian National Basketball League) data fetcher using web scraping."""
import logging
import re
from datetime import datetime, timedelta
from typing import List, Optional

from bs4 import BeautifulSoup

from .base import BaseFetcher, FetchError
from ..models import Game, Team
from ..config import config


logger = logging.getLogger(__name__)


# NBL Team mappings for abbreviations
NBL_TEAMS = {
    "Melbourne United": "MEL",
    "Sydney Kings": "SYD",
    "Perth Wildcats": "PER",
    "Brisbane Bullets": "BNE",
    "Adelaide 36ers": "ADL",
    "New Zealand Breakers": "NZB",
    "Illawarra Hawks": "ILL",
    "South East Melbourne Phoenix": "SEM",
    "Cairns Taipans": "CNS",
    "Tasmania JackJumpers": "TAS",
}


class NBLFetcher(BaseFetcher):
    """Fetcher for NBL game data using web scraping."""
    
    def __init__(self):
        """Initialize the NBL fetcher."""
        scraper_config = config.get("apis.nbl_scraper", {})
        base_url = scraper_config.get("base_url", "https://nbl.com.au")
        
        super().__init__(base_url=base_url, rate_limit=10)
        
        self.scores_path = scraper_config.get("scores_path", "/scores")
        self.backup_url = scraper_config.get(
            "backup_url", 
            "https://www.flashscore.com.au/basketball/australia/nbl"
        )
        
        # Update headers for web scraping
        self.session.headers.update({
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "en-US,en;q=0.5",
        })
    
    def fetch_games(self, date: str = None) -> List[Game]:
        """Fetch NBL games for a given date.
        
        Args:
            date: Date string in YYYY-MM-DD format. If None, fetch yesterday's games.
        
        Returns:
            List of Game objects
        """
        if date is None:
            yesterday = datetime.now() - timedelta(days=1)
            date = yesterday.strftime("%Y-%m-%d")
        
        logger.info(f"Fetching NBL games for {date}")
        
        try:
            # Try primary source first
            games = self._fetch_from_nbl_website(date)
            
            if not games:
                logger.info("No games from primary source, trying backup...")
                games = self._fetch_from_flashscore(date)
            
            logger.info(f"Found {len(games)} NBL games for {date}")
            return games
            
        except Exception as e:
            logger.error(f"Failed to fetch NBL games: {e}")
            # Return empty list instead of raising - NBL data is secondary
            return []
    
    def _fetch_from_nbl_website(self, date: str) -> List[Game]:
        """Fetch games from the official NBL website.
        
        Args:
            date: Date string in YYYY-MM-DD format
        
        Returns:
            List of Game objects
        """
        try:
            # Try to fetch the scores page
            response = self._make_request(endpoint=self.scores_path)
            soup = BeautifulSoup(response.text, "lxml")
            
            games = []
            
            # Look for game containers - structure may vary
            # This is a generic approach that may need adjustment
            game_containers = soup.find_all("div", class_=re.compile(r"game|match|fixture", re.I))
            
            for container in game_containers:
                game = self._parse_nbl_game_container(container, date)
                if game:
                    games.append(game)
            
            # Alternative: look for table rows
            if not games:
                game_rows = soup.find_all("tr", class_=re.compile(r"game|match", re.I))
                for row in game_rows:
                    game = self._parse_nbl_game_row(row, date)
                    if game:
                        games.append(game)
            
            return games
            
        except Exception as e:
            logger.warning(f"Failed to fetch from NBL website: {e}")
            return []
    
    def _parse_nbl_game_container(self, container, date: str) -> Optional[Game]:
        """Parse a game container element into a Game object.
        
        Args:
            container: BeautifulSoup element containing game data
            date: Date string
        
        Returns:
            Game object or None
        """
        try:
            # Extract team names
            team_elements = container.find_all(class_=re.compile(r"team", re.I))
            if len(team_elements) < 2:
                return None
            
            # Extract scores
            score_elements = container.find_all(class_=re.compile(r"score|points", re.I))
            
            away_team_name = team_elements[0].get_text(strip=True)
            home_team_name = team_elements[1].get_text(strip=True)
            
            away_score = 0
            home_score = 0
            
            if len(score_elements) >= 2:
                away_score = self._extract_score(score_elements[0].get_text(strip=True))
                home_score = self._extract_score(score_elements[1].get_text(strip=True))
            
            # Determine status
            status_elem = container.find(class_=re.compile(r"status|state", re.I))
            status = "final" if status_elem and "final" in status_elem.get_text(strip=True).lower() else "scheduled"
            
            return self._create_game(
                away_team_name, home_team_name,
                away_score, home_score,
                status, date
            )
            
        except Exception as e:
            logger.debug(f"Failed to parse game container: {e}")
            return None
    
    def _parse_nbl_game_row(self, row, date: str) -> Optional[Game]:
        """Parse a table row into a Game object.
        
        Args:
            row: BeautifulSoup tr element
            date: Date string
        
        Returns:
            Game object or None
        """
        try:
            cells = row.find_all("td")
            if len(cells) < 3:
                return None
            
            # Typical structure: Away Team | Score | Home Team
            away_team_name = cells[0].get_text(strip=True)
            score_text = cells[1].get_text(strip=True)
            home_team_name = cells[2].get_text(strip=True)
            
            # Parse score (e.g., "95 - 102")
            score_match = re.search(r"(\d+)\s*[-:]\s*(\d+)", score_text)
            if score_match:
                away_score = int(score_match.group(1))
                home_score = int(score_match.group(2))
                status = "final"
            else:
                away_score = 0
                home_score = 0
                status = "scheduled"
            
            return self._create_game(
                away_team_name, home_team_name,
                away_score, home_score,
                status, date
            )
            
        except Exception as e:
            logger.debug(f"Failed to parse game row: {e}")
            return None
    
    def _fetch_from_flashscore(self, date: str) -> List[Game]:
        """Fetch games from FlashScore as backup.
        
        Args:
            date: Date string in YYYY-MM-DD format
        
        Returns:
            List of Game objects
        """
        try:
            # FlashScore uses JavaScript heavily, so basic scraping may be limited
            # This is a simplified approach
            response = self._make_request(endpoint=self.backup_url)
            soup = BeautifulSoup(response.text, "lxml")
            
            games = []
            
            # Look for event rows
            event_rows = soup.find_all("div", class_=re.compile(r"event|match", re.I))
            
            for row in event_rows:
                # Extract team names and scores
                participants = row.find_all(class_=re.compile(r"participant|team", re.I))
                if len(participants) >= 2:
                    away_team = participants[0].get_text(strip=True)
                    home_team = participants[1].get_text(strip=True)
                    
                    scores = row.find_all(class_=re.compile(r"score", re.I))
                    away_score = self._extract_score(scores[0].get_text(strip=True)) if scores else 0
                    home_score = self._extract_score(scores[1].get_text(strip=True)) if len(scores) > 1 else 0
                    
                    game = self._create_game(
                        away_team, home_team,
                        away_score, home_score,
                        "final" if away_score > 0 or home_score > 0 else "scheduled",
                        date
                    )
                    if game:
                        games.append(game)
            
            return games
            
        except Exception as e:
            logger.warning(f"Failed to fetch from FlashScore: {e}")
            return []
    
    def _extract_score(self, text: str) -> int:
        """Extract numeric score from text.
        
        Args:
            text: Text potentially containing a score
        
        Returns:
            Integer score or 0
        """
        match = re.search(r"\d+", text)
        return int(match.group()) if match else 0
    
    def _create_game(
        self,
        away_team_name: str,
        home_team_name: str,
        away_score: int,
        home_score: int,
        status: str,
        date: str
    ) -> Optional[Game]:
        """Create a Game object from parsed data.
        
        Args:
            away_team_name: Name of away team
            home_team_name: Name of home team
            away_score: Away team score
            home_score: Home team score
            status: Game status
            date: Date string
        
        Returns:
            Game object or None
        """
        try:
            # Clean team names and get abbreviations
            away_team_clean = self._clean_team_name(away_team_name)
            home_team_clean = self._clean_team_name(home_team_name)
            
            away_abbrev = self._get_team_abbreviation(away_team_clean)
            home_abbrev = self._get_team_abbreviation(home_team_clean)
            
            away_team = Team(
                id=away_abbrev.lower(),
                name=away_team_clean,
                abbreviation=away_abbrev,
            )
            
            home_team = Team(
                id=home_abbrev.lower(),
                name=home_team_clean,
                abbreviation=home_abbrev,
            )
            
            game_date = datetime.strptime(date, "%Y-%m-%d")
            
            return Game(
                id=f"nbl-{away_abbrev}-{home_abbrev}-{date}",
                league="NBL",
                home_team=home_team,
                away_team=away_team,
                home_score=home_score,
                away_score=away_score,
                status=status,
                game_date=game_date,
            )
            
        except Exception as e:
            logger.debug(f"Failed to create game: {e}")
            return None
    
    def _clean_team_name(self, name: str) -> str:
        """Clean and normalize team name.
        
        Args:
            name: Raw team name
        
        Returns:
            Cleaned team name
        """
        # Remove extra whitespace and common suffixes
        name = re.sub(r"\s+", " ", name).strip()
        name = re.sub(r"\s*\(.*?\)\s*", "", name)  # Remove parenthetical content
        return name
    
    def _get_team_abbreviation(self, team_name: str) -> str:
        """Get the abbreviation for a team name.
        
        Args:
            team_name: Full team name
        
        Returns:
            Team abbreviation
        """
        # Check exact match
        if team_name in NBL_TEAMS:
            return NBL_TEAMS[team_name]
        
        # Check partial match
        team_lower = team_name.lower()
        for full_name, abbrev in NBL_TEAMS.items():
            if full_name.lower() in team_lower or team_lower in full_name.lower():
                return abbrev
        
        # Generate from first letters
        words = team_name.split()
        if len(words) >= 2:
            return "".join(w[0].upper() for w in words[:3])
        
        return team_name[:3].upper()
