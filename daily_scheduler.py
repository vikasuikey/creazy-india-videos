#!/usr/bin/env python3
"""
Daily Video Scheduler for Creazy India
- Uploads all videos to GitHub once
- Schedules 1 video per day at specified time
- Posts to both Facebook Reels & Instagram Reels
"""
import os
import sys
import asyncio
import base64
import requests
from pathlib import Path
from datetime import datetime, timedelta, time
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger

# ============================================================
# CONFIGURATION
# ============================================================
GITHUB_USERNAME = "vikasuikey"
REPO_NAME = "creazy-india-videos"
VIDEO_SOURCE_DIR = r"D:\Claude\link\Taegan_Hyland\videos"

# Schedule: Daily at this time (24-hour format)
POST_TIME = "07:15"  # 7:15 AM IST

# Caption template
import re

def clean_filename(filename):
    """Remove numeric suffixes like _1938214 from filename but keep identifier"""
    # Remove .mp4 extension
    cleaned = filename.replace('.mp4', '')
    # Replace underscore before 6-8 digits with space (Taegan_Hyland_1938214 -> Taegan Hyland 1938214)
    cleaned = re.sub(r'_(\d{6,8})$', r' \1', cleaned)
    # Replace remaining underscores with spaces
    cleaned = cleaned.replace('_', ' ')
    return cleaned.strip()

CAPTION_TEMPLATE = """{filename}

Amazing content! 💪

#CreazyIndia #Fitness #Reels #Viral #Workout"""

GITHUB_API = "https://api.github.com"
STATE_FILE = Path(r"D:\Claude\facebook\Creazy India\scheduler_state.json")

# ============================================================

def get_github_headers():
    token = os.getenv('GITHUB_TOKEN')
    if not token:
        raise Exception("GITHUB_TOKEN not set!")
    return {
        "Authorization": f"token {token}",
        "Accept": "application/vnd.github.v3+json",
    }

def ensure_repo_and_upload():
    """Upload all videos to GitHub if not already done"""
    print("📦 Checking GitHub repo...")
    
    # Check repo exists
    url = f"{GITHUB_API}/repos/{GITHUB_USERNAME}/{REPO_NAME}"
    resp = requests.get(url, headers=get_github_headers())
    if resp.status_code == 404:
        print("   Creating repo...")
        data = {"name": REPO_NAME, "description": "Videos for Creazy India", "private": False, "auto_init": True}
        resp = requests.post(f"{GITHUB_API}/user/repos", headers=get_github_headers(), json=data)
        if resp.status_code not in (201, 200):
            raise Exception(f"Failed to create repo: {resp.text}")
        print("   ✅ Repo created")
    else:
        print("   ✅ Repo exists")
    
    # Upload videos
    print("📤 Uploading videos...")
    video_files = list(Path(VIDEO_SOURCE_DIR).glob("*.mp4"))
    if not video_files:
        raise Exception(f"No .mp4 files found in {VIDEO_SOURCE_DIR}")
    
    uploaded = 0
    for video in video_files:
        repo_path = video.name
        # Check if already uploaded
        check_url = f"{GITHUB_API}/repos/{GITHUB_USERNAME}/{REPO_NAME}/contents/{repo_path}"
        check = requests.get(check_url, headers=get_github_headers())
        if check.status_code == 200:
            print(f"   ✅ Already uploaded: {repo_path}")
            continue
        
        # Upload
        content = Path(video).read_bytes()
        encoded = base64.b64encode(content).decode('utf-8')
        data = {"message": f"Add {video.name}", "content": encoded, "branch": "main"}
        resp = requests.put(check_url, headers=get_github_headers(), json=data)
        if resp.status_code in (201, 200):
            print(f"   ✅ Uploaded: {repo_path}")
            uploaded += 1
        else:
            raise Exception(f"Failed to upload {repo_path}: {resp.text}")
    
    print(f"✅ Upload complete: {uploaded} new, {len(video_files) - uploaded} existing")
    return video_files

def load_state():
    """Load scheduler state (which video index to post next)"""
    if STATE_FILE.exists():
        import json
        return json.loads(STATE_FILE.read_text())
    return {"next_index": 0, "posted": []}

def save_state(state):
    import json
    STATE_FILE.write_text(json.dumps(state, indent=2))

def get_video_urls(video_files):
    """Generate jsDelivr URLs"""
    return {v.name: f"https://cdn.jsdelivr.net/gh/{GITHUB_USERNAME}/{REPO_NAME}/{v.name}" for v in video_files}

