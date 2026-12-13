#!/usr/bin/env python3
import os, requests
from dotenv import load_dotenv
load_dotenv()

IG_USER_ID = os.getenv('IG_USER_ID')
TOKEN = os.getenv('PAGE_ACCESS_TOKEN')
h = {'Authorization': f'Bearer {TOKEN}'}

r = requests.get(f'https://graph.facebook.com/v19.0/{IG_USER_ID}/media', headers=h, params={'fields': 'id,caption,media_type,media_product_type,timestamp,permalink', 'limit': 10})
data = r.json()

for m in data.get('data', []):
    print(f'ID: {m["id"]}')
    cap = m.get('caption', 'NO CAPTION')
    print(f'  Caption: {cap[:150]}')
    print(f'  Type: {m.get("media_type")}/{m.get("media_product_type")}')
    print(f'  Created: {m.get("timestamp")}')
    print(f'  URL: {m.get("permalink")}')
    print()