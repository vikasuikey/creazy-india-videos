#!/usr/bin/env python3
"""
Delete Active Ads for Creazy India (Permanent)
"""
import asyncio
import httpx

# Current valid token for Creazy India
USER_TOKEN = 'EAAiM0VLgBSUBTLZC920fZBEZA1tHrI2QbnL0aTmf8kV7JcMkEDtg9pxASS1nGHitXjaob3uydLcNhJ11SZCPzvOBzTmIPuFfXZCZALymL20RtFxhgwlcluQTYN4S2Egyj71zHROw56DQhqEMVIQmzWwcEwcHMN6NiodVdRDegpPCdLqwyQnae8Xz6XYD5qHxZCvuoZAVjtFrMOg56bizqZCtMGnc3Nd8W2B6JfKZCtUjzTIJpKoEgtERDOIZAHM362JTbCeDDvE1V9EGGUVRWOVwkZBLVJ7Pt8AHE8Xz3OGKsgZDZD'

MARKETING_API = "https://graph.facebook.com/v20.0"

# Active ads to delete
ADS_TO_DELETE = [
    {"id": "6453103584349", "name": "Ongoing messages ad Creazy India"},
    {"id": "6452078030349", "name": "Post: Rishu and Rani ki Prem Kahani"},
]

async def delete_ad(token, ad_id):
    """Delete/archive an ad"""
    async with httpx.AsyncClient() as client:
        resp = await client.post(
            f"{MARKETING_API}/{ad_id}",
            params={'access_token': token},
            json={'status': 'DELETED'}
        )
        return resp.json()

async def main():
    print("=" * 60)
    print("DELETING ACTIVE ADS - CREAZY INDIA")
    print("=" * 60)
    
    for ad in ADS_TO_DELETE:
        ad_id = ad["id"]
        ad_name = ad["name"]
        print(f"\n🗑️  Deleting: {ad_name} (ID: {ad_id})")
        
        try:
            result = await delete_ad(USER_TOKEN, ad_id)
            
            if 'success' in result and result['success']:
                print(f"   ✅ Successfully deleted")
            elif 'error' in result:
                error = result['error']
                print(f"   ❌ Error: {error.get('message')}")
                print(f"      Code: {error.get('code')}, Subcode: {error.get('error_subcode')}")
            else:
                print(f"   Response: {result}")
                
        except Exception as e:
            print(f"   ❌ Exception: {e}")
    
    print("\n" + "=" * 60)
    print("DELETION COMPLETE")
    print("=" * 60)
    
    # Verify deletion
    print("\n🔍 Verifying deletion...")
    await verify_deletion()

async def verify_deletion():
    """Check if ads are deleted"""
    async with httpx.AsyncClient() as client:
        for ad in ADS_TO_DELETE:
            ad_id = ad["id"]
            resp = await client.get(
                f"{MARKETING_API}/{ad_id}",
                params={'access_token': USER_TOKEN, 'fields': 'id,name,status'}
            )
            data = resp.json()
            if 'error' in data:
                print(f"   ✅ {ad['name']}: Deleted (not found)")
            else:
                status = data.get('status', 'UNKNOWN')
                print(f"   ⚠️  {ad['name']}: Still exists - Status: {status}")

if __name__ == "__main__":
    asyncio.run(main())