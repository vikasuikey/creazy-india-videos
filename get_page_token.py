import asyncio
import httpx

async def get_page_token():
    user_token = 'EAAU2S5ivMNUBS8L7SXDA33JVf5XYTfidkrqi7ZCWJLeL2CqmlE9yMkpVtLRpMtZA7liKj1XiiHwvQAg9ThtBSdopsRDadYlqt8TZA9nJ0F1mPApM8mL88APCDR7fRLGMXhISdslg7dr5XTVChkTtIJY15dGXHZCeg3g8IOVjHHnLGE0AlaUuvDJwpDYylxARo9q3MQJxPW83aJRLcdPad3ZBzLD4ZB6Qqkj6loNYRITSGpZC8XM2Xwl'
    page_id = '1054985644367720'
    
    async with httpx.AsyncClient() as client:
        # Get pages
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
        print('Available pages:')
        for p in data.get('data', []):
            print('  {}: {}'.format(p['name'], p['id']))

asyncio.run(get_page_token())