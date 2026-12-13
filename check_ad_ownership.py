#!/usr/bin/env python3
"""
Check ad ownership and try deletion with ad account token
"""
import asyncio
import httpx

# Current valid token for Creazy India
USER_TOKEN = 'EAAiM0VLgBSUBTLZC920fZBEZA1tHrI2QbnL0aTmf8kV7JcMkEDtg9pxASS1nGHitXjaob3uydLcNhJ11SZCPzvOBzTmIPuFfXZCZALymL20RtFxhgwlcluQTYN4S2Egyj71zHROw56DQhqEMVIQmzWwcEwcHMN6NiodVdRDegpPCdLqwyQnae8Xz6XYD5qHxZCvuoZAVjtFrMOg56bizqZCtMGnc3Nd8W2B6JfKZCtUjzTIJpKoEgtERDOIZAHM362JTbCeDDvE1V9EGGUVRWOVwkZBLVJ7Pt8AHE8Xz3OGKsgZDZD'

MARKETING_API = "https://graph.facebook.com/v20.0"

ADS_TO_DELETE = [
    {"id": "6453103584349", "name": "Ongoing messages ad Creazy India"},
    {"id": "6452078030349", "name": "Post: Rishu and Rani ki Prem Kahani"},
]

async def get_ad_details(token, ad_id):
    """Get full ad details including ad account"""
    async with httpx.AsyncClient() as client:
        resp = await client.get(
            f"{MARKETING_API}/{ad_id}",
            params={
                'access_token': token, 
                'fields': 'id,name,status,adset{campaign{id,account_id}},account_id'
            }
        )
        return resp.json()

async def get_ad_account_token(token, account_id):
    """Try to get a token for the ad account"""
    async with httpx.AsyncClient() as client:
        resp = await client.get(
            f"{MARKETING_API}/{account_id}",
            params={'access_token': token, 'fields': 'id,name,owner'}
        )
        return resp.json()

async def main():
    print("=" * 60)
    print("CHECKING AD OWNERSHIP & PERMISSIONS")
    print("=" * 60)
    
    async with httpx.AsyncClient() as client:
        for ad in ADS_TO_DELETE:
            ad_id = ad["id"]
            print(f"\n🔍 Checking: {ad['name']} (ID: {ad_id})")
            
            # Get ad details
            resp = await client.get(
                f"{MARKETING_API}/{ad_id}",
                params={
                    'access_token': USER_TOKEN, 
                    'fields': 'id,name,status,adset{campaign{id,account_id,objective}},account_id,campaign_id,adset_id'
                }
            )
            data = resp.json()
            
            if 'error' in data:
                print(f"   ❌ Error: {data['error']['message']}")
                continue
            
            print(f"   Ad ID: {data.get('id')}")
            print(f"   Name: {data.get('name')}")
            print(f"   Status: {data.get('status')}")
            
            adset = data.get('adset', {})
            campaign = adset.get('campaign', {})
            account_id = campaign.get('account_id') or data.get('account_id')
            
            print(f"   Ad Set ID: {data.get('adset_id')}")
            print(f"   Campaign ID: {data.get('campaign_id')}")
            print(f"   Account ID: {account_id}")
            
            if account_id:
                print(f"\n   📋 Account: {account_id}")
                
                # Check account owner/permissions
                try:
                    acc_resp = await client.get(
                        f"{MARKETING_API}/{account_id}",
                        params={'access_token': USER_TOKEN, 'fields': 'id,name,owner,account_status,business'}
                    )
                    acc_data = acc_resp.json()
                    if 'error' not in acc_data:
                        print(f"   Account Name: {acc_data.get('name')}")
                        print(f"   Owner: {acc_data.get('owner')}")
                        print(f"   Status: {acc_data.get('account_status')}")
                        if 'business' in acc_data:
                            print(f"   Business: {acc_data['business']}")
                except:
                    pass

    print("\n" + "=" * 60)
    print("NEXT STEPS")
    print("=" * 60)
    print("1. Ads might be owned by a System User or different Business Manager")
    print("2. You may need to delete via:")
    print("   - Facebook Ads Manager UI (manually)")
    print("   - Business Manager > Ad Accounts")
    print("   - System User token with admin access")
    print("3. Check: https://business.facebook.com/adsmanager")

if __name__ == "__main__":
    asyncio.run(main())