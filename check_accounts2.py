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
print("=== FACEBOOK PAGE RESPONSE ===")
print(r.status_code)
print(r.json())

# Get Instagram Business Account info
url = f'https://graph.facebook.com/v19.0/{ig_user_id}'
params = {'access_token': page_token, 'fields': 'username,name,id,profile_picture_url'}
r = requests.get(url, params=params)
print("\n=== INSTAGRAM BUSINESS ACCOUNT RESPONSE ===")
print(r.status_code)
print(r.json())

# Also check the app info
url = f'https://graph.facebook.com/v19.0/{app_id}'
params = {'access_token': f'{app_id}|{app_secret}', 'fields': 'name,id'}
r = requests.get(url, params=params)
print("\n=== META APP RESPONSE ===")
print(r.status_code)
print(r.json())