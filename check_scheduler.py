#!/usr/bin/env python3
"""
Check GitHub repo and scheduler state
"""
import os
import requests
import json
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

GITHUB_USERNAME = "vikasuikey"
REPO_NAME = "creazy-india-videos"
STATE_FILE = Path(r"D:\Claude\facebook\Creazy India\scheduler_state.json")

headers = {
    "Authorization": f"token {os.getenv('GITHUB_TOKEN')}",
    "Accept": "application/vnd.github.v3+json",
}

# Check repo
print("="*60)
print("GITHUB REPO CHECK")
print("="*60)

url = f"https://api.github.com/repos/{GITHUB_USERNAME}/{REPO_NAME}"
resp = requests.get(url, headers=headers)
if resp.status_code == 200:
    data = resp.json()
    print(f"✅ Repo exists: {data['full_name']}")
    print(f"   Description: {data.get('description')}")
    print(f"   Public: {not data['private']}")
    print(f"   Created: {data['created_at']}")
    print(f"   Updated: {data['updated_at']}")
else:
    print(f"❌ Repo not found: {resp.status_code}")

# Check contents
print("\n📁 Repo Contents:")
url = f"https://api.github.com/repos/{GITHUB_USERNAME}/{REPO_NAME}/contents"
resp = requests.get(url, headers=headers)
if resp.status_code == 200:
    files = resp.json()
    for f in files:
        size_kb = f['size'] / 1024
        print(f"   📹 {f['name']} ({size_kb:.1f} KB)")
        print(f"      URL: {f['download_url']}")
else:
    print(f"   Failed: {resp.status_code}")

# Check scheduler state
print("\n" + "="*60)
print("SCHEDULER STATE")
print("="*60)

if STATE_FILE.exists():
    with open(STATE_FILE) as f:
        state = json.load(f)
    print(json.dumps(state, indent=2))
else:
    print("❌ No scheduler_state.json found (scheduler hasn't run first post yet)")

# Generate URLs
print("\n" + "="*60)
print("jsDELIVR URLS")
print("="*60)
for f in files if resp.status_code == 200 else []:
    url = f"https://cdn.jsdelivr.net/gh/{GITHUB_USERNAME}/{REPO_NAME}/{f['name']}"
    print(f"   {f['name']}: {url}")

print("\n" + "="*60)
print("NEXT SCHEDULED POST")
print("="*60)
if STATE_FILE.exists():
    state = json.loads(STATE_FILE.read_text())
    next_idx = state.get("next_index", 0)
    if 'files' in locals():
        video_files = [f for f in files if f['name'].endswith('.mp4')]
        if video_files:
            next_video = video_files[next_idx % len(video_files)]
            print(f"   Next: {next_video['name']} (index {next_idx})")
else:
    print("   First post will be: Taegan_Hyland_1938214.mp4 (index 0)")

print("\n⏰ Scheduler runs daily at 7:15 AM IST")