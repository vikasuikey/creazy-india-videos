#!/usr/bin/env python3
"""
GitHub Actions entrypoint - Runs ONE daily post and exits.
Designed for scheduled GitHub Actions workflow.
Gets video list from GitHub repo (works on Linux runners).
"""
import os
import sys
import asyncio
import json
import re
import requests
from pathlib import Path
from datetime import datetime

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))

from src.models.schemas import Config
from src.api.graph import GraphClient

# ============================================================
# CONFIGURATION
# ============================================================
GITHUB_USERNAME = "vikasuikey"
REPO_NAME = "creazy-india-videos"
STATE_FILE = Path("scheduler_state.json")  # Relative to repo root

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
    """Load scheduler state (which video index to post next)"""
    if STATE_FILE.exists():
        return json.loads(STATE_FILE.read_text())
    return {"next_index": 0, "posted": []}


def save_state(state):
    STATE_FILE.write_text(json.dumps(state, indent=2))


def get_video_list_from_github():
    """Fetch list of video files from GitHub repo contents API"""
    url = f"https://api.github.com/repos/{GITHUB_USERNAME}/{REPO_NAME}/contents"
    headers = {"Accept": "application/vnd.github.v3+json"}
    token = os.getenv('GITHUB_TOKEN')
    if token:
        headers["Authorization"] = f"token {token}"
    
    resp = requests.get(url, headers=headers)
    if resp.status_code != 200:
        raise Exception(f"Failed to fetch repo contents: {resp.status_code} - {resp.text}")
    
    files = resp.json()
    # Filter for .mp4 files
    video_files = [f for f in files if f['name'].endswith('.mp4')]
    # Sort by name for consistent ordering
    video_files.sort(key=lambda x: x['name'])
    return video_files


def get_video_urls(video_files):
    """Generate jsDelivr URLs"""
    return {v['name']: f"https://cdn.jsdelivr.net/gh/{GITHUB_USERNAME}/{REPO_NAME}/{v['name']}" for v in video_files}


async def post_single_video(video_url, caption):
    """Post one video to both platforms"""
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
        print(f"✅ Instagram: {results['instagram']}")
    except Exception as e:
        print(f"❌ Instagram failed: {e}")

    # Facebook Reel
    try:
        endpoint = f"{config.page_id}/video_reels"
        params = {"upload_phase": "start", "video_url": video_url}
        data = await client._request("POST", endpoint, params=params)
        video_id = data.get('video_id')

        params = {"upload_phase": "finish", "video_id": video_id, "description": caption}
        data = await client._request("POST", endpoint, params=params)
        results["facebook"] = data.get('video_id') or data.get('id')
        print(f"✅ Facebook: {results['facebook']}")
    except Exception as e:
        print(f"❌ Facebook Reel failed: {e}")
        # Fallback
        try:
            endpoint = f"{config.page_id}/videos"
            params = {"file_url": video_url, "description": caption}
            data = await client._request("POST", endpoint, params=params)
            results["facebook"] = data.get('id')
            print(f"✅ Facebook Video fallback: {results['facebook']}")
        except Exception as e2:
            print(f"❌ Facebook Video also failed: {e2}")

    await client.close()
    return results


async def main():
    print("=" * 60)
    print(f"📅 DAILY POST - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 60)

    # Load state
    state = load_state()

    # Get video files from GitHub repo (works on any runner)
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

    print(f"📹 Posting: {video['name']} ({next_idx + 1}/{len(video_files)})")
    print(f"🔗 URL: {video_url}")

    # Post to both platforms
    results = await post_single_video(video_url, caption)

    # Update state
    state["next_index"] = next_idx + 1
    state["posted"].append({
        "video": video['name'],
        "date": datetime.now().isoformat(),
        "instagram": results["instagram"],
        "facebook": results["facebook"]
    })
    save_state(state)

    print(f"✅ State updated. Next video index: {state['next_index']}")
    return 0


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)