import json
from datetime import datetime

with open(r'C:\Users\vikas.uikey\Downloads\facebook\meta-social-toolkit\data\scheduled_jobs.json', 'r') as f:
    data = json.load(f)

now = datetime.utcnow()
upcoming = []
for job in data:
    next_run = datetime.fromisoformat(job['next_run'].replace('Z', ''))
    if next_run > now:
        upcoming.append((next_run, job))

upcoming.sort(key=lambda x: x[0])

# Find video posts
video_posts = []
for next_run, job in upcoming:
    media_path = job['post_request']['media_paths'][0]
    is_video = any(ext in media_path.lower() for ext in ['.mp4', '.mov', '.avi', '.mkv'])
    if is_video:
        video_posts.append((next_run, job))

print('Next 10 upcoming VIDEO posts:')
for i, (next_run, job) in enumerate(video_posts[:10]):
    media_path = job['post_request']['media_paths'][0]
    is_reel = job['post_request'].get('is_reel', False)
    platforms = ', '.join(job['post_request']['platforms'])
    filename = media_path.split('\\')[-1]
    print(f'  {i+1}. {next_run.strftime("%Y-%m-%d %H:%M")} - VIDEO (Reel: {is_reel}) - {platforms} - {filename}')

print(f'\nTotal upcoming video posts: {len(video_posts)}')
print(f'Total upcoming posts: {len(upcoming)}')