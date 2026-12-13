#!/usr/bin/env python3
"""
Complete Setup for App 2406630480151845 in D:\Claude\facebook\Creazy India
This creates a FULL independent project structure for the second app.
"""
import os
import json
import shutil
import requests
from pathlib import Path
from dotenv import load_dotenv

# Source project (to copy structure from)
SOURCE_DIR = Path(r"D:\Claude\facebook\meta-social-toolkit")

# Target project for App 2406630480151845
TARGET_DIR = Path(r"D:\Claude\facebook\Creazy India")

# App 2406630480151845 credentials
APP_ID = "2406630480151845"
BUSINESS_ID = "346498401134015"

# These need to be provided
APP_SECRET = os.getenv('NEW_APP_SECRET', '')  # Get from app settings
USER_TOKEN = os.getenv('NEW_USER_TOKEN_APP2', '')  # Get from Graph Explorer for THIS app

print("=" * 70)
print("COMPLETE PROJECT SETUP FOR APP 2406630480151845")
print("=" * 70)
print(f"Target: {TARGET_DIR}")
print(f"App ID: {APP_ID}")
print(f"Business ID: {BUSINESS_ID}")
print()

if not APP_SECRET:
    print("❌ MISSING: App Secret")
    print("   Get from: https://developers.facebook.com/apps/2406630480151845/settings/basic/")
    print("   Set: $env:NEW_APP_SECRET='your_app_secret'")
    exit(1)

if not USER_TOKEN:
    print("❌ MISSING: User Access Token for App 2406630480151845")
    print("   Get from: https://developers.facebook.com/tools/explorer/")
    print("   - SELECT APP: 2406630480151845")
    print("   - Permissions: pages_show_list, pages_read_engagement, pages_manage_posts,")
    print("     pages_manage_metadata, instagram_basic, instagram_content_publish,")
    print("     instagram_manage_comments, instagram_manage_insights,")
    print("     instagram_manage_messages, business_management")
    print("   Set: $env:NEW_USER_TOKEN_APP2='your_token'")
    exit(1)

print(f"✅ App Secret: {APP_SECRET[:10]}...")
print(f"✅ User Token: {USER_TOKEN[:30]}...")
print()

# ============================================================
# STEP 1: Copy entire project structure
# ============================================================
print("STEP 1: Copying project structure...")
print("-" * 50)

# Files/folders to copy (exclude data, __pycache__, .git, venv)
exclude_dirs = {'data', '__pycache__', '.git', 'venv', 'env', '.venv', 'pages', 'scratch'}
exclude_files = {'.env', 'review_state.json', 'scheduled_jobs.json'}

for item in SOURCE_DIR.rglob('*'):
    if item.is_file():
        # Check if in excluded directory
        rel = item.relative_to(SOURCE_DIR)
        if any(part in exclude_dirs for part in rel.parts):
            continue
        if item.name in exclude_files:
            continue
        
        target_file = TARGET_DIR / rel
        target_file.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(item, target_file)
        print(f"  Copied: {rel}")

# Create data directories
(TARGET_DIR / 'data').mkdir(exist_ok=True)
(TARGET_DIR / 'data' / 'thumbnails').mkdir(exist_ok=True)
(TARGET_DIR / 'pages').mkdir(exist_ok=True)

print()

# ============================================================
# STEP 2: Debug token and fetch pages
# ============================================================
print("STEP 2: Validating token and fetching pages...")
print("-" * 50)

app_access_token = f"{APP_ID}|{APP_SECRET}"
url = 'https://graph.facebook.com/v19.0/debug_token'
params = {'input_token': USER_TOKEN, 'access_token': app_access_token}
r = requests.get(url, params=params)
debug = r.json()

token_data = debug.get('data', {})
is_valid = token_data.get('is_valid', False)
token_app_id = token_data.get('app_id')
token_user_id = token_data.get('user_id')

print(f"  Token valid: {is_valid}")
print(f"  Token app_id: {token_app_id} (expected: {APP_ID})")
print(f"  Token user_id: {token_user_id}")

if not is_valid or str(token_app_id) != APP_ID:
    print("❌ Token invalid or for wrong app!")
    if token_data.get('error'):
        print(f"  Error: {token_data['error']}")
    exit(1)

print("✅ Token validated!")
print()

# Fetch pages
url = 'https://graph.facebook.com/v19.0/me/accounts'
params = {
    'access_token': USER_TOKEN,
    'fields': 'name,id,category,access_token,instagram_business_account{username,id,name}'
}
r = requests.get(url, params=params)

if r.status_code != 200:
    print(f"❌ Error fetching pages: {r.json()}")
    exit(1)

data = r.json()
pages = data.get('data', [])

print(f"✅ Found {len(pages)} page(s) for this app:")
print()

# ============================================================
# STEP 3: Create page folders and .env files
# ============================================================
print("STEP 3: Creating page configurations...")
print("-" * 50)

pages_dir = TARGET_DIR / 'pages'

