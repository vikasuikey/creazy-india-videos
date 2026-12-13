#!/usr/bin/env python3
"""
Setup script for the SECOND Meta App (2406630480151845)
Business ID: 346498401134015
"""
import os
import json
import requests
from pathlib import Path
from dotenv import load_dotenv

# Load existing config for reference
load_dotenv(r'D:\Claude\facebook\meta-social-toolkit\.env')

# NEW App credentials (from the URL you provided)
NEW_APP_ID = "2406630480151845"
NEW_BUSINESS_ID = "346498401134015"

# You'll need to provide the app secret for this app
# Get it from: https://developers.facebook.com/apps/2406630480151845/settings/basic/
NEW_APP_SECRET = os.getenv('NEW_APP_SECRET', '')  # Set this in env or edit here

print("=" * 70)
print("SETUP FOR SECOND META APP")
print("=" * 70)
print(f"App ID: {NEW_APP_ID}")
print(f"Business ID: {NEW_BUSINESS_ID}")
print()

if not NEW_APP_SECRET:
    print("⚠️  MISSING: App Secret for app 2406630480151845")
    print("   Get it from: https://developers.facebook.com/apps/2406630480151845/settings/basic/")
    print("   Set it with: $env:NEW_APP_SECRET='your_app_secret'")
    print()
    print("   Or edit this script and add it directly.")
    exit(1)

# Step 1: Get a valid USER access token for this app
# Go to: https://developers.facebook.com/tools/explorer/
# Select App: [the app with ID 2406630480151845]
# Get User Token with permissions
print("STEP 1: Get a valid User Access Token for App 2406630480151845")
print("  https://developers.facebook.com/tools/explorer/")
print("  - Select App: (the one with ID 2406630480151845)")
print("  - Permissions needed:")
print("    pages_show_list, pages_read_engagement, pages_manage_posts,")
print("    pages_manage_metadata, instagram_basic, instagram_content_publish,")
print("    instagram_manage_comments, instagram_manage_insights,")
print("    instagram_manage_messages, business_management")
print()

# Check if user provided a token
user_token = os.getenv('NEW_USER_TOKEN_APP2', '')
if not user_token:
    print("No NEW_USER_TOKEN_APP2 found.")
    print("Set it with: $env:NEW_USER_TOKEN_APP2='your_user_token_for_app_2406630480151845'")
    exit(0)

print(f"Using user token: {user_token[:30]}...")

# Step 2: Debug the token
app_access_token = f"{NEW_APP_ID}|{NEW_APP_SECRET}"
url = 'https://graph.facebook.com/v19.0/debug_token'
params = {'input_token': user_token, 'access_token': app_access_token}
r = requests.get(url, params=params)
debug = r.json()
print("\n=== TOKEN DEBUG ===")
print(f"Valid: {debug.get('data', {}).get('is_valid')}")
print(f"App ID: {debug.get('data', {}).get('app_id')}")
print(f"User ID: {debug.get('data', {}).get('user_id')}")
if debug.get('data', {}).get('error'):
    print(f"Error: {debug['data']['error']}")

if not debug.get('data', {}).get('is_valid'):
    print("❌ Token is invalid. Get a fresh token.")
    exit(1)

# Step 3: Get all pages for this app
url = 'https://graph.facebook.com/v19.0/me/accounts'
params = {
    'access_token': user_token, 
    'fields': 'name,id,category,access_token,instagram_business_account{username,id,name}'
}
r = requests.get(url, params=params)

if r.status_code != 200:
    print(f"\n❌ Error fetching pages: {r.json()}")
    exit(1)

data = r.json()
pages = data.get('data', [])

print(f"\n✅ Found {len(pages)} page(s) for App {NEW_APP_ID}:\n")

# Create folder structure in the same meta-social-toolkit project
base_dir = Path(r'D:\Claude\facebook\meta-social-toolkit')
pages_dir = base_dir / 'pages'
pages_dir.mkdir(exist_ok=True)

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
# App: {NEW_APP_ID}
# Business: {NEW_BUSINESS_ID}
# Generated automatically

PAGE_ACCESS_TOKEN={page_token}
PAGE_ID={page_id}
PAGE_NAME={page['name']}
PAGE_CATEGORY={page.get('category', '')}
META_APP_ID={NEW_APP_ID}
META_APP_SECRET={NEW_APP_SECRET}
USER_ACCESS_TOKEN={user_token}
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
        "app_id": NEW_APP_ID,
        "business_id": NEW_BUSINESS_ID,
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

print("=" * 70)
print("DONE! Pages added to:")
print(f"  {pages_dir}")
print()
print("To use a page, run:")
print(f"  python switch_page.py list")
print(f"  python switch_page.py <folder_name>")
print()
print("Each page now has its own:")
print("  - .env (page-specific tokens)")
print("  - config.json (metadata)")
print("  - data/ (isolated scheduled_jobs.json, review_state.json)")