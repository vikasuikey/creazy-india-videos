import requests
import os
from dotenv import load_dotenv
load_dotenv(r'D:\Claude\facebook\meta-social-toolkit\.env')

# Try with the token from check_pages.py
user_token = 'EAAU2S5ivMNUBS2cYknSLIkfSmtOP161uLsf2PLUULvWR6gYOq4pnKVngBFvKET4ZA9FQvB8PcNepYhCWtpnGzftYCwtXP5VNcst3yAc5VnSyK3aXEHZCQpVZAqZAybTeSuvxNfZBcvs7vOyULAKIRsdAdNpBjMZCdvddChT0RsFS3RCzpXvkGat8aglRQJyc3lwiIt9ZClFZBJ53QFNMUnOeboBLZBKySAoJ4bnGUlyUnCv6y1bgkF9ZCe8O0ZD'

app_id = os.getenv('META_APP_ID')
app_secret = os.getenv('META_APP_SECRET')

# Debug this token first
url = 'https://graph.facebook.com/v19.0/debug_token'
params = {'input_token': user_token, 'access_token': f'{app_id}|{app_secret}'}
r = requests.get(url, params=params)
print("=== DEBUG TOKEN FROM check_pages.py ===")
print(r.status_code)
print(r.json())

# Get user's pages
url = 'https://graph.facebook.com/v19.0/me/accounts'
params = {'access_token': user_token, 'fields': 'name,id,category,access_token,instagram_business_account'}
r = requests.get(url, params=params)
print("\n=== USER'S PAGES ===")
print(r.status_code)
import json
print(json.dumps(r.json(), indent=2))