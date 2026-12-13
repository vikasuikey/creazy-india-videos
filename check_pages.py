import asyncio
import httpx

async def get_pages():
    user_token = 'EAAU2S5ivMNUBS2cYknSLIkfSmtOP161uLsf2PLUULvWR6gYOq4pnKVngBFvKET4ZA9FQvB8PcNepYhCWtpnGzftYCwtXP5VNcst3yAc5VnSyK3aXEHZCQpVZAqZAybTeSuvxNfZBcvs7vOyULAKIRsdAdNpBjMZCdvddChT0RsFS3RCzpXvkGat8aglRQJyc3lwiIt9ZClFZBJ53QFNMUnOeboBLZBKySAoJ4bnGUlyUnCv6y1bgkF9ZCe8O0ZD'
    
    async with httpx.AsyncClient() as client:
        resp = await client.get(
            'https://graph.facebook.com/v20.0/me/accounts',
            params={'access_token': user_token}
        )
        data = resp.json()
        
        print('Available pages:')
        for p in data.get('data', []):
            print('  {}: {} (perms: {})'.format(p['name'], p['id'], p.get('perms', [])))

asyncio.run(get_pages())