async def post_single_video(video_url, caption):
    """Post one video to both platforms"""
    sys.path.insert(0, r"D:\Claude\facebook\Creazy India")
    from src.models.schemas import Config
    from src.api.graph import GraphClient
    
    config = Config()
    client = GraphClient(config)
    
    results = {"instagram": None, "facebook": None}
    
    # Instagram Reel
    try:
        endpoint = f"{config.ig_user_id}/media"
        params = {"media_type": "REELS", "video_url": video_url, "caption": caption}
        data = await client._request("POST", endpoint, params=params)
        container_id = data.get('id')
        
        for i in range(30):
            await asyncio.sleep(5)
            status_data = await client._request("GET", container_id, params={"fields": "status_code"})
            status = status_data.get('status_code')
            if status == "FINISHED":
                break
            elif status in ["ERROR", "EXPIRED"]:
                raise Exception(f"Container failed: {status}")
        
        endpoint = f"{config.ig_user_id}/media_publish"
        data = await client._request("POST", endpoint, json_data={"creation_id": container_id})
        results["instagram"] = data.get('id')
    except Exception as e:
        print(f"   ❌ Instagram failed: {e}")
    
    # Facebook Reel
    try:
        endpoint = f"{config.page_id}/video_reels"
        params = {"upload_phase": "start", "video_url": video_url}
        data = await client._request("POST", endpoint, params=params)
        video_id = data.get('video_id')
        
        params = {"upload_phase": "finish", "video_id": video_id, "description": caption}
        data = await client._request("POST", endpoint, params=params)
        results["facebook"] = data.get('video_id') or data.get('id')
    except Exception as e:
        print(f"   ❌ Facebook Reel failed: {e}")
        # Fallback
        try:
            endpoint = f"{config.page_id}/videos"
            params = {"file_url": video_url, "description": caption}
            data = await client._request("POST", endpoint, params=params)
            results["facebook"] = data.get('id')
        except Exception as e2:
            print(f"   ❌ Facebook Video also failed: {e2}")
    
    await client.close()
    return results

async def daily_post_job():
    """Job that runs daily - posts next video"""
    print(f"\n{'='*60}")
    print(f"📅 DAILY POST - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"{'='*60}")
    
    state = load_state()
    video_files = list(Path(VIDEO_SOURCE_DIR).glob("*.mp4"))
    video_urls = get_video_urls(video_files)
    
    # Get next video
    next_idx = state.get("next_index", 0)
    if next_idx >= len(video_files):
        print("✅ All videos posted! Restarting from beginning...")
        next_idx = 0
        state["posted"] = []
    
    video = video_files[next_idx]
    video_url = video_urls[video.name]
    clean_name = clean_filename(video.name)
    caption = CAPTION_TEMPLATE.format(filename=clean_name)
    
    print(f"📹 Posting: {video.name} ({next_idx + 1}/{len(video_files)})")
    print(f"🔗 URL: {video_url}")
    
    results = await post_single_video(video_url, caption)
    
    # Update state
    state["next_index"] = next_idx + 1
    state["posted"].append({
        "video": video.name,
        "date": datetime.now().isoformat(),
        "instagram": results["instagram"],
        "facebook": results["facebook"]
    })
    save_state(state)
    
    # Print results
    if results["instagram"]:
        print(f"   ✅ Instagram: https://instagram.com/p/{results['instagram']}")
    if results["facebook"]:
        print(f"   ✅ Facebook: https://facebook.com/{results['facebook']}")
    
    print(f"✅ Next video scheduled for tomorrow")

def run_scheduler():
    """Run the daily scheduler"""
    print("="*60)
    print("DAILY VIDEO SCHEDULER - CREAZY INDIA")
    print("="*60)
    print(f"Post time: {POST_TIME} daily")
    print(f"Videos: {len(list(Path(VIDEO_SOURCE_DIR).glob('*.mp4')))} videos")
    print(f"State file: {STATE_FILE}")
    print()
    
    # Initial setup
    video_files = ensure_repo_and_upload()
    print("\n⏳ Waiting 15s for CDN...")
    asyncio.run(asyncio.sleep(15))
    
    # Setup scheduler
    scheduler = AsyncIOScheduler(timezone="Asia/Kolkata")
    hour, minute = map(int, POST_TIME.split(":"))
    
    scheduler.add_job(
        daily_post_job,
        CronTrigger(hour=hour, minute=minute, timezone="Asia/Kolkata"),
        id="daily_post",
        replace_existing=True
    )
    
    # Run in async context
    async def run_forever():
        scheduler.start()
        print(f"\n⏰ Scheduler started! Will post daily at {POST_TIME} IST")
        print("   Press Ctrl+C to stop")
        try:
            while True:
                await asyncio.sleep(3600)  # Sleep 1 hour at a time
        except KeyboardInterrupt:
            print("\n🛑 Scheduler stopped")
            scheduler.shutdown()
    
    asyncio.run(run_forever())

if __name__ == "__main__":
    run_scheduler()