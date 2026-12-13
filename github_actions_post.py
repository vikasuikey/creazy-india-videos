#!/usr/bin/env python3
"""
GitHub Actions entrypoint - Schedules ONE video for the NEXT scheduled slot.
Uses Meta native scheduling (published=false + scheduled_publish_time).
"""
import os
import sys
import asyncio
import json
import re
import requests
from pathlib import Path
from datetime import datetime, timedelta, timezone

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))

from src.models.schemas import Config
from src.api.graph import GraphClient

# ============================================================
# CONFIGURATION
# ============================================================
GITHUB_USERNAME = "vikasuikey"
REPO_NAME = "creazy-india-videos"
STATE_FILE = Path("scheduler_state.json")

# Schedule times (IST)
SCHEDULE_TIMES = ["07:15", "19:15"]  # 7:15 AM & 7:15 PM IST

CAPTION_TEMPLATE = """{filename}
Amazing content! 💪
#CreazyIndia #Fitness #Reels #Viral #Workout"""


def clean_filename(filename):
    """Remove numeric suffixes like _1938214 from filename but keep identifier"""
    cleaned = filename.replace('.mp4', '')
    cleaned = re.sub(r'_(\d{6,8})$', r' \1', cleaned)
    cleaned = cleaned.replace('_', ' ')
    return cleaned.strip()


def load_state():
    if STATE_FILE.exists():
        return json.loads(STATE_FILE.read_text())
    return {"next_index": 0, "posted": []}


def save_state(state):
    STATE_FILE.write_text(json.dumps(state, indent=2))


def get_video_list_from_github():
    url = f"https://api.github.com/repos/{GITHUB_USERNAME}/{REPO_NAME}/contents"
    headers = {"Accept": "application/vnd.github.v3+json"}
    token = os.getenv('GITHUB_TOKEN')
    if token:
        headers["Authorization"] = f"token {token}"
    
    resp = requests.get(url, headers=headers)
    if resp.status_code != 200:
        raise Exception(f"Failed to fetch repo contents: {resp.status_code} - {resp.text}")
    
    files = resp.json()
    video_files = [f for f in files if f['name'].endswith('.mp4')]
    video_files.sort(key=lambda x: x['name'])
    return video_files


def get_video_urls(video_files):
    return {v['name']: f"https://cdn.jsdelivr.net/gh/{GITHUB_USERNAME}/{REPO_NAME}/{v['name']}" for v in video_files}


def get_next_schedule_time_utc():
    """Get the next scheduled time in UTC (for Meta API)"""
    # Current time in IST
    ist = timezone(timedelta(hours=5, minutes=30))
    now_ist = datetime.now(ist)
    
    # Find next schedule slot
    next_slot = None
    for time_str in SCHEDULE_TIMES:
        hour, minute = map(int, time_str.split(':'))
        slot_ist = now_ist.replace(hour=hour, minute=minute, second=0, microsecond=0)
        if slot_ist > now_ist:
            next_slot = slot_ist
            break
    
    # If no slot today, use first slot tomorrow
    if next_slot is None:
        hour, minute = map(int, SCHEDULE_TIMES[0].split(':'))
        next_slot = (now_ist + timedelta(days=1)).replace(hour=hour, minute=minute, second=0, microsecond=0)
    
    # Convert to UTC for Meta API
    next_slot_utc = next_slot.astimezone(timezone.utc)
    return int(next_slot_utc.timestamp())


async def schedule_instagram_reel(client, config, video_url, caption, schedule_unix):
    """Schedule Instagram Reel for future time"""
    try:
        # Create container with published=false and scheduled_publish_time
        endpoint = f"{config.ig_user_id}/media"
        params = {
            "media_type": "REELS",
            "video_url": video_url,
            "caption": caption,
            "published": "false",
            "scheduled_publish_time": str(schedule_unix)
        }
        data = await client._request("POST", endpoint, params=params)
        container_id = data.get('id')
        print(f"✅ Instagram Reel scheduled: {container_id} for {datetime.fromtimestamp(schedule_unix).strftime('%Y-%m-%d %H:%M:%S UTC')}")
        return container_id
    except Exception as e:
        print(f"❌ Instagram scheduling failed: {e}")
        return None


