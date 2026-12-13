#!/usr/bin/env python3
"""
Check and Delete Active Ads via Marketing API
"""

import asyncio
import httpx
from datetime import datetime

# Your credentials
ACCESS_TOKEN = 'EAAU2S5ivMNUBS0XJK3sliaPrAH4dLMwrSAUdwggQ5tyy1wo5mjG3QrZAUmYlJrzVcAlFCvIgsu5lOtYTJ4Yzot1fS9nWDI3CKC08kkJC4iqdqmSK7eu7rZCZB3F2Jsu9m03aWbzXRSMEc5IF72TjZAuhqiTmWl2skIpb5H6ySJYl1L4zZC5GCrnrd970U7YeMwZA6eSXCGZBm5VskAj25Pip1zWB4fD7XiCiNMmYyf1E65wpU2ZBbaDnWSEZD'
# Note: This is the Page token. For Marketing API, we might need the User token or a system user token.

# Try with the User token instead
USER_TOKEN = 'EAAU2S5ivMNUBS8L7SXDA33JVf5XYTfidkrqi7ZCWJLeL2CqmlE9yMkpVtLRpMtZA7liKj1XiiHwvQAg9ThtBSdopsRDadYlqt8TZA9nJ0F1mPApM8mL88APCDR7fRLGMXhISdslg7dr5XTVChkTtIJY15dGXHZCeg3g8IOVjHHnLGE0AlaUuvDJwpDYylxARo9q3MQJxPW83aJRLcdPad3ZBzLD4ZB6Qqkj6loNYRITSGpZC8XM2Xwl'

# Also try the second user token
USER_TOKEN_2 = 'EAAU2S5ivMNUBS2cYknSLIkfSmtOP161uLsf2PLUULvWR6gYOq4pnKVngBFvKET4ZA9FQvB8PcNepYhCWtpnGzftYCwtXP5VNcst3yAc5VnSyK3aXEHZCQpVZAqZAybTeSuvxNfZBcvs7vOyULAKIRsdAdNpBjMZCdvddChT0RsFS3RCzpXvkGat8aglRQJyc3lwiIt9ZClFZBJ53QFNMUnOeboBLZBKySAoJ4bnGUlyUnCv6y1bgkF9ZCe8O0ZD'

MARKETING_API = "https://graph.facebook.com/v20.0"

async def get_ad_accounts(token):
    """Get ad accounts accessible by this token."""
    async with httpx.AsyncClient() as client:
        resp = await client.get(
            f"{MARKETING_API}/me/adaccounts",
            params={'access_token': token}
        )
        return resp.json()

async def get_campaigns(token, account_id):
    """Get campaigns for an ad account."""
    async with httpx.AsyncClient() as client:
        resp = await client.get(
            f"{MARKETING_API}/{account_id}/campaigns",
            params={
                'access_token': token,
                'fields': 'id,name,status,objective,created_time,updated_time',
                'limit': 100
            }
        )
        return resp.json()

async def get_ad_sets(token, account_id):
    """Get ad sets for an ad account."""
    async with httpx.AsyncClient() as client:
        resp = await client.get(
            f"{MARKETING_API}/{account_id}/adsets",
            params={
                'access_token': token,
                'fields': 'id,name,campaign_id,status,created_time,updated_time',
                'limit': 100
            }
        )
        return resp.json()

async def get_ads(token, account_id):
    """Get ads for an ad account."""
    async with httpx.AsyncClient() as client:
        resp = await client.get(
            f"{MARKETING_API}/{account_id}/ads",
            params={
                'access_token': token,
                'fields': 'id,name,adset_id,campaign_id,status,created_time,updated_time',
                'limit': 100
            }
        )
        return resp.json()

async def delete_ad(token, ad_id):
    """Delete an ad (move to ARCHIVED/DELETED)."""
    async with httpx.AsyncClient() as client:
        resp = await client.post(
            f"{MARKETING_API}/{ad_id}",
            params={'access_token': token},
            json={'status': 'DELETED'}
        )
        return resp.json()

async def main():
    print("=" * 60)
    print("CHECKING FOR ACTIVE ADS")
    print("=" * 60)
    
    tokens_to_try = [
        ("User Token 1", USER_TOKEN),
        ("User Token 2", USER_TOKEN_2),
        ("Page Token", ACCESS_TOKEN),
    ]
    
    for token_name, token in tokens_to_try:
        print(f"\n--- Trying {token_name} ---")
        try:
            # Get ad accounts
            accounts_data = await get_ad_accounts(token)
            
            if 'error' in accounts_data:
                print(f"  Error: {accounts_data['error']['message']}")
                continue
                
            accounts = accounts_data.get('data', [])
            if not accounts:
                print("  No ad accounts found")
                continue
            
            print(f"  Found {len(accounts)} ad account(s)")
            
            for account in accounts:
                account_id = account.get('id', '').replace('act_', '')
                account_name = account.get('name', 'Unknown')
                print(f"\n  Account: {account_name} ({account_id})")
                
                # Get campaigns
                campaigns_data = await get_campaigns(token, account.get('id'))
                campaigns = campaigns_data.get('data', [])
                print(f"  Campaigns: {len(campaigns)}")
                
                active_campaigns = [c for c in campaigns if c.get('status') == 'ACTIVE']
                if active_campaigns:
                    print(f"  ACTIVE Campaigns: {len(active_campaigns)}")
                    for c in active_campaigns:
                        print(f"    - {c.get('name')} (ID: {c.get('id')})")
                
                # Get ad sets
                adsets_data = await get_ad_sets(token, account.get('id'))
                adsets = adsets_data.get('data', [])
                print(f"  Ad Sets: {len(adsets)}")
                
                active_adsets = [a for a in adsets if a.get('status') == 'ACTIVE']
                if active_adsets:
                    print(f"  ACTIVE Ad Sets: {len(active_adsets)}")
                    for a in active_adsets:
                        print(f"    - {a.get('name')} (ID: {a.get('id')})")
                
                # Get ads
                ads_data = await get_ads(token, account.get('id'))
                ads = ads_data.get('data', [])
                print(f"  Ads: {len(ads)}")
                
                active_ads = [a for a in ads if a.get('status') == 'ACTIVE']
                if active_ads:
                    print(f"  ACTIVE Ads: {len(active_ads)}")
                    for a in active_ads:
                        print(f"    - {a.get('name')} (ID: {a.get('id')}) - Status: {a.get('status')}")
                        
                        # Ask to delete
                        print(f"      -> Deleting ad {a.get('id')}...")
                        result = await delete_ad(token, a.get('id'))
                        if 'success' in result and result['success']:
                            print(f"      ✅ Deleted successfully")
                        else:
                            print(f"      ❌ Failed: {result}")
                else:
                    print("  No active ads found")
                    
        except Exception as e:
            print(f"  Error: {e}")

if __name__ == "__main__":
    asyncio.run(main())