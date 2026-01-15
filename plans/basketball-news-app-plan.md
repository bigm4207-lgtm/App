# Basketball News Digest App - Technical Plan

## Overview

A Python-based application that sends daily email digests containing NBA and NBL basketball scores and major news events. The app runs locally via cron scheduler and can be extended to support LinkedIn messaging in the future.

## Requirements Summary

| Requirement | Decision |
|-------------|----------|
| Delivery Method | Email (primary), LinkedIn (future) |
| Frequency | Daily digest |
| Deployment | Local machine with cron |
| Content | All NBA/NBL scores + filtered major news |
| Language | Python (recommended) |

## System Architecture

```mermaid
flowchart TB
    subgraph Scheduler
        CRON[Cron Job]
    end

    subgraph DataCollection
        NBA_API[NBA Data API]
        NBL_API[NBL Data API]
        NEWS_API[News API]
    end

    subgraph Processing
        FETCHER[Data Fetcher]
        FILTER[News Filter]
        FORMATTER[Content Formatter]
    end

    subgraph Delivery
        EMAIL[Email Service]
        LINKEDIN[LinkedIn API - Future]
    end

    subgraph Storage
        CONFIG[Config File]
        CACHE[Local Cache]
        TEMPLATES[Email Templates]
    end

    CRON --> FETCHER
    NBA_API --> FETCHER
    NBL_API --> FETCHER
    NEWS_API --> FETCHER
    FETCHER --> FILTER
    FILTER --> FORMATTER
    FORMATTER --> EMAIL
    FORMATTER -.-> LINKEDIN
    CONFIG --> FETCHER
    CACHE --> FETCHER
    TEMPLATES --> FORMATTER
```

## Data Sources

### NBA Data

**Primary: balldontlie.io API**
- Free tier with 30 requests/minute rate limit
- Provides: games, scores, teams, players, stats
- No API key required for basic access
- Well-documented REST API

**Alternative: ESPN Hidden API**
- Unofficial endpoints that return JSON data
- Free but undocumented and may change
- Use as backup data source

### NBL Data (Australian National Basketball League)

**Primary: Web Scraping (Free)**
- Scrape official NBL website (nbl.com.au)
- Use BeautifulSoup for HTML parsing
- Target scores page and news section
- Free but requires maintenance if site structure changes

**Alternative: FlashScore/SofaScore Scraping**
- These sites aggregate NBL scores
- More structured data format
- Use as backup if official site fails

**Data Points to Scrape:**
- Game date and time
- Home and away teams
- Final scores
- Game status (scheduled/final)

### News Data

**Primary: NewsAPI.org**
- Free tier: 100 requests/day
- Search by keywords: NBA, NBL, basketball trades, injuries
- Returns headlines, descriptions, source URLs

**Alternative: RSS Feeds**
- ESPN NBA RSS: espn.com/espn/rss/nba/news
- Bleacher Report basketball feed
- Free and reliable

## Project Structure

```
basketball-news-app/
├── src/
│   ├── __init__.py
│   ├── main.py                 # Entry point
│   ├── config.py               # Configuration management
│   ├── fetchers/
│   │   ├── __init__.py
│   │   ├── base.py             # Base fetcher class
│   │   ├── nba_fetcher.py      # NBA data fetcher
│   │   ├── nbl_fetcher.py      # NBL data fetcher
│   │   └── news_fetcher.py     # News fetcher
│   ├── filters/
│   │   ├── __init__.py
│   │   └── news_filter.py      # Filter for major events
│   ├── formatters/
│   │   ├── __init__.py
│   │   └── email_formatter.py  # HTML email builder
│   ├── delivery/
│   │   ├── __init__.py
│   │   ├── email_sender.py     # SMTP email delivery
│   │   └── linkedin_sender.py  # Future LinkedIn integration
│   └── models/
│       ├── __init__.py
│       ├── game.py             # Game/score data model
│       └── news.py             # News article data model
├── templates/
│   └── email_digest.html       # Jinja2 email template
├── config/
│   └── settings.yaml           # User configuration
├── tests/
│   ├── __init__.py
│   ├── test_fetchers.py
│   ├── test_filters.py
│   └── test_formatters.py
├── requirements.txt
├── setup.py
├── README.md
└── .env.example                # Environment variables template
```

