#!/usr/bin/env python3
"""
Check ad account ownership details
"""
import asyncio
import httpx

USER_TOKEN = 'EAAiM0VLgBSUBTLZC920fZBEZA1tHrI2QbnL0aTmf8kV7JcMkEDtg9pxASS1nGHitXjaob3uydLcNhJ11SZCPzvOBzTmIPuFfXZCZALymL20RtFxhgwlcluQTYN4S2Egyj71zHROw56DQhqEMVIQmzWwcEwcHMN6NiodVdRDegpPCdLqwyQnae8Xz6XYD5qHxZCvuoZAVjtFrMOg56bizqZCtMGnc3Nd8W2B6JfKZCtUjzTIJpKoEgtERDOIZAHM362JTbCeDDvE1V9EGGUVRWOVwkZBLVJ7Pt8AHE8Xz3OGKsgZDZD'

MARKETING_API = "https://graph.facebook.com/v20.0"

async def main():
    account_id = "act_182232781919320"
    
    print("=" * 60)
    print(f"CHECKING ACCOUNT OWNERSHIP: {account_id}")
    print("=" * 60)
    
    async with httpx.AsyncClient() as client:
        # Get account details with owner info
        resp = await client.get(
            f"{MARKETING_API}/{account_id}",
            params={
                'access_token': USER_TOKEN,
                'fields': 'id,name,account_status,owner,business,created_time,timezone_name,currency,partner,agency_client_declaration'
            }
        )
        data = resp.json()
        
        if 'error' in data:
            print(f"❌ Error: {data['error']['message']}")
            return
        
        print(f"\n📋 Account ID: {data.get('id')}")
        print(f"📝 Name: {data.get('name')}")
        print(f"📊 Status: {data.get('account_status')} (101 = Closed)")
        print(f"🕐 Created: {data.get('created_time')}")
        print(f"🌍 Timezone: {data.get('timezone_name')}")
        print(f"💰 Currency: {data.get('currency')}")
        
        # Owner details (owner is a string ID)
        owner = data.get('owner')
        if owner:
            print(f"\n👤 OWNER:")
            print(f"   ID: {owner}")
            # Try to get owner name
            try:
                owner_resp = await client.get(
                    f"{MARKETING_API}/{owner}",
                    params={'access_token': USER_TOKEN, 'fields': 'id,name'}
                )
                owner_data = owner_resp.json()
                if 'error' not in owner_data:
                    print(f"   Name: {owner_data.get('name')}")
                    print(f"   ID: {owner_data.get('id')}")
            except:
                print(f"   Name: (could not fetch)")
        
        # Business details
        business = data.get('business')
        if business:
            print(f"\n🏢 BUSINESS:")
            if isinstance(business, dict):
                print(f"   ID: {business.get('id')}")
                print(f"   Name: {business.get('name')}")
            else:
                print(f"   ID: {business}")
        
        # Partner
        partner = data.get('partner')
        if partner:
            print(f"\n🤝 PARTNER:")
            print(f"   {partner}")
        
        # Agency client declaration
        agency = data.get('agency_client_declaration')
        if agency:
            print(f"\n📋 AGENCY DECLARATION:")
            print(f"   {agency}")
        
        # Also check user's ad accounts to see permissions
        print("\n" + "=" * 60)
        print("YOUR AD ACCOUNTS (for comparison)")
        print("=" * 60)
        
        resp2 = await client.get(
            f"{MARKETING_API}/me/adaccounts",
            params={'access_token': USER_TOKEN, 'fields': 'id,name,account_status,owner,business'}
        )
        accounts = resp2.json().get('data', [])
        
        for acc in accounts:
            owner_info = acc.get('owner', '')
            business_info = acc.get('business', {})
            print(f"\n  {acc.get('name')} ({acc.get('id')})")
            print(f"    Status: {acc.get('account_status')}")
            print(f"    Owner: {owner_info}")
            if business_info:
                if isinstance(business_info, dict):
                    print(f"    Business: {business_info.get('name')} ({business_info.get('id')})")
                else:
                    print(f"    Business: {business_info}")

if __name__ == "__main__":
    asyncio.run(main())