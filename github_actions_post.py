#!/usr/bin/env python3
"""
GitHub Actions entrypoint - Schedules ONE video for the NEXT scheduled slot.
Hybrid approach:
- Facebook: Native scheduling at exact cron times (7:15 AM & 7:15 PM IST)
- Instagram: Post immediately at the scheduled time (since not whitelisted)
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

# Schedule times (IST) - MUST match cron schedule in workflow
SCHEDULE_TIMES_IST = ["07:15", "19:15"]  # 7:15 AM & 7:15 PM IST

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


def get_schedule_unix_for_this_run():
    """Determine which schedule slot this workflow run corresponds to.
    
    The workflow is triggered by cron at 7:15 AM and 7:15 PM IST.
    Since cron triggers AT the exact time, and this script runs within minutes,
    we determine the slot from the current time.
    
    For manual triggers, we pick the NEXT future slot.
    For cron triggers, the current time will be very close to the slot.
    """
    # Current time in UTC
    now_utc = datetime.now(timezone.utc)
    
    # Convert to IST
    ist = timezone(timedelta(hours=5, minutes=30))
    now_ist = now_utc.astimezone(ist)
    
    # Get today's date
    today = now_ist.date()
    
    # Parse schedule times
    schedule_slots = []
    for time_str in SCHEDULE_TIMES_IST:
        hour, minute = map(int, time_str.split(':'))
        slot_ist = datetime.combine(today, datetime.min.time().replace(hour=hour, minute=minute), tzinfo=ist)
        schedule_slots.append(slot_ist)
    
    # Add tomorrow's first slot (for after last slot today)
    tomorrow = today + timedelta(days=1)
    hour, minute = map(int, SCHEDULE_TIMES_IST[0].split(':'))
    schedule_slots.append(datetime.combine(tomorrow, datetime.min.time().replace(hour=hour, minute=minute), tzinfo=ist))
    
    # Find the NEXT slot that is >= now_ist (with 5 min buffer for cron startup)
    # We want the slot that this run should schedule for
    buffer = timedelta(minutes=5)
    target_slot = None
    
    for slot in schedule_slots:
        if slot >= now_ist - buffer:  # Next slot that hasn't passed (or just starting)
            target_slot = slot
            break
    
    if target_slot is None:
        # Shouldn't happen, but fallback to tomorrow's first slot
        hour, minute = map(int, SCHEDULE_TIMES_IST[0].split(':'))
        target_slot = datetime.combine(tomorrow, datetime.min.time().replace(hour=hour, minute=minute), tzinfo=ist)
    
    # Convert to UTC unix timestamp for Meta API
    target_utc = target_slot.astimezone(timezone.utc)
    return int(target_utc.timestamp()), target_slot


async def post_instagram_reel_now(client, config, video_url, caption):
    """Post Instagram Reel immediately"""
    try:
        endpoint = f"{config.ig_user_id}/media"
        params = {
            "media_type": "REELS",
            "video_url": video_url,
            "caption": caption,
        }
        data = await client._request("POST", endpoint, params=params)
        container_id = data.get('id')
        print(f"   Instagram container: {container_id}")

        for i in range(30):
            await asyncio.sleep(5)
            status_data = await client._request("GET", container_id, params={"fields": "status_code"})
            status = status_data.get('status_code')
            print(f"   Instagram status: {status}")
            if status == "FINISHED":
                break
            elif status in ["ERROR", "EXPIRED"]:
                raise Exception(f"Container failed: {status}")

        endpoint = f"{config.ig_user_id}/media_publish"
        data = await client._request("POST", endpoint, json_data={"creation_id": container_id})
        ig_id = data.get('id')
        print(f"✅ Instagram Reel posted NOW: {ig_id}")
        return ig_id
    except Exception as e:
        print(f"❌ Instagram failed: {e}")
        return None


async def schedule_facebook_reel(client, config, video_url, caption, schedule_unix):
    """Schedule Facebook Reel for specific future time"""
    try:
        endpoint = f"{config.page_id}/video_reels"
        params = {
            "upload_phase": "start",
            "video_url": video_url,
        }
        data = await client._request("POST", endpoint, params=params)
        video_id = data.get('video_id')
        
        if not video_id:
            raise Exception("No video_id returned")
        
        params = {
            "upload_phase": "finish",
            "video_id": video_id,
            "description": caption,
            "published": "false",
            "scheduled_publish_time": str(schedule_unix)
        }
        data = await client._request("POST", endpoint, params=params)
        fb_id = data.get('video_id') or data.get('id')
        
        if fb_id:
            schedule_dt = datetime.fromtimestamp(schedule_unix, tz=timezone.utc)
            ist = timezone(timedelta(hours=5, minutes=30))
            print(f"✅ Facebook Reel SCHEDULED: {fb_id} for {datetime.fromtimestamp(schedule_unix).strftime('%Y-%m-%d %H:%M:%S UTC')} ({schedule_dt.astimezone(ist).strftime('%Y-%m-%d %H:%M:%S IST')})")
            return fb_id
        else:
            raise Exception("No fb_id returned")
            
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
            schedule_dt = datetime.fromtimestamp(schedule_unix, tz=timezone.utc)
            ist = timezone(timedelta(hours=5, minutes=30))
            print(f"✅ Facebook Video scheduled (fallback): {fb_id} for {datetime.fromtimestamp(schedule_unix).strftime('%Y-%m-%d %H:%M:%S UTC')} ({schedule_dt.astimezone(timezone(timedelta(hours=5, minutes=30))).strftime('%Y-%m-%d %H:%M:%S IST')})")
            return fb_id
        except Exception as e2:
            print(f"❌ Facebook Video scheduling also failed: {e2}")
            return None


async def main():
    print("=" * 60)
    print(f"📅 HYBRID SCHEDULE/POST - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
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

    # Get the correct schedule time for THIS workflow run
    schedule_unix, schedule_ist = get_schedule_unix_for_this_run()
    
    print(f"📹 Processing: {video['name']} ({next_idx + 1}/{len(video_files)})")
    print(f"🔗 URL: {video_url}")
    print(f"⏰ Scheduled for: {schedule_ist.strftime('%Y-%m-%d %H:%M:%S IST')}")
    print(f"   (UTC timestamp: {schedule_unix})")

    # Initialize client
    config = Config()
    client = GraphClient(config)

    # 1. Facebook: SCHEDULE for exact cron time
    print(f"\n1. Facebook: Scheduling for {schedule_ist.strftime('%Y-%m-%d %H:%M:%S IST')}...")
    fb_id = await schedule_facebook_reel(client, config, video_url, caption, schedule_unix)

    # 2. Instagram: POST NOW (at scheduled time)
    print(f"\n2. Instagram: Posting NOW at {schedule_ist.strftime('%Y-%m-%d %H:%M:%S IST')}...")
    ig_id = await post_instagram_reel_now(client, config, video_url, caption)

    await client.close()

    # Update state
    state["next_index"] = next_idx + 1
    state["posted"].append({
        "video": video['name'],
        "scheduled_for": datetime.fromtimestamp(schedule_unix, tz=timezone.utc).isoformat(),
        "instagram": ig_id,
        "facebook": fb_id,
        "facebook_scheduled": fb_id is not None
    })
    save_state(state)

    print(f"\n✅ State updated. Next video index: {state['next_index']}")
    return 0


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)