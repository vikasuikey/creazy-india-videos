import requests
import os
from dotenv import load_dotenv
load_dotenv(r'D:\Claude\facebook\meta-social-toolkit\.env')

page_token = os.getenv('PAGE_ACCESS_TOKEN')
page_id = os.getenv('PAGE_ID')
ig_user_id = os.getenv('IG_USER_ID')
app_id = os.getenv('META_APP_ID')
app_secret = os.getenv('META_APP_SECRET')
user_token = os.getenv('USER_ACCESS_TOKEN')

# Try to get page info using user token (might have different permissions)
url = f'https://graph.facebook.com/v19.0/{page_id}'
params = {'access_token': user_token, 'fields': 'name,id,category,access_token'}
r = requests.get(url, params=params)
print("=== FACEBOOK PAGE with USER TOKEN ===")
print(r.status_code)
print(r.json())

# Try to get IG info with user token
url = f'https://graph.facebook.com/v19.0/{ig_user_id}'
params = {'access_token': user_token, 'fields': 'username,name,id,profile_picture_url'}
r = requests.get(url, params=params)
print("\n=== INSTAGRAM BUSINESS ACCOUNT with USER TOKEN ===")
print(r.status_code)
print(r.json())

# Also try to debug the page token
url = 'https://graph.facebook.com/v19.0/debug_token'
params = {'input_token': page_token, 'access_token': f'{app_id}|{app_secret}'}
r = requests.get(url, params=params)
print("\n=== DEBUG PAGE TOKEN ===")
print(r.status_code)
print(r.json())

# Debug user token
url = 'https://graph.facebook.com/v19.0/debug_token'
params = {'input_token': user_token, 'access_token': f'{app_id}|{app_secret}'}
r = requests.get(url, params=params)
print("\n=== DEBUG USER TOKEN ===")
print(r.status_code)
print(r.json())

# Get user's pages
url = 'https://graph.facebook.com/v19.0/me/accounts'
params = {'access_token': user_token, 'fields': 'name,id,category,access_token'}
r = requests.get(url, params=params)
print("\n=== USER'S PAGES ===")
print(r.status_code)
print(r.json())