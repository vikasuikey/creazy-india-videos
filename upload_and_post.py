#!/usr/bin/env python3
"""
Complete workflow: Upload videos to GitHub + Post to Creazy India (FB + Instagram)

PREREQUISITES:
1. Git installed (https://git-scm.com/)
2. GitHub account
3. Personal Access Token with 'repo' scope (https://github.com/settings/tokens)

USAGE:
1. Set your GitHub token: $env:GITHUB_TOKEN='ghp_xxxxxxxxxxxx'
2. Run: python upload_and_post.py
"""
import os
import sys
import asyncio
import subprocess
import shutil
from pathlib import Path

# ============================================================
# CONFIGURATION - EDIT THESE
# ============================================================
GITHUB_USERNAME = "vikasuikey"  # <-- YOUR GITHUB USERNAME
REPO_NAME = "creazy-india-videos"
VIDEO_SOURCE_DIR = r"D:\Claude\link\Taegan_Hyland\videos"
LOCAL_REPO_DIR = r"D:\Claude\github-repos\creazy-india-videos"  # temp clone location

# Post settings
CAPTION_TEMPLATE = """{filename}

Amazing content! 💪

#CreazyIndia #Fitness #Reels #Viral #Workout"""

# ============================================================

def run_cmd(cmd, cwd=None, check=True):
    """Run command and return result"""
    print(f"  $ {cmd}")
    result = subprocess.run(cmd, shell=True, cwd=cwd, capture_output=True, text=True)
    if result.stdout:
        print(f"  {result.stdout.strip()}")
    if result.stderr and check:
        print(f"  ⚠️ {result.stderr.strip()}")
    if check and result.returncode != 0:
        raise Exception(f"Command failed: {cmd}\n{result.stderr}")
    return result

def setup_github_repo():
    """Create/clone repo and upload videos"""
    token = os.getenv('GITHUB_TOKEN')
    if not token:
        print("❌ GITHUB_TOKEN not set!")
        print("   Get token: https://github.com/settings/tokens (scope: repo)")
        print("   Set: $env:GITHUB_TOKEN='ghp_xxxxxxxxxxxx'")
        return False
    
    repo_url = f"https://{token}@github.com/{GITHUB_USERNAME}/{REPO_NAME}.git"
    
    # Remove existing local repo
    if Path(LOCAL_REPO_DIR).exists():
        print(f"🗑️ Removing existing repo at {LOCAL_REPO_DIR}")
        shutil.rmtree(LOCAL_REPO_DIR)
    
    # Clone or create repo
    print(f"📥 Cloning/Creating repo: {REPO_NAME}")
    try:
        run_cmd(f"git clone {repo_url} {LOCAL_REPO_DIR}")
    except:
        print("   Repo doesn't exist, creating...")
        # Create local repo
        Path(LOCAL_REPO_DIR).mkdir(parents=True, exist_ok=True)
        run_cmd("git init", cwd=LOCAL_REPO_DIR)
        run_cmd(f"git remote add origin {repo_url}", cwd=LOCAL_REPO_DIR)
        
        # Create initial commit
        readme = Path(LOCAL_REPO_DIR) / "README.md"
        readme.write_text(f"# {REPO_NAME}\n\nVideos for Creazy India posts\n")
        run_cmd("git add .", cwd=LOCAL_REPO_DIR)
        run_cmd('git commit -m "Initial commit"', cwd=LOCAL_REPO_DIR)
        run_cmd("git branch -M main", cwd=LOCAL_REPO_DIR)
        run_cmd("git push -u origin main", cwd=LOCAL_REPO_DIR)
    
    # Copy videos
    print(f"📁 Copying videos from {VIDEO_SOURCE_DIR}")
    video_files = list(Path(VIDEO_SOURCE_DIR).glob("*.mp4"))
    if not video_files:
        print("❌ No .mp4 files found!")
        return False
    
    for video in video_files:
        dest = Path(LOCAL_REPO_DIR) / video.name
        shutil.copy2(video, dest)
        print(f"   Copied: {video.name}")
    
    # Commit and push
    print("📤 Committing and pushing videos...")
    run_cmd("git add .", cwd=LOCAL_REPO_DIR)
    run_cmd('git commit -m "Add videos for Creazy India posts"', cwd=LOCAL_REPO_DIR)
    run_cmd("git push origin main", cwd=LOCAL_REPO_DIR)
    
    print("✅ Videos uploaded to GitHub!")
    return True

def generate_jsdelivr_urls():
    """Generate jsDelivr URLs for all videos"""
    video_files = list(Path(VIDEO_SOURCE_DIR).glob("*.mp4"))
    urls = {}
    for video in video_files:
        urls[video.name] = f"https://cdn.jsdelivr.net/gh/{GITHUB_USERNAME}/{REPO_NAME}/{video.name}"
    return urls