## Data Models

### Game Model

```python
from dataclasses import dataclass
from datetime import datetime
from typing import Optional

@dataclass
class Team:
    id: str
    name: str
    abbreviation: str
    logo_url: Optional[str] = None

@dataclass
class Game:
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
```

### News Model

```python
from dataclasses import dataclass
from datetime import datetime
from typing import Optional, List

@dataclass
class NewsArticle:
    id: str
    title: str
    description: str
    source: str
    url: str
    published_at: datetime
    category: str  # trade, injury, playoff, general
    relevance_score: float  # 0.0 to 1.0
    teams_mentioned: List[str]
    image_url: Optional[str] = None
```

## News Filtering Strategy

Major events are identified using keyword matching and categorization:

```python
MAJOR_EVENT_KEYWORDS = {
    'trade': ['trade', 'traded', 'trading', 'deal', 'acquisition', 'sign-and-trade'],
    'injury': ['injury', 'injured', 'out indefinitely', 'surgery', 'torn', 'sprain', 'fracture', 'concussion'],
    'playoff': ['playoff', 'playoffs', 'postseason', 'finals', 'championship', 'eliminated', 'clinch'],
    'signing': ['signs', 'signed', 'contract', 'extension', 'free agent', 'max deal'],
    'suspension': ['suspended', 'suspension', 'fined', 'ejected'],
    'milestone': ['record', 'milestone', 'historic', 'all-time', 'career-high']
}

MINIMUM_RELEVANCE_SCORE = 0.6
```

## Configuration Schema

```yaml
# config/settings.yaml
app:
  name: Basketball News Digest
  timezone: UTC
  digest_time: "08:00"  # When to send daily digest

email:
  smtp_server: smtp.gmail.com
  smtp_port: 587
  use_tls: true
  sender_email: ${EMAIL_ADDRESS}  # From .env
  recipient_email: ${RECIPIENT_EMAIL}  # From .env

apis:
  balldontlie:
    base_url: https://www.balldontlie.io/api/v1
    rate_limit: 30  # requests per minute
  
  nbl_scraper:
    base_url: https://nbl.com.au
    scores_path: /scores
    backup_url: https://www.flashscore.com/basketball/australia/nbl
  
  newsapi:
    base_url: https://newsapi.org/v2
    api_key: ${NEWSAPI_KEY}  # From .env

content:
  leagues:
    - NBA
    - NBL
  
  news_categories:
    - trade
    - injury
    - playoff
    - signing
  
  max_news_items: 10
  include_scores: true
```

## Email Template Structure

```html
<!-- templates/email_digest.html -->
<!DOCTYPE html>
<html>
<head>
    <style>
        /* Inline CSS for email compatibility */
    </style>
</head>
<body>
    <div class="container">
        <header>
            <h1>Basketball Daily Digest</h1>
            <p>{{ date }}</p>
        </header>

        <!-- NBA Section -->
        <section class="league-section">
            <h2>NBA Scores</h2>
            {% for game in nba_games %}
            <div class="game-card">
                <div class="teams">
                    <span class="team">{{ game.away_team.name }}</span>
                    <span class="score">{{ game.away_score }}</span>
                    <span class="at">@</span>
                    <span class="team">{{ game.home_team.name }}</span>
                    <span class="score">{{ game.home_score }}</span>
                </div>
                <div class="status">{{ game.status }}</div>
            </div>
            {% endfor %}
        </section>

        <!-- NBL Section -->
        <section class="league-section">
            <h2>NBL Scores</h2>
            {% for game in nbl_games %}
            <!-- Same structure as NBA -->
            {% endfor %}
        </section>

        <!-- Major News Section -->
        <section class="news-section">
            <h2>Major News</h2>
            {% for article in news %}
            <div class="news-card">
                <span class="category">{{ article.category }}</span>
                <h3>{{ article.title }}</h3>
                <p>{{ article.description }}</p>
                <a href="{{ article.url }}">Read more</a>
            </div>
            {% endfor %}
        </section>

        <footer>
            <p>Powered by Basketball News Digest App</p>
        </footer>
    </div>
</body>
</html>
```

