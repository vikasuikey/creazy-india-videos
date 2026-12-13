#!/usr/bin/env python3
"""Check scheduled posts on the page."""

import asyncio
import httpx

PAGE_TOKEN = 'EAAU2S5ivMNUBS0XJK3sliaPrAH4dLMwrSAUdwggQ5tyy1wo5mjG3QrZAUmYlJrzVcAlFCvIgsu5lOtYTJ4Yzot1fS9nWDI3CKC08kkJC4iqdqmSK7eu7rZCZB3F2Jsu9m03aWbzXRSMEc5IF72TjZAuhqiTmWl2skIpb5H6ySJYl1L4zZC5GCrnrd970U7YeMwZA6eSXCGZBm5VskAj25Pip1zWB4fD7XiCiNMmYyf1E65wpU2ZBbaDnWSEZD'

async def check_scheduled_posts():
    """Check scheduled posts on the page."""
    async with httpx.AsyncClient() as client:
        # Get scheduled posts
        resp = await client.get(
            'https://graph.facebook.com/v20.0/1054985644367720/scheduled_posts',
            params={
                'access_token': PAGE_TOKEN,
                'fields': 'id,message,created_time,scheduled_publish_time,status_type',
                'limit': 10
            }
        )
        data = resp.json()
        print("Scheduled Posts (from Meta):")
        if 'data' in data:
            for post in data.get('data', []):
                print(f"  ID: {post.get('id')}")
                print(f"  Created: {post.get('created_time')}")
                print(f"  Scheduled: {post.get('scheduled_publish_time', 'N/A')}")
                print(f"  Status: {post.get('status_type')}")
                print(f"  Message: {post.get('message', '')[:50]}...")
                print()
        else:
            print(f"  Response: {data}")
        
        # Also check total count
        resp2 = await client.get(
            'https://graph.facebook.com/v20.0/1054985644367720/scheduled_posts',
            params={
                'access_token': PAGE_TOKEN,
                'summary': 'true',
                'limit': 0
            }
        )
        data2 = resp2.json()
        print(f"Total scheduled posts (per Meta): {data2.get('summary', {}).get('total_count', 'N/A')}")

asyncio.run(check_scheduled_posts())