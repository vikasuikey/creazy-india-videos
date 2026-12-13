# Multi-Page Account Structure

This project now supports **multiple Facebook Pages and Instagram accounts** with isolated folder structures.

## Folder Structure

```
meta-social-toolkit/
├── .env                          # Main config (legacy, single page)
├── pages/                        # NEW: Multi-page structure
│   ├── Page_Name_123456789/      # Each page gets its own folder
│   │   ├── .env                  # Page-specific tokens
│   │   ├── config.json           # Page metadata
│   │   ├── data/
│   │   │   ├── scheduled_jobs.json
│   │   │   ├── review_state.json
│   │   │   └── thumbnails/
│   │
│   ├── Another_Page_987654321/
│   │   ├── .env
│   │   ├── config.json
│   │   ├── data/
│   │   │   ├── scheduled_jobs.json
│   │   │   ├── review_state.json
│   │   │   └── thumbnails/
│   │
│   └── ...
```

## Setup Instructions

### 1. Get a Valid User Access Token

Go to: https://developers.facebook.com/tools/explorer/

- Select App: **Business** (1467073195618517)
- Generate **User Token** with these permissions:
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

### 2. Run the Setup Script

```powershell
# Option A: Set token as environment variable
$env:NEW_USER_TOKEN='your_long_lived_user_token_here'
python setup_multi_page.py

# Option B: Edit setup_multi_page.py and add token directly
# user_token = 'your_token_here'
```

### 3. What Gets Created

For each page you manage, the script creates:
- **`pages/Page_Name_PageID/.env`** - Contains `PAGE_ACCESS_TOKEN`, `PAGE_ID`, `IG_USER_ID`, etc.
- **`pages/Page_Name_PageID/config.json`** - Page metadata (name, category, IG account info)
- **`pages/Page_Name_PageID/data/`** - Isolated data storage for that page

### 4. Using a Specific Page

**Option A: Copy page .env to root (for existing scripts)**
```powershell
copy pages\Page_Name_123456789\.env .env
```

**Option B: Modify scripts to accept page folder**
```python
# In your script:
import os
from dotenv import load_dotenv

page_folder = r"D:\Claude\facebook\meta-social-toolkit\pages\Page_Name_123456789"
load_dotenv(os.path.join(page_folder, ".env"))

page_token = os.getenv('PAGE_ACCESS_TOKEN')
page_id = os.getenv('PAGE_ID')
ig_user_id = os.getenv('IG_USER_ID')
```

**Option C: Use the config.json directly**
```python
import json
with open(r"pages\Page_Name_123456789\config.json") as f:
    config = json.load(f)

page_token = config['page_access_token']
page_id = config['page_id']
ig_user_id = config['ig_user_id']
```

## Current Status

- ✅ Folder structure script created: `setup_multi_page.py`
- ❌ Tokens expired - need re-authentication
- 📁 Legacy data in root `data/` folder (single page)

Once you have valid tokens, run the setup script to discover all your pages and create the isolated folder structure for each.