for page in pages:
    page_name = page['name'].replace(' ', '_').replace('/', '_')
    page_id = page['id']
    page_token = page.get('access_token', '')
    ig_account = page.get('instagram_business_account')
    
    # Create page folder
    folder_name = f"{page_name}_{page_id}"
    page_folder = pages_dir / folder_name
    page_folder.mkdir(exist_ok=True)
    (page_folder / 'data').mkdir(exist_ok=True)
    (page_folder / 'data' / 'thumbnails').mkdir(exist_ok=True)
    
    # Create .env for this page
    env_content = f"""# Page: {page['name']} ({page_id})
# App: {APP_ID}
# Business: {BUSINESS_ID}
# Generated automatically

PAGE_ACCESS_TOKEN={page_token}
PAGE_ID={page_id}
PAGE_NAME={page['name']}
PAGE_CATEGORY={page.get('category', '')}
META_APP_ID={APP_ID}
META_APP_SECRET={APP_SECRET}
USER_ACCESS_TOKEN={USER_TOKEN}
"""
    
    if ig_account:
        env_content += f"""IG_USER_ID={ig_account['id']}
IG_USERNAME={ig_account.get('username', '')}
IG_NAME={ig_account.get('name', '')}
"""
    
    env_content += f"""
TIMEZONE=Asia/Kolkata
"""
    
    env_path = page_folder / '.env'
    env_path.write_text(env_content)
    
    # Create config.json
    config = {
        "page_id": page_id,
        "page_name": page['name'],
        "page_category": page.get('category', ''),
        "page_access_token": page_token,
        "ig_user_id": ig_account['id'] if ig_account else None,
        "ig_username": ig_account.get('username', '') if ig_account else None,
        "ig_name": ig_account.get('name', '') if ig_account else None,
        "app_id": APP_ID,
        "business_id": BUSINESS_ID,
        "folder": str(page_folder)
    }
    
    config_path = page_folder / 'config.json'
    config_path.write_text(json.dumps(config, indent=2))
    
    print(f"📁 Created: {folder_name}")
    print(f"   Page: {page['name']} ({page_id})")
    print(f"   Category: {page.get('category', 'N/A')}")
    if ig_account:
        print(f"   Instagram: @{ig_account.get('username', 'N/A')} ({ig_account['id']})")
    print()

# ============================================================
# STEP 4: Create main .env (first page as default)
# ============================================================
print("STEP 4: Creating main .env (first page as default)...")
print("-" * 50)

if pages:
    first_page = pages[0]
    first_page_name = first_page['name'].replace(' ', '_').replace('/', '_')
    first_page_id = first_page['id']
    first_page_token = first_page.get('access_token', '')
    ig_account = first_page.get('instagram_business_account')
    
    main_env = f"""# Meta Graph API Configuration - App 2406630480151845
# Default page: {first_page['name']} ({first_page_id})
# Generated automatically

# Long-lived Page Access Token (for Facebook Page)
PAGE_ACCESS_TOKEN={first_page_token}

# Facebook Page ID (numeric)
PAGE_ID={first_page_id}

# Instagram Business Account ID (numeric)
"""
    if ig_account:
        main_env += f"IG_USER_ID={ig_account['id']}\n"
    else:
        main_env += "# IG_USER_ID= (no Instagram account connected)\n"
    
    main_env += f"""
# App Credentials (for token refresh)
META_APP_ID={APP_ID}
META_APP_SECRET={APP_SECRET}

# Long-lived User Access Token (for token refresh automation)
USER_ACCESS_TOKEN={USER_TOKEN}

# Google Sheets (optional - for analytics export)
# GOOGLE_SERVICE_ACCOUNT_JSON=path/to/service-account.json
# GOOGLE_SHEET_ID=your_google_sheet_id

# Scheduler timezone
TIMEZONE=Asia/Kolkata
"""
    
    (TARGET_DIR / '.env').write_text(main_env)
    print(f"✅ Created main .env with default page: {first_page['name']}")

# ============================================================
# STEP 5: Create switch_page.py for this project
# ============================================================
print("STEP 5: Creating switch_page.py for this project...")
print("-" * 50)

