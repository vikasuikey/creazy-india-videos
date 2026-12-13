import asyncio
import httpx

async def get_page_token():
    user_token = 'EAAU2S5ivMNUBS2cYknSLIkfSmtOP161uLsf2PLUULvWR6gYOq4pnKVngBFvKET4ZA9FQvB8PcNepYhCWtpnGzftYCwtXP5VNcst3yAc5VnSyK3aXEHZCQpVZAqZAybTeSuvxNfZBcvs7vOyULAKIRsdAdNpBjMZCdvddChT0RsFS3RCzpXvkGat8aglRQJyc3lwiIt9ZClFZBJ53QFNMUnOeboBLZBKySAoJ4bnGUlyUnCv6y1bgkF9ZCe8O0ZD'
    page_id = '1054985644367720'
    
    async with httpx.AsyncClient() as client:
        resp = await client.get(
            'https://graph.facebook.com/v20.0/me/accounts',
            params={'access_token': user_token}
        )
        data = resp.json()
        
        for page in data.get('data', []):
            if page['id'] == page_id:
                print('PAGE_ACCESS_TOKEN=' + page['access_token'])
                return page['access_token']
        
        print('Page not found in accounts')
        for p in data.get('data', []):
            print('  {}: {}'.format(p['name'], p['id']))

asyncio.run(get_page_token())