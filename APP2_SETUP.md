# Setup for Second Meta App (2406630480151845)

## App Details
- **App ID**: 2406630480151845
- **Business ID**: 346498401134015
- **Dashboard**: https://developers.facebook.com/apps/2406630480151845/dashboard/?business_id=346498401134015

## Required Credentials

### 1. App Secret
Get from: https://developers.facebook.com/apps/2406630480151845/settings/basic/

Set it:
```powershell
$env:NEW_APP_SECRET='your_app_secret_here'
```

### 2. User Access Token (for this specific app)
Go to: https://developers.facebook.com/tools/explorer/

- Select App: **The app with ID 2406630480151845** (NOT the Business app)
- Generate User Token with permissions:
  - `pages_show_list`
  - `pages_read_engagement`
  - `pages_manage_posts`
  - `pages_manage_metadata`
  - `instagram_basic`
  - `instagram_content_publish`
  - `instagram_manage_comments`
  - `instagram_manage_insights`
  - `instagram_manage_messages`
  - `business_management`

Set it:
```powershell
$env:NEW_USER_TOKEN_APP2='your_user_token_for_app_2406630480151845'
```

## Run Setup

```powershell
python setup_app2_pages.py
```

This will:
1. Discover all pages owned by this app
2. Create folder structure in `pages/` (same as the first app)
3. Generate `.env` and `config.json` for each page
4. Each page gets isolated `data/` folder

## Result Structure

```
D:\Claude\facebook\meta-social-toolkit\pages\
├── Page1_From_App1_123456789/      # From first app (1467073195618517)
│   ├── .env
│   ├── config.json
│   └── data/
├── Page2_From_App1_987654321/
│   ├── .env
│   ├── config.json
│   └── data/
├── Page1_From_App2_111222333/      # From second app (2406630480151845)
│   ├── .env
│   ├── config.json
│   └── data/
└── Page2_From_App2_444555666/
    ├── .env
    ├── config.json
    └── data/
```

## Switch Between Pages

```powershell
# List all pages (from both apps)
python switch_page.py list

# Switch to a specific page
python switch_page.py Page1_From_App2_111222333
```

## In Scripts

```python
from src.utils.page_manager import load_config

# Load any page by folder name
config = load_config(page_folder="Page1_From_App2_111222333")

# Or by page name (fuzzy match)
config = load_config(page_name="My Page Name")

# Or by page ID
config = load_config(page_id="111222333")
```