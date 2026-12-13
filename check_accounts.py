import requests
import os
from dotenv import load_dotenv
load_dotenv(r'D:\Claude\facebook\meta-social-toolkit\.env')

page_token = os.getenv('PAGE_ACCESS_TOKEN')
page_id = os.getenv('PAGE_ID')
ig_user_id = os.getenv('IG_USER_ID')
app_id = os.getenv('META_APP_ID')
app_secret = os.getenv('META_APP_SECRET')

# Get page info
url = f'https://graph.facebook.com/v19.0/{page_id}'
params = {'access_token': page_token, 'fields': 'name,id,category,access_token'}
r = requests.get(url, params=params)
page_info = r.json()
print('=== FACEBOOK PAGE ===')
print(f'Name: {page_info.get("name")}')
print(f'ID: {page_info.get("id")}')
print(f'Category: {page_info.get("category")}')

# Get Instagram Business Account info
url = f'https://graph.facebook.com/v19.0/{ig_user_id}'
params = {'access_token': page_token, 'fields': 'username,name,id,profile_picture_url'}
r = requests.get(url, params=params)
ig_info = r.json()
print('\n=== INSTAGRAM BUSINESS ACCOUNT ===')
print(f'Username: {ig_info.get("username")}')
print(f'Name: {ig_info.get("name")}')
print(f'ID: {ig_info.get("id")}')

# Also check the app info
url = f'https://graph.facebook.com/v19.0/{app_id}'
params = {'access_token': f'{app_id}|{app_secret}', 'fields': 'name,id'}
r = requests.get(url, params=params)
app_info = r.json()
print('\n=== META APP ===')
print(f'Name: {app_info.get("name")}')
print(f'ID: {app_info.get("id")}')