#!/usr/bin/env python3
import os
import requests
from dotenv import load_dotenv
load_dotenv()

PAGE_ID = os.getenv('PAGE_ID')
IG_USER_ID = os.getenv('IG_USER_ID')
PAGE_ACCESS_TOKEN = os.getenv('PAGE_ACCESS_TOKEN')

headers = {'Authorization': f'Bearer {PAGE_ACCESS_TOKEN}'}

# Check Facebook Page videos (including drafts)
print('=== FACEBOOK PAGE VIDEOS ===')
url = f'https://graph.facebook.com/v19.0/{PAGE_ID}/videos'
params = {'fields': 'id,title,description,status,published,created_time', 'limit': 50}
resp = requests.get(url, headers=headers, params=params)
data = resp.json()
for v in data.get('data', []):
    status = v.get('status', {})
    print(f"  ID: {v['id']} | Published: {v.get('published')} | Status: {status.get('video_status', 'N/A')} | Created: {v.get('created_time')}")

# Check Instagram Media (including drafts)
print('\n=== INSTAGRAM MEDIA ===')
url = f'https://graph.facebook.com/v19.0/{IG_USER_ID}/media'
params = {'fields': 'id,caption,media_type,media_product_type,status_code,timestamp,permalink', 'limit': 50}
resp = requests.get(url, headers=headers, params=params)
data = resp.json()
for m in data.get('data', []):
    print(f"  ID: {m['id']} | Type: {m.get('media_type')}/{m.get('media_product_type')} | Status: {m.get('status_code')} | Created: {m.get('timestamp')}")