switch_script = f'''#!/usr/bin/env python3
"""
Page Switcher for App 2406630480151845 (Creazy India)
"""
import os
import sys
import shutil
import json
from pathlib import Path

BASE_DIR = Path(r"{TARGET_DIR}")
PAGES_DIR = BASE_DIR / "pages"

def list_pages():
    if not PAGES_DIR.exists():
        print("No pages directory found.")
        return []
    
    pages = []
    for item in PAGES_DIR.iterdir():
        if item.is_dir():
            config_file = item / "config.json"
            env_file = item / ".env"
            if config_file.exists():
                with open(config_file) as f:
                    config = json.load(f)
                pages.append({{
                    "folder": item.name,
                    "name": config.get("page_name", "Unknown"),
                    "id": config.get("page_id", "Unknown"),
                    "category": config.get("page_category", "N/A"),
                    "ig_username": config.get("ig_username", "N/A"),
                    "has_env": env_file.exists()
                }})
    return pages

def switch_page(page_folder_name):
    page_dir = PAGES_DIR / page_folder_name
    if not page_dir.exists():
        print(f"Page folder not found: {{page_folder_name}}")
        return False
    
    env_file = page_dir / ".env"
    if not env_file.exists():
        print(f"No .env found in {{page_folder_name}}")
        return False
    
    root_env = BASE_DIR / ".env"
    shutil.copy2(env_file, root_env)
    print(f"✅ Switched to page: {{page_folder_name}}")
    print(f"   Copied {{env_file}} -> {{root_env}}")
    return True

def show_current():
    root_env = BASE_DIR / ".env"
    if not root_env.exists():
        print("No root .env found")
        return
    
    from dotenv import load_dotenv
    load_dotenv(root_env)
    
    page_name = os.getenv('PAGE_NAME', 'Unknown')
    page_id = os.getenv('PAGE_ID', 'Unknown')
    ig_user = os.getenv('IG_USERNAME', 'N/A')
    
    print(f"Current page: {{page_name}} ({{page_id}})")
    print(f"Instagram: @{{ig_user}}")

def main():
    if len(sys.argv) < 2:
        print("Page Switcher - App 2406630480151845")
        print("=" * 40)
        print()
        print("Usage:")
        print("  python switch_page.py list          - List all pages")
        print("  python switch_page.py current       - Show current page")
        print("  python switch_page.py <folder_name> - Switch to page")
        print()
        
        pages = list_pages()
        if pages:
            print("Available pages:")
            for p in pages:
                status = "✅" if p['has_env'] else "❌"
                print(f"  {{status}} {{p['folder']}}")
                print(f"      {{p['name']}} ({{p['id']}})")
                print(f"      Category: {{p['category']}} | IG: @{{p['ig_username']}}")
        return
    
    cmd = sys.argv[1]
    
    if cmd == "list":
        pages = list_pages()
        if not pages:
            print("No pages found.")
        else:
            print("Available pages:")
            for p in pages:
                status = "✅" if p['has_env'] else "❌"
                print(f"  {{status}} {{p['folder']}}")
                print(f"      {{p['name']}} ({{p['id']}})")
                print(f"      Category: {{p['category']}} | IG: @{{p['ig_username']}}")
    
    elif cmd == "current":
        show_current()
    
    else:
        switch_page(cmd)

if __name__ == "__main__":
    main()
'''

(TARGET_DIR / 'switch_page.py').write_text(switch_script)
print("✅ Created switch_page.py")

# ============================================================
# STEP 6: Create page_manager.py for this project
# ============================================================
print("STEP 6: Creating page_manager.py for this project...")
print("-" * 50)

# Copy and adapt the page_manager
src_pm = SOURCE_DIR / 'src' / 'utils' / 'page_manager.py'
if src_pm.exists():
    content = src_pm.read_text()
    # Update BASE_DIR
    content = content.replace(
        'BASE_DIR = Path(__file__).parent.parent.parent',
        f'BASE_DIR = Path(r"{TARGET_DIR}")'
    )
    content = content.replace(
        'PAGES_DIR = BASE_DIR / "pages"',
        f'PAGES_DIR = BASE_DIR / "pages"'
    )
    (TARGET_DIR / 'src' / 'utils' / 'page_manager.py').write_text(content)
    print("✅ Created src/utils/page_manager.py")

# ============================================================
# STEP 7: Create requirements.txt
# ============================================================
print("STEP 7: Copying requirements.txt...")
print("-" * 50)
shutil.copy2(SOURCE_DIR / 'requirements.txt', TARGET_DIR / 'requirements.txt')
print("✅ Copied requirements.txt")

# ============================================================
# DONE
# ============================================================
print()
print("=" * 70)
print("✅ COMPLETE SETUP DONE!")
print("=" * 70)
print()
print(f"Project created at: {TARGET_DIR}")
print()
print("Structure:")
print(f"  {TARGET_DIR}/")
print(f"  ├── .env                    # Main config (first page)")
print(f"  ├── requirements.txt")
print(f"  ├── switch_page.py          # Page switcher")
print(f"  ├── src/")
print(f"  │   └── utils/")
print(f"  │       └── page_manager.py")
print(f"  ├── pages/")
for page in pages:
    page_name = page['name'].replace(' ', '_').replace('/', '_')
    page_id = page['id']
    print(f"  │   └── {page_name}_{page_id}/")
    print(f"  │       ├── .env")
    print(f"  │       ├── config.json")
    print(f"  │       └── data/")
print(f"  └── data/")
print(f"      └── thumbnails/")
print()
print("Next steps:")
print(f"  cd {TARGET_DIR}")
print(f"  pip install -r requirements.txt")
print(f"  python switch_page.py list")
print(f"  python switch_page.py <folder_name>  # Switch default page")