async def schedule_facebook_reel(client, config, video_url, caption, schedule_unix):
    """Schedule Facebook Reel for future time"""
    try:
        # For Facebook, we use video_reels endpoint with published=false
        endpoint = f"{config.page_id}/video_reels"
        params = {
            "upload_phase": "start",
            "video_url": video_url,
            "published": "false",
            "scheduled_publish_time": str(schedule_unix)
        }
        data = await client._request("POST", endpoint, params=params)
        video_id = data.get('video_id')
        
        if video_id:
            # Finish upload with scheduled time
            params = {
                "upload_phase": "finish",
                "video_id": video_id,
                "description": caption,
                "published": "false",
                "scheduled_publish_time": str(schedule_unix)
            }
            data = await client._request("POST", endpoint, params=params)
            fb_id = data.get('video_id') or data.get('id')
            print(f"✅ Facebook Reel scheduled: {fb_id} for {datetime.fromtimestamp(schedule_unix).strftime('%Y-%m-%d %H:%M:%S UTC')}")
            return fb_id
    except Exception as e:
        print(f"❌ Facebook Reel scheduling failed: {e}")
    
    # Fallback: Schedule regular Facebook Video
    try:
        endpoint = f"{config.page_id}/videos"
        params = {
            "file_url": video_url,
            "description": caption,
            "published": "false",
            "scheduled_publish_time": str(schedule_unix)
        }
        data = await client._request("POST", endpoint, params=params)
        fb_id = data.get('id')
        print(f"✅ Facebook Video scheduled (fallback): {fb_id} for {datetime.fromtimestamp(schedule_unix).strftime('%Y-%m-%d %H:%M:%S UTC')}")
        return fb_id
    except Exception as e2:
        print(f"❌ Facebook Video scheduling also failed: {e2}")
        return None


async def main():
    print("=" * 60)
    print(f"📅 SCHEDULE POST - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 60)

    # Load state
    state = load_state()

    # Get video files from GitHub repo
    video_files = get_video_list_from_github()
    if not video_files:
        print(f"❌ No .mp4 files found in GitHub repo")
        return 1

    video_urls = get_video_urls(video_files)

    # Get next video
    next_idx = state.get("next_index", 0)
    if next_idx >= len(video_files):
        print("✅ All videos posted! Restarting from beginning...")
        next_idx = 0
        state["posted"] = []

    video = video_files[next_idx]
    video_url = video_urls[video['name']]
    clean_name = clean_filename(video['name'])
    caption = CAPTION_TEMPLATE.format(filename=clean_name)

    # Get next schedule time (UTC unix timestamp)
    schedule_unix = get_next_schedule_time_utc()
    schedule_dt = datetime.fromtimestamp(schedule_unix, tz=timezone.utc)
    print(f"📹 Scheduling: {video['name']} ({next_idx + 1}/{len(video_files)})")
    print(f"🔗 URL: {video_url}")
    print(f"⏰ Scheduled for: {schedule_dt.strftime('%Y-%m-%d %H:%M:%S UTC')} ({schedule_dt.astimezone(timezone(timedelta(hours=5, minutes=30))).strftime('%Y-%m-%d %H:%M:%S IST')})")

    # Initialize client
    config = Config()
    client = GraphClient(config)

    # Schedule on both platforms
    ig_id = await schedule_instagram_reel(client, config, video_url, caption, schedule_unix)
    fb_id = await schedule_facebook_reel(client, config, video_url, caption, schedule_unix)

    await client.close()

    # Update state
    state["next_index"] = next_idx + 1
    state["posted"].append({
        "video": video['name'],
        "scheduled_for": datetime.fromtimestamp(schedule_unix, tz=timezone.utc).isoformat(),
        "instagram": ig_id,
        "facebook": fb_id
    })
    save_state(state)

    print(f"✅ State updated. Next video index: {state['next_index']}")
    return 0


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)