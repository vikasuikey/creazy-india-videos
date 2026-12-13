import os
import json
from dotenv import load_dotenv
load_dotenv(r'D:\Claude\facebook\meta-social-toolkit\.env')

app_id = os.getenv('META_APP_ID')
app_secret = os.getenv('META_APP_SECRET')

print("=" * 60)
print("MULTI-PAGE ACCOUNT FOLDER STRUCTURE SETUP")
print("=" * 60)
print()
print("Once you have a VALID user access token, run this script to:")
print("1. Discover all your pages and their Instagram accounts")
print("2. Create folder structure per page")
print("3. Generate .env files for each page")
print()
print("STEP 1: Get a valid user token from:")
print("  https://developers.facebook.com/tools/explorer/")
print("  - Select your app: Business (1467073195618517)")
print("  - Get User Token with permissions:")
print("    pages_show_list, pages_read_engagement, pages_manage_posts,")
print("    instagram_basic, instagram_content_publish, instagram_manage_comments,")
print("    instagram_manage_insights, instagram_manage_messages")
print()
print("STEP 2: Paste the token below and run this script again")
print()
print("=" * 60)

# Check if user provided a token via env var or input
user_token = os.getenv('NEW_USER_TOKEN')
if not user_token:
    print("No NEW_USER_TOKEN found in environment.")
    print("Set it with: $env:NEW_USER_TOKEN='your_token_here'")
    print("Or edit this script to add your token directly.")
    exit(0)

# If we have a token, proceed to discover pages
url = 'https://graph.facebook.com/v19.0/me/accounts'
params = {'access_token': user_token, 'fields': 'name,id,category,access_token,instagram_business_account{username,id,name}'}
r = requests.get(url, params=params)

if r.status_code != 200:
    print(f"Error: {r.json()}")
    exit(1)

data = r.json()
pages = data.get('data', [])

print(f"\nFound {len(pages)} page(s):\n")

base_dir = r'D:\Claude\facebook\meta-social-toolkit'
pages_dir = os.path.join(base_dir, 'pages')
os.makedirs(pages_dir, exist_ok=True)

for page in pages:
    page_name = page['name'].replace(' ', '_').replace('/', '_')
    page_id = page['id']
    page_token = page.get('access_token', '')
    ig_account = page.get('instagram_business_account')
    
    # Create page folder
    page_folder = os.path.join(pages_dir, f"{page_name}_{page_id}")
    os.makedirs(page_folder, exist_ok=True)
    os.makedirs(os.path.join(page_folder, 'data'), exist_ok=True)
    os.makedirs(os.path.join(page_folder, 'data', 'thumbnails'), exist_ok=True)
    
    # Create .env for this page
    env_content = f"""# Page: {page['name']} ({page_id})
# Generated automatically

PAGE_ACCESS_TOKEN={page_token}
PAGE_ID={page_id}
PAGE_NAME={page['name']}
PAGE_CATEGORY={page.get('category', '')}
"""
    
    if ig_account:
        env_content += f"""IG_USER_ID={ig_account['id']}
IG_USERNAME={ig_account.get('username', '')}
IG_NAME={ig_account.get('name', '')}
"""
    
    env_content += f"""
META_APP_ID={app_id}
META_APP_SECRET={app_secret}
USER_ACCESS_TOKEN={user_token}

TIMEZONE=Asia/Kolkata
"""
    
    env_path = os.path.join(page_folder, '.env')
    with open(env_path, 'w') as f:
        f.write(env_content)
    
    # Create config.json for the page
    config = {
        "page_id": page_id,
        "page_name": page['name'],
        "page_category": page.get('category', ''),
        "page_access_token": page_token,
        "ig_user_id": ig_account['id'] if ig_account else None,
        "ig_username": ig_account.get('username', '') if ig_account else None,
        "ig_name": ig_account.get('name', '') if ig_account else None,
        "folder": page_folder
    }
    
    config_path = os.path.join(page_folder, 'config.json')
    with open(config_path, 'w') as f:
        json.dump(config, indent=2)
    
    print(f"✅ Created: {page_folder}")
    print(f"   Page: {page['name']} ({page_id})")
    print(f"   Category: {page.get('category', 'N/A')}")
    if ig_account:
        print(f"   Instagram: @{ig_account.get('username', 'N/A')} ({ig_account['id']})")
    print()

print("=" * 60)
print("DONE! Folder structure created under:")
print(f"  {pages_dir}")
print()
print("Each page folder contains:")
print("  - .env (page-specific tokens)")
print("  - config.json (page metadata)")
print("  - data/ (for scheduled_jobs.json, review_state.json)")
print("  - data/thumbnails/")
print()
print("To use a specific page, copy its .env to the root or")
print("modify scripts to read from pages/<page_folder>/.env")