#!/usr/bin/env python3
"""
Check Active Ads for Creazy India (App: 2406630480151845)
Uses current valid tokens
"""
import asyncio
import httpx

# Current valid tokens for Creazy India (App: 2406630480151845)
USER_TOKEN = 'EAAiM0VLgBSUBTLZC920fZBEZA1tHrI2QbnL0aTmf8kV7JcMkEDtg9pxASS1nGHitXjaob3uydLcNhJ11SZCPzvOBzTmIPuFfXZCZALymL20RtFxhgwlcluQTYN4S2Egyj71zHROw56DQhqEMVIQmzWwcEwcHMN6NiodVdRDegpPCdLqwyQnae8Xz6XYD5qHxZCvuoZAVjtFrMOg56bizqZCtMGnc3Nd8W2B6JfKZCtUjzTIJpKoEgtERDOIZAHM362JTbCeDDvE1V9EGGUVRWOVwkZBLVJ7Pt8AHE8Xz3OGKsgZDZD'

MARKETING_API = "https://graph.facebook.com/v20.0"

async def get_ad_accounts(token):
    async with httpx.AsyncClient() as client:
        resp = await client.get(
            f"{MARKETING_API}/me/adaccounts",
            params={'access_token': token}
        )
        return resp.json()

async def get_campaigns(token, account_id):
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

async def main():
    print("=" * 60)
    print("CHECKING ACTIVE ADS - CREAZY INDIA")
    print("=" * 60)
    print(f"App: 2406630480151845")
    print(f"Time: {asyncio.get_event_loop().time()}")
    print()
    
    try:
        # Get ad accounts
        accounts_data = await get_ad_accounts(USER_TOKEN)
        
        if 'error' in accounts_data:
            print(f"❌ Error: {accounts_data['error']['message']}")
            return
            
        accounts = accounts_data.get('data', [])
        if not accounts:
            print("✅ No ad accounts found")
            return
            
        print(f"📊 Found {len(accounts)} ad account(s)\n")
        
        total_active_ads = 0
        
        for account in accounts:
            account_id = account.get('id', '')
            account_name = account.get('name', 'Unknown')
            print(f"📁 Account: {account_name} ({account_id})")
            
            # Get campaigns
            campaigns_data = await get_campaigns(token=USER_TOKEN, account_id=account_id)
            campaigns = campaigns_data.get('data', [])
            
            active_campaigns = [c for c in campaigns if c.get('status') == 'ACTIVE']
            print(f"  Campaigns: {len(campaigns)} total, {len(active_campaigns)} ACTIVE")
            
            for c in active_campaigns:
                print(f"    🔴 ACTIVE: {c.get('name')} (ID: {c.get('id')})")
            
            # Get ad sets
            adsets_data = await get_ad_sets(token=USER_TOKEN, account_id=account_id)
            adsets = adsets_data.get('data', [])
            
            active_adsets = [a for a in adsets if a.get('status') == 'ACTIVE']
            print(f"  Ad Sets: {len(adsets)} total, {len(active_adsets)} ACTIVE")
            
            for a in active_adsets:
                print(f"    🔴 ACTIVE: {a.get('name')} (ID: {a.get('id')})")
            
            # Get ads
            ads_data = await get_ads(token=USER_TOKEN, account_id=account_id)
            ads = ads_data.get('data', [])
            
            active_ads = [a for a in ads if a.get('status') == 'ACTIVE']
            total_active_ads += len(active_ads)
            
            print(f"  Ads: {len(ads)} total, {len(active_ads)} ACTIVE")
            
            if active_ads:
                for a in active_ads:
                    print(f"    🔴 ACTIVE AD: {a.get('name')} (ID: {a.get('id')})")
                    print(f"      Campaign: {a.get('campaign_id')}, Ad Set: {a.get('adset_id')}")
            else:
                print("  ✅ No active ads")
            
            print()
        
        print("=" * 60)
        if total_active_ads == 0:
            print("✅ NO ACTIVE ADS RUNNING")
        else:
            print(f"⚠️  TOTAL ACTIVE ADS: {total_active_ads}")
        print("=" * 60)
        
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(main())