async def post_to_creazy_india(video_urls):
    """Post videos to Creazy India Facebook & Instagram"""
    sys.path.insert(0, r"D:\Claude\facebook\Creazy India")
    
    from src.models.schemas import Config
    from src.api.graph import GraphClient
    
    config = Config()
    client = GraphClient(config)
    
    results = {}
    
    for filename, video_url in video_urls.items():
        print(f"\n{'='*60}")
        print(f"POSTING: {filename}")
        print(f"{'='*60}")
        print(f"URL: {video_url}")
        
        caption = CAPTION_TEMPLATE.format(filename=filename.replace('.mp4', '').replace('_', ' '))
        
        # Instagram Reel
        print("1. Instagram Reel...")
        ig_id = None
        try:
            endpoint = f"{config.ig_user_id}/media"
            params = {"media_type": "REELS", "video_url": video_url, "caption": caption}
            data = await client._request("POST", endpoint, params=params)
            container_id = data.get('id')
            print(f"   Container: {container_id}")
            
            # Wait for processing
            for i in range(30):
                await asyncio.sleep(5)
                status_data = await client._request("GET", container_id, params={"fields": "status_code"})
                status = status_data.get('status_code')
                print(f"   Status: {status}")
                if status == "FINISHED":
                    break
                elif status in ["ERROR", "EXPIRED"]:
                    raise Exception(f"Container failed: {status}")
            
            endpoint = f"{config.ig_user_id}/media_publish"
            data = await client._request("POST", endpoint, json_data={"creation_id": container_id})
            ig_id = data.get('id')
            print(f"   ✅ Published: https://instagram.com/p/{ig_id}")
        except Exception as e:
            print(f"   ❌ Instagram failed: {e}")
        
        # Facebook Reel
        print("2. Facebook Reel...")
        fb_id = None
        try:
            endpoint = f"{config.page_id}/video_reels"
            params = {"upload_phase": "start", "video_url": video_url}
            data = await client._request("POST", endpoint, params=params)
            video_id = data.get('video_id')
            print(f"   Upload started: {video_id}")
            
            params = {"upload_phase": "finish", "video_id": video_id, "description": caption}
            data = await client._request("POST", endpoint, params=params)
            fb_id = data.get('video_id') or data.get('id')
            print(f"   ✅ Published: https://facebook.com/{fb_id}")
        except Exception as e:
            print(f"   ❌ Facebook Reel failed: {e}")
            # Fallback: Regular video
            try:
                print("   🔄 Trying regular Facebook Video...")
                endpoint = f"{config.page_id}/videos"
                params = {"file_url": video_url, "description": caption}
                data = await client._request("POST", endpoint, params=params)
                fb_id = data.get('id')
                print(f"   ✅ Published: https://facebook.com/{fb_id}")
            except Exception as e2:
                print(f"   ❌ Facebook Video also failed: {e2}")
        
        results[filename] = {"instagram": ig_id, "facebook": fb_id, "url": video_url}
    
    await client.close()
    return results

def print_summary(results):
    """Print final summary"""
    print(f"\n{'='*60}")
    print("FINAL SUMMARY")
    print(f"{'='*60}")
    
    for filename, result in results.items():
        print(f"\n📹 {filename}")
        print(f"   URL: {result['url']}")
        if result['instagram']:
            print(f"   ✅ Instagram: https://instagram.com/p/{result['instagram']}")
        else:
            print(f"   ❌ Instagram: Failed")
        if result['facebook']:
            print(f"   ✅ Facebook: https://facebook.com/{result['facebook']}")
        else:
            print(f"   ❌ Facebook: Failed")

async def main():
    print("="*60)
    print("UPLOAD TO GITHUB + POST TO CREAZY INDIA")
    print("="*60)
    
    # Check config
    if GITHUB_USERNAME == "YOUR_GITHUB_USERNAME":
        print("❌ EDIT THIS SCRIPT: Set GITHUB_USERNAME at top!")
        return
    
    # Step 1: Upload to GitHub
    print("\n📤 STEP 1: Upload videos to GitHub")
    if not setup_github_repo():
        return
    
    # Step 2: Generate URLs
    print("\n🔗 STEP 2: Generate jsDelivr URLs")
    video_urls = generate_jsdelivr_urls()
    for name, url in video_urls.items():
        print(f"   {name}: {url}")
    
    print("\n⏳ Waiting 10 seconds for CDN propagation...")
    await asyncio.sleep(10)
    
    # Step 3: Post to Creazy India
    print("\n📱 STEP 3: Post to Creazy India (FB + Instagram)")
    results = await post_to_creazy_india(video_urls)
    
    # Summary
    print_summary(results)
    
    print(f"\n{'='*60}")
    print("DONE!")
    print(f"{'='*60}")

if __name__ == "__main__":
    asyncio.run(main())