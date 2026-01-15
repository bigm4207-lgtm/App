# Basketball News Digest

A Python application that sends daily email digests containing NBA and NBL (Australian National Basketball League) scores and major basketball news.

## Features

- **NBA Scores**: Fetches all NBA game results from the previous day via balldontlie.io API
- **NBL Scores**: Scrapes NBL game results from the official website
- **Major News**: Aggregates and filters basketball news for major events (trades, injuries, playoffs, signings)
- **Email Digest**: Sends beautifully formatted HTML emails with plain text fallback
- **Cron Ready**: Designed to run as a scheduled task on your local machine

## Quick Start

### 1. Clone and Setup

```bash
# Navigate to the app directory
cd basketball-news-app

# Create virtual environment
python3 -m venv venv

# Activate virtual environment
# On Linux/Mac:
source venv/bin/activate
# On Windows:
# venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

### 2. Configure Environment

```bash
# Copy example environment file
cp .env.example .env

# Edit .env with your settings
nano .env  # or use your preferred editor
```

**Required environment variables:**

```bash
# Your Gmail address (or other SMTP provider)
EMAIL_ADDRESS=your-email@gmail.com

# For Gmail: Use an App Password (not your regular password)
# Generate at: https://myaccount.google.com/apppasswords
EMAIL_PASSWORD=your-app-specific-password

# Where to send the digest
RECIPIENT_EMAIL=recipient@example.com

# Optional: NewsAPI key for more news sources
# Get free key at: https://newsapi.org/register
NEWSAPI_KEY=your-newsapi-key
```

### 3. Test the Setup

```bash
# Test dry run (prints to console, no email sent)
python -m src.main --dry-run

# Test email connection
python -m src.main --test-connection

# Send a test email
python -m src.main --test-email
```

### 4. Run the Digest

```bash
# Run and send email
python -m src.main

# Run for a specific date
python -m src.main --date 2024-01-15

# Enable verbose logging
python -m src.main --verbose
```

## Gmail Setup (Recommended)

For Gmail, you need to use an **App Password** instead of your regular password:

1. Go to [Google Account Security](https://myaccount.google.com/security)
2. Enable 2-Step Verification if not already enabled
3. Go to [App Passwords](https://myaccount.google.com/apppasswords)
4. Select "Mail" and "Other (Custom name)"
5. Enter "Basketball Digest" and click "Generate"
6. Copy the 16-character password to your `.env` file

## Scheduling with Cron

### Linux/Mac

Set up a daily cron job to run at 8:00 AM:

```bash
# Edit crontab
crontab -e

# Add this line (adjust paths as needed):
0 8 * * * cd /path/to/basketball-news-app && /path/to/basketball-news-app/venv/bin/python -m src.main >> /path/to/logs/digest.log 2>&1
```

**Example with absolute paths:**

```bash
0 8 * * * cd /home/user/basketball-news-app && /home/user/basketball-news-app/venv/bin/python -m src.main >> /home/user/basketball-news-app/logs/digest.log 2>&1
```

### Using a Shell Script

Create a wrapper script for easier management:

```bash
#!/bin/bash
# File: run_digest.sh

cd /path/to/basketball-news-app
source venv/bin/activate
python -m src.main "$@"
```

Make it executable:

```bash
chmod +x run_digest.sh
```

Then in crontab:

```bash
0 8 * * * /path/to/basketball-news-app/run_digest.sh >> /path/to/logs/digest.log 2>&1
```

### Windows Task Scheduler

1. Open Task Scheduler
2. Create Basic Task
3. Set trigger to "Daily" at your preferred time
4. Action: Start a Program
   - Program: `C:\path\to\basketball-news-app\venv\Scripts\python.exe`
   - Arguments: `-m src.main`
   - Start in: `C:\path\to\basketball-news-app`

## Configuration

Edit `config/settings.yaml` to customize:

```yaml
app:
  name: Basketball News Digest
  timezone: UTC
  digest_time: "08:00"

content:
  leagues:
    - NBA
    - NBL
  max_news_items: 10
  days_lookback: 1

news_filter:
  minimum_relevance_score: 0.4
```

## Command Line Options

```
usage: python -m src.main [-h] [--date DATE] [--dry-run] [--test-email]
                          [--test-connection] [--log-file LOG_FILE] [--verbose]

Basketball News Digest - Daily NBA/NBL scores and news

optional arguments:
  -h, --help           show this help message and exit
  --date DATE          Date to fetch scores for (YYYY-MM-DD format)
  --dry-run            Print digest to console instead of sending email
  --test-email         Send a test email to verify configuration
  --test-connection    Test SMTP connection without sending email
  --log-file LOG_FILE  Path to log file
  --verbose, -v        Enable verbose (debug) logging
```

## Project Structure

```
basketball-news-app/
├── src/
│   ├── __init__.py
│   ├── main.py                 # Entry point
│   ├── config.py               # Configuration management
│   ├── fetchers/
│   │   ├── base.py             # Base fetcher with retry logic
│   │   ├── nba_fetcher.py      # NBA API integration
│   │   ├── nbl_fetcher.py      # NBL web scraper
│   │   └── news_fetcher.py     # News aggregation
│   ├── filters/
│   │   └── news_filter.py      # Major event filtering
│   ├── delivery/
│   │   ├── email_formatter.py  # HTML/text email templates
│   │   └── email_sender.py     # SMTP email delivery
│   └── models/
│       ├── game.py             # Game data model
│       └── news.py             # News article model
├── config/
│   └── settings.yaml           # Application configuration
├── requirements.txt
├── .env.example
└── README.md
```

## Data Sources

| Source | Type | Cost | Notes |
|--------|------|------|-------|
| balldontlie.io | API | Free | NBA scores, 30 req/min |
| nbl.com.au | Scraping | Free | NBL scores |
| NewsAPI | API | Free tier | 100 req/day, optional |
| ESPN RSS | Feed | Free | News backup |

## Troubleshooting

### Email not sending

1. Check your `.env` file has correct credentials
2. For Gmail, ensure you're using an App Password
3. Run `python -m src.main --test-connection` to verify SMTP

### No NBA games showing

- The API returns games for the specified date
- Games are typically available after they complete
- Check if the NBA is in off-season

### NBL scraper not working

- Website structure may have changed
- The app will continue without NBL data
- Check logs for specific errors

### News not appearing

- NewsAPI has a 100 request/day limit on free tier
- RSS feeds are used as fallback
- Check your NEWSAPI_KEY in `.env`

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Submit a pull request

## License

MIT License - feel free to use and modify as needed.

## Acknowledgments

- [balldontlie.io](https://www.balldontlie.io/) for NBA data
- [NewsAPI](https://newsapi.org/) for news aggregation
- [NBL](https://nbl.com.au/) for Australian basketball data
