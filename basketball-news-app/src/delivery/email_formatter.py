"""Email formatter for creating HTML digest emails."""
import logging
from datetime import datetime
from pathlib import Path
from typing import List, Optional

from jinja2 import Environment, FileSystemLoader, select_autoescape

from ..models import Game, NewsArticle


logger = logging.getLogger(__name__)


# Embedded HTML template (fallback if template file not found)
DEFAULT_HTML_TEMPLATE = '''
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Basketball Daily Digest - {{ date }}</title>
    <style>
        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif;
            line-height: 1.6;
            color: #333;
            max-width: 600px;
            margin: 0 auto;
            padding: 20px;
            background-color: #f5f5f5;
        }
        .container {
            background-color: #ffffff;
            border-radius: 8px;
            padding: 20px;
            box-shadow: 0 2px 4px rgba(0,0,0,0.1);
        }
        header {
            text-align: center;
            border-bottom: 2px solid #e74c3c;
            padding-bottom: 15px;
            margin-bottom: 20px;
        }
        h1 {
            color: #e74c3c;
            margin: 0;
            font-size: 24px;
        }
        .date {
            color: #666;
            font-size: 14px;
            margin-top: 5px;
        }
        h2 {
            color: #2c3e50;
            font-size: 18px;
            border-bottom: 1px solid #eee;
            padding-bottom: 8px;
            margin-top: 25px;
        }
        .league-icon {
            margin-right: 8px;
        }
        .no-games {
            color: #999;
            font-style: italic;
            padding: 10px 0;
        }
        .game-card {
            background-color: #f8f9fa;
            border-radius: 6px;
            padding: 12px;
            margin: 10px 0;
            border-left: 4px solid #3498db;
        }
        .game-card.playoff {
            border-left-color: #f39c12;
        }
        .teams {
            display: flex;
            justify-content: space-between;
            align-items: center;
            font-size: 14px;
        }
        .team {
            flex: 1;
        }
        .team.winner {
            font-weight: bold;
        }
        .score {
            font-size: 18px;
            font-weight: bold;
            color: #2c3e50;
            padding: 0 10px;
        }
        .at-symbol {
            color: #999;
            padding: 0 5px;
        }
        .game-status {
            font-size: 12px;
            color: #666;
            margin-top: 5px;
            text-transform: uppercase;
        }
        .game-status.final {
            color: #27ae60;
        }
        .playoff-badge {
            background-color: #f39c12;
            color: white;
            padding: 2px 6px;
            border-radius: 3px;
            font-size: 10px;
            text-transform: uppercase;
            margin-left: 8px;
        }
        .news-card {
            border-radius: 6px;
            padding: 12px;
            margin: 10px 0;
            background-color: #f8f9fa;
            border-left: 4px solid #9b59b6;
        }
        .news-card.trade { border-left-color: #e74c3c; }
        .news-card.injury { border-left-color: #e67e22; }
        .news-card.playoff { border-left-color: #f39c12; }
        .news-card.signing { border-left-color: #27ae60; }
        .news-card.suspension { border-left-color: #c0392b; }
        .news-card.milestone { border-left-color: #3498db; }
        .category-badge {
            display: inline-block;
            padding: 2px 8px;
            border-radius: 3px;
            font-size: 11px;
            text-transform: uppercase;
            font-weight: bold;
            margin-bottom: 8px;
        }
        .category-badge.trade { background-color: #e74c3c; color: white; }
        .category-badge.injury { background-color: #e67e22; color: white; }
        .category-badge.playoff { background-color: #f39c12; color: white; }
        .category-badge.signing { background-color: #27ae60; color: white; }
        .category-badge.suspension { background-color: #c0392b; color: white; }
        .category-badge.milestone { background-color: #3498db; color: white; }
        .category-badge.general { background-color: #95a5a6; color: white; }
        .news-title {
            font-size: 15px;
            font-weight: bold;
            color: #2c3e50;
            margin: 0 0 8px 0;
        }
        .news-description {
            font-size: 13px;
            color: #555;
            margin: 0 0 8px 0;
        }
        .news-meta {
            font-size: 11px;
            color: #999;
        }
        .news-link {
            color: #3498db;
            text-decoration: none;
        }
        .news-link:hover {
            text-decoration: underline;
        }
        .teams-mentioned {
            font-size: 11px;
            color: #666;
            margin-top: 5px;
        }
        footer {
            text-align: center;
            color: #999;
            font-size: 12px;
            margin-top: 30px;
            padding-top: 15px;
            border-top: 1px solid #eee;
        }
        .summary-box {
            background-color: #ecf0f1;
            border-radius: 6px;
            padding: 15px;
            margin-bottom: 20px;
        }
        .summary-item {
            display: inline-block;
            margin-right: 20px;
            font-size: 14px;
        }
        .summary-number {
            font-weight: bold;
            color: #e74c3c;
        }
    </style>
</head>
<body>
    <div class="container">
        <header>
            <h1>Basketball Daily Digest</h1>
            <p class="date">{{ date }}</p>
        </header>

        <!-- Summary -->
        <div class="summary-box">
            <span class="summary-item">
                <span class="summary-number">{{ nba_games|length }}</span> NBA Games
            </span>
            <span class="summary-item">
                <span class="summary-number">{{ nbl_games|length }}</span> NBL Games
            </span>
            <span class="summary-item">
                <span class="summary-number">{{ news|length }}</span> News Stories
            </span>
        </div>

        <!-- NBA Section -->
        <section>
            <h2><span class="league-icon">🏀</span>NBA Scores</h2>
            {% if nba_games %}
                {% for game in nba_games %}
                <div class="game-card{% if game.is_playoff %} playoff{% endif %}">
                    <div class="teams">
                        <span class="team{% if game.away_score > game.home_score %} winner{% endif %}">
                            {{ game.away_team.name }}
                        </span>
                        <span class="score">{{ game.away_score }}</span>
                        <span class="at-symbol">@</span>
                        <span class="score">{{ game.home_score }}</span>
                        <span class="team{% if game.home_score > game.away_score %} winner{% endif %}">
                            {{ game.home_team.name }}
                        </span>
                    </div>
                    <div class="game-status {% if game.status == 'final' %}final{% endif %}">
                        {{ game.status }}
                        {% if game.is_playoff %}<span class="playoff-badge">Playoff</span>{% endif %}
                    </div>
                </div>
                {% endfor %}
            {% else %}
                <p class="no-games">No NBA games yesterday</p>
            {% endif %}
        </section>

        <!-- NBL Section -->
        <section>
            <h2><span class="league-icon">🇦🇺</span>NBL Scores</h2>
            {% if nbl_games %}
                {% for game in nbl_games %}
                <div class="game-card{% if game.is_playoff %} playoff{% endif %}">
                    <div class="teams">
                        <span class="team{% if game.away_score > game.home_score %} winner{% endif %}">
                            {{ game.away_team.name }}
                        </span>
                        <span class="score">{{ game.away_score }}</span>
                        <span class="at-symbol">@</span>
                        <span class="score">{{ game.home_score }}</span>
                        <span class="team{% if game.home_score > game.away_score %} winner{% endif %}">
                            {{ game.home_team.name }}
                        </span>
                    </div>
                    <div class="game-status {% if game.status == 'final' %}final{% endif %}">
                        {{ game.status }}
                    </div>
                </div>
                {% endfor %}
            {% else %}
                <p class="no-games">No NBL games yesterday</p>
            {% endif %}
        </section>

        <!-- News Section -->
        <section>
            <h2><span class="league-icon">📰</span>Major News</h2>
            {% if news %}
                {% for article in news %}
                <div class="news-card {{ article.category }}">
                    <span class="category-badge {{ article.category }}">
                        {{ article.category_emoji }} {{ article.category }}
                    </span>
                    <h3 class="news-title">{{ article.title }}</h3>
                    {% if article.description %}
                    <p class="news-description">{{ article.description[:200] }}{% if article.description|length > 200 %}...{% endif %}</p>
                    {% endif %}
                    <div class="news-meta">
                        <span>{{ article.source }}</span> |
                        <a href="{{ article.url }}" class="news-link" target="_blank">Read more</a>
                    </div>
                    {% if article.teams_mentioned %}
                    <div class="teams-mentioned">Teams: {{ article.teams_mentioned|join(', ') }}</div>
                    {% endif %}
                </div>
                {% endfor %}
            {% else %}
                <p class="no-games">No major news today</p>
            {% endif %}
        </section>

        <footer>
            <p>Generated by Basketball News Digest</p>
            <p>{{ generated_at }}</p>
        </footer>
    </div>
</body>
</html>
'''