## Implementation Steps

### Phase 1: Core Infrastructure

1. **Project Setup**
   - Initialize Python project with virtual environment
   - Create directory structure
   - Set up requirements.txt with dependencies
   - Configure .env file for secrets

2. **Configuration Module**
   - Implement YAML config loader
   - Environment variable integration
   - Validation and defaults

3. **Data Models**
   - Implement Game and Team dataclasses
   - Implement NewsArticle dataclass
   - Add serialization/deserialization methods

### Phase 2: Data Fetching

4. **Base Fetcher**
   - Create abstract base class for fetchers
   - Implement rate limiting logic
   - Add retry mechanism with exponential backoff
   - Error handling and logging

5. **NBA Fetcher**
   - Integrate balldontlie.io API
   - Fetch yesterday's game results
   - Parse and transform to Game model

6. **NBL Fetcher**
   - Implement web scraper for NBL official site
   - Use BeautifulSoup for HTML parsing
   - Add fallback to FlashScore if primary fails
   - Parse and transform to Game model

7. **News Fetcher**
   - Integrate NewsAPI
   - Search for NBA and NBL news
   - Parse articles to NewsArticle model

### Phase 3: Processing

8. **News Filter**
   - Implement keyword-based categorization
   - Calculate relevance scores
   - Filter to major events only
   - Sort by relevance and recency

9. **Content Aggregator**
   - Combine all data sources
   - Deduplicate news articles
   - Sort games by league and time

### Phase 4: Delivery

10. **Email Formatter**
    - Create Jinja2 template loader
    - Build HTML email content
    - Add plain text fallback

11. **Email Sender**
    - Implement SMTP connection
    - Handle TLS/SSL
    - Send multipart emails
    - Error handling for delivery failures

### Phase 5: Orchestration

12. **Main Entry Point**
    - Wire all components together
    - Add CLI argument parsing
    - Implement dry-run mode for testing

13. **Cron Setup**
    - Create shell script wrapper
    - Document crontab configuration
    - Add logging to file

### Phase 6: Testing and Polish

14. **Unit Tests**
    - Test fetchers with mocked responses
    - Test filter logic
    - Test formatter output

15. **Integration Testing**
    - End-to-end test with real APIs
    - Verify email delivery

16. **Documentation**
    - README with setup instructions
    - Configuration guide
    - Troubleshooting section

## Dependencies

```
# requirements.txt
requests>=2.31.0          # HTTP client
pyyaml>=6.0               # Config file parsing
python-dotenv>=1.0.0      # Environment variables
jinja2>=3.1.0             # Email templating
beautifulsoup4>=4.12.0    # Web scraping fallback
schedule>=1.2.0           # Alternative to cron
pytest>=7.4.0             # Testing
pytest-mock>=3.12.0       # Mocking for tests
responses>=0.24.0         # Mock HTTP responses
```

## Cron Configuration

```bash
# Edit crontab: crontab -e

# Run daily at 8:00 AM local time
0 8 * * * /path/to/venv/bin/python /path/to/basketball-news-app/src/main.py >> /path/to/logs/digest.log 2>&1

# Alternative: Run at multiple times for different time zones
0 8 * * * /path/to/run_digest.sh  # Morning digest
0 20 * * * /path/to/run_digest.sh --evening  # Evening recap (optional)
```

## Future LinkedIn Integration

### Challenges
- LinkedIn API requires OAuth 2.0 authentication
- Messaging API requires partner-level access
- Rate limits are strict

### Potential Approaches
1. **LinkedIn Marketing API** - For company pages only, not personal messaging
2. **Browser Automation** - Use Selenium/Playwright to send messages (against ToS)
3. **Third-party Services** - Phantombuster, Dux-Soup (paid, compliance concerns)

