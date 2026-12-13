# Meta Social Toolkit

Automate Facebook Page & Instagram management using Meta Graph API.

## Features
- 📅 **Scheduled posting** to Facebook Page & Instagram Business Account
- 💬 **Reply to comments & DMs** (Instagram + Facebook)
- 📊 **Analytics dashboard** → exports to CSV/Google Sheets

## Setup

1. **Prerequisites**: Python 3.10+, Meta Developer App with permissions
2. **Required permissions**:
   - `pages_read_engagement`, `pages_manage_posts`, `pages_show_list`
   - `instagram_basic`, `instagram_manage_comments`, `instagram_manage_insights`
   - `business_management` (for analytics)

3. **Configure**: Copy `.env.example` → `.env` and fill in your tokens

```bash
cp .env.example .env
# Edit .env with your PAGE_ACCESS_TOKEN, IG_USER_ID, etc.
```

4. **Install**:
```bash
pip install -r requirements.txt
```

## Usage

```bash
# Post now
python -m src.cli post --text "Hello world!" --platforms facebook,instagram --image path/to/image.jpg

# Schedule a post
python -m src.cli schedule --text "Good morning!" --time "2025-01-15 09:00" --platforms instagram

# Reply to comments (last 24h)
python -m src.cli reply-comments --hours 24 --auto-reply "Thanks for your comment!"

# Fetch analytics (last 30 days) → CSV
python -m src.cli analytics --days 30 --output analytics.csv

# Run as daemon (checks schedule every minute)
python -m src.cli daemon
```

## Project Structure
```
src/
├── api/           # Graph API wrapper
├── scheduler/     # APScheduler-based job queue
├── analytics/     # Insights fetching + export
├── models/        # Pydantic models
└── cli.py         # Typer CLI entrypoint
```

## Security Notes
- Never commit `.env` — it's in `.gitignore`
- Use short-lived user tokens → exchange for long-lived page tokens
- Rotate tokens periodically
- Store production secrets in a vault (AWS Secrets Manager, etc.)