DEFAULT_TEXT_TEMPLATE = '''
BASKETBALL DAILY DIGEST
{{ date }}
========================

{% if nba_games %}
NBA SCORES
----------
{% for game in nba_games %}
{{ game.away_team.abbreviation }} {{ game.away_score }} @ {{ game.home_team.abbreviation }} {{ game.home_score }} ({{ game.status }}){% if game.is_playoff %} [PLAYOFF]{% endif %}

{% endfor %}
{% else %}
No NBA games yesterday
{% endif %}

{% if nbl_games %}
NBL SCORES
----------
{% for game in nbl_games %}
{{ game.away_team.abbreviation }} {{ game.away_score }} @ {{ game.home_team.abbreviation }} {{ game.home_score }} ({{ game.status }})
{% endfor %}
{% else %}
No NBL games yesterday
{% endif %}

{% if news %}
MAJOR NEWS
----------
{% for article in news %}
[{{ article.category|upper }}] {{ article.title }}
{{ article.description[:150] }}{% if article.description|length > 150 %}...{% endif %}

Source: {{ article.source }}
Link: {{ article.url }}

{% endfor %}
{% else %}
No major news today
{% endif %}

---
Generated by Basketball News Digest
{{ generated_at }}
'''


class EmailFormatter:
    """Format digest content into HTML and plain text emails."""
    
    def __init__(self, template_dir: Optional[str] = None):
        """Initialize the email formatter.
        
        Args:
            template_dir: Optional directory containing custom templates
        """
        self.template_dir = template_dir
        self._setup_jinja_env()
    
    def _setup_jinja_env(self) -> None:
        """Set up Jinja2 environment for template rendering."""
        if self.template_dir and Path(self.template_dir).exists():
            self.jinja_env = Environment(
                loader=FileSystemLoader(self.template_dir),
                autoescape=select_autoescape(["html", "xml"]),
            )
        else:
            # Use string-based templates
            self.jinja_env = Environment(
                autoescape=select_autoescape(["html", "xml"]),
            )
    
    def format_html(
        self,
        nba_games: List[Game],
        nbl_games: List[Game],
        news: List[NewsArticle],
        date: Optional[str] = None,
    ) -> str:
        """Format content into HTML email.
        
        Args:
            nba_games: List of NBA games
            nbl_games: List of NBL games
            news: List of news articles
            date: Date string for the digest
        
        Returns:
            Formatted HTML string
        """
        if date is None:
            date = datetime.now().strftime("%B %d, %Y")
        
        generated_at = datetime.now().strftime("%Y-%m-%d %H:%M UTC")
        
        # Try to load template from file, fallback to embedded
        try:
            if self.template_dir:
                template = self.jinja_env.get_template("email_digest.html")
            else:
                template = self.jinja_env.from_string(DEFAULT_HTML_TEMPLATE)
        except Exception as e:
            logger.warning(f"Failed to load HTML template: {e}, using default")
            template = self.jinja_env.from_string(DEFAULT_HTML_TEMPLATE)
        
        return template.render(
            date=date,
            nba_games=nba_games,
            nbl_games=nbl_games,
            news=news,
            generated_at=generated_at,
        )
    
    def format_text(
        self,
        nba_games: List[Game],
        nbl_games: List[Game],
        news: List[NewsArticle],
        date: Optional[str] = None,
    ) -> str:
        """Format content into plain text email.
        
        Args:
            nba_games: List of NBA games
            nbl_games: List of NBL games
            news: List of news articles
            date: Date string for the digest
        
        Returns:
            Formatted plain text string
        """
        if date is None:
            date = datetime.now().strftime("%B %d, %Y")
        
        generated_at = datetime.now().strftime("%Y-%m-%d %H:%M UTC")
        
        template = self.jinja_env.from_string(DEFAULT_TEXT_TEMPLATE)
        
        return template.render(
            date=date,
            nba_games=nba_games,
            nbl_games=nbl_games,
            news=news,
            generated_at=generated_at,
        )
    
    def create_subject(
        self,
        nba_games: List[Game],
        nbl_games: List[Game],
        news: List[NewsArticle],
        date: Optional[str] = None,
    ) -> str:
        """Create email subject line.
        
        Args:
            nba_games: List of NBA games
            nbl_games: List of NBL games  
            news: List of news articles
            date: Date string
        
        Returns:
            Email subject line
        """
        if date is None:
            date = datetime.now().strftime("%b %d")
        
        parts = []
        
        if nba_games:
            parts.append(f"{len(nba_games)} NBA")
        if nbl_games:
            parts.append(f"{len(nbl_games)} NBL")
        
        games_summary = " + ".join(parts) if parts else "No games"
        
        # Check for major news
        major_categories = [a.category for a in news if a.is_major_event]
        if "trade" in major_categories:
            news_highlight = " | Trade Alert!"
        elif "injury" in major_categories:
            news_highlight = " | Injury Update"
        elif "playoff" in major_categories:
            news_highlight = " | Playoff News"
        else:
            news_highlight = ""
        
        return f"Basketball Digest {date}: {games_summary} games{news_highlight}"