### Recommended Approach
When ready to add LinkedIn:
1. Apply for LinkedIn Marketing Developer Program
2. Use LinkedIn's Share API to post to your feed instead of direct messages
3. Alternatively, use LinkedIn's email integration if available

### Architecture for LinkedIn

```python
# src/delivery/linkedin_sender.py
from abc import ABC, abstractmethod

class DeliveryChannel(ABC):
    @abstractmethod
    def send(self, content: DigestContent) -> bool:
        pass

class EmailDelivery(DeliveryChannel):
    def send(self, content: DigestContent) -> bool:
        # Existing email logic
        pass

class LinkedInDelivery(DeliveryChannel):
    def send(self, content: DigestContent) -> bool:
        # LinkedIn posting logic
        pass

# Usage in main.py
channels = [EmailDelivery(), LinkedInDelivery()]
for channel in channels:
    channel.send(digest)
```

## Error Handling Strategy

```python
class FetchError(Exception):
    """Raised when data fetching fails"""
    pass

class DeliveryError(Exception):
    """Raised when email/message delivery fails"""
    pass

# Retry decorator for API calls
def retry_with_backoff(max_retries=3, base_delay=1):
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            for attempt in range(max_retries):
                try:
                    return func(*args, **kwargs)
                except RequestException as e:
                    if attempt == max_retries - 1:
                        raise FetchError(f"Failed after {max_retries} attempts: {e}")
                    delay = base_delay * (2 ** attempt)
                    time.sleep(delay)
        return wrapper
    return decorator
```

## Logging Configuration

```python
# src/config.py
import logging

def setup_logging():
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler('logs/app.log'),
            logging.StreamHandler()
        ]
    )
```

## Environment Variables

```bash
# .env.example
# Email Configuration
EMAIL_ADDRESS=your-email@gmail.com
EMAIL_PASSWORD=your-app-specific-password
RECIPIENT_EMAIL=recipient@example.com

# API Keys
NEWSAPI_KEY=your-newsapi-key

# Optional: LinkedIn (future)
LINKEDIN_CLIENT_ID=
LINKEDIN_CLIENT_SECRET=
LINKEDIN_ACCESS_TOKEN=
```

## Risks and Mitigations

| Risk | Impact | Mitigation |
|------|--------|------------|
| API rate limits exceeded | Data fetching fails | Implement caching, respect rate limits |
| NBL website structure changes | Scraper breaks | Monitor for errors, maintain fallback scrapers |
| Email marked as spam | User misses digest | Use authenticated SMTP, proper headers |
| API key expiration | Service disruption | Monitor and alert on failures |
| News API quota exhausted | No news in digest | Cache news, use RSS as fallback |

## Success Criteria

1. Daily email arrives reliably at configured time
2. All NBA games from previous day are included with accurate scores
3. All NBL games from previous day are included with accurate scores
4. Major news is filtered and categorized correctly
5. Email renders properly in major email clients
6. System recovers gracefully from temporary API failures
7. Logs provide useful debugging information

## Maintenance Considerations

- Monitor API provider status pages for outages
- Regularly update API keys before expiration
- Review news filtering keywords periodically
- Check email deliverability monthly
- Update dependencies for security patches

## Cost Analysis

| Component | Cost | Notes |
|-----------|------|-------|
| balldontlie.io | Free | 30 req/min limit |
| NBL Web Scraping | Free | Requires maintenance if site changes |
| NewsAPI | Free | 100 req/day limit |
| SMTP (Gmail) | Free | Using personal account |
| Server | Free | Local machine |
| **Total** | **$0** | All free tier services |

## Next Steps

1. Set up Python project structure
2. Implement configuration module
3. Build NBA fetcher first (free API)
4. Add email delivery
5. Test end-to-end with NBA data
6. Add NBL fetcher
7. Implement news fetching and filtering
8. Polish email template
9. Set up cron job
10. Document and deploy
