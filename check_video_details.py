#!/usr/bin/env python3
import os, requests
from dotenv import load_dotenv
load_dotenv()

PAGE_ID = os.getenv('PAGE_ID')
TOKEN = os.getenv('PAGE_ACCESS_TOKEN')
h = {'Authorization': f'Bearer {TOKEN}'}

# Get recent videos with full details
r = requests.get(f'https://graph.facebook.com/v19.0/{PAGE_ID}/videos', headers=h, params={'fields': 'id,title,description,created_time,permalink_url,length,thumbnails', 'limit': 20})
data = r.json()

for v in data.get('data', []):
    print(f"ID: {v['id']}")
    print(f"  Title: {v.get('title', 'NO TITLE')}")
    desc = v.get('description', 'NO DESCRIPTION')
    print(f"  Desc: {desc[:100]}")
    print(f"  Created: {v.get('created_time')}")
    print(f"  URL: {v.get('permalink_url', 'N/A')}")
    print(f"  Length: {v.get('length', 'N/A')}s")
    print()