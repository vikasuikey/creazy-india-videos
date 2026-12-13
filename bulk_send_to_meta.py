#!/usr/bin/env python3
"""
Bulk Send Scheduled Posts to Meta's Native Scheduler
=====================================================
Reads local scheduled_jobs.json and sends each post to Meta via Graph API.
Meta stores them and publishes automatically at scheduled_publish_time.

Run in batches to avoid rate limits.
"""

import asyncio
import json
import sys
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Any

sys.path.insert(0, str(Path(__file__).parent))

from src.models.schemas import Config, PostRequest, Platform, MediaType
from src.api.graph import GraphClient


async def send_batch_to_meta(client: GraphClient, jobs: List[Dict], batch_num: int, total_batches: int):
    """Send a batch of jobs to Meta."""
    print(f"\n{'='*60}")
    print(f"BATCH {batch_num}/{total_batches} - {len(jobs)} posts")
    print(f"{'='*60}")
    
    success = 0
    failed = 0
    skipped = 0
    
    for i, job in enumerate(jobs, 1):
        job_id = job['id']
        post_request_data = job['post_request']
        scheduled_time_str = job.get('scheduled_time') or job.get('next_run')
        
        if not scheduled_time_str:
            print(f"  [{i}/{len(jobs)}] {job_id}: SKIPPED - No scheduled_time")
            skipped += 1
            continue
        
        try:
            scheduled_time = datetime.fromisoformat(scheduled_time_str.replace('Z', ''))
            
            # Skip if already past (missed)
            if scheduled_time < datetime.utcnow():
                print(f"  [{i}/{len(jobs)}] {job_id}: SKIPPED - Past due ({scheduled_time_str})")
                skipped += 1
                continue
            
            # Create PostRequest
            post_request = PostRequest(**post_request_data)
            
            # Send to Meta with scheduled_publish_time
            results = await client.publish_post(post_request)
            
            for r in results:
                if r.status.value in ['scheduled', 'published']:
                    print(f"  [{i}/{len(jobs)}] ✅ {job_id} → {r.platform.value}: {r.id} ({r.status.value})")
                    success += 1
                else:
                    print(f"  [{i}/{len(jobs)}] ❌ {job_id} → {r.platform.value}: {r.error}")
                    failed += 1
                    
        except Exception as e:
            print(f"  [{i}/{len(jobs)}] ❌ {job_id}: {e}")
            failed += 1
        
        # Small delay between posts to avoid rate limits
        await asyncio.sleep(0.5)
    
    print(f"\nBatch {batch_num} Summary: ✅ {success} | ❌ {failed} | ⏭️ {skipped}")
    return success, failed, skipped


async def main():
    # Config
    BATCH_SIZE = 50  # Posts per batch
    DELAY_BETWEEN_BATCHES = 30  # Seconds
    
    print("=" * 60)
    print("BULK SEND TO META NATIVE SCHEDULER")
    print("=" * 60)
    
    # Load scheduled jobs
    jobs_file = Path("data/scheduled_jobs.json")
    if not jobs_file.exists():
        print("❌ No scheduled_jobs.json found")
        return
    
    with open(jobs_file) as f:
        all_jobs = json.load(f)
    
    print(f"Loaded {len(all_jobs)} scheduled jobs")
    
    # Filter: only future posts, only one-time (not recurring)
    future_jobs = []
    for job in all_jobs:
        if job.get('recurrence'):
            print(f"Skipping recurring job: {job['id']}")
            continue
        scheduled_time_str = job.get('scheduled_time') or job.get('next_run')
        if scheduled_time_str:
            scheduled_time = datetime.fromisoformat(scheduled_time_str.replace('Z', ''))
            if scheduled_time > datetime.utcnow():
                future_jobs.append(job)
    
    print(f"Future one-time posts to send: {len(future_jobs)}")
    
    if not future_jobs:
        print("No future posts to send!")
        return
    
    # Split into batches
    batches = [future_jobs[i:i+BATCH_SIZE] for i in range(0, len(future_jobs), BATCH_SIZE)]
    print(f"Will send in {len(batches)} batches of {BATCH_SIZE}")
    
    # Auto-proceed (no interactive input needed)
    print("\nAuto-proceeding...")
    
    # Initialize client
    config = Config()
    client = GraphClient(config)
    
    total_success = 0
    total_failed = 0
    total_skipped = 0
    
    try:
        for batch_num, batch in enumerate(batches, 1):
            s, f, sk = await send_batch_to_meta(client, batch, batch_num, len(batches))
            total_success += s
            total_failed += f
            total_skipped += sk
            
            if batch_num < len(batches):
                print(f"\nWaiting {DELAY_BETWEEN_BATCHES}s before next batch...")
                await asyncio.sleep(DELAY_BETWEEN_BATCHES)
        
        print(f"\n{'='*60}")
        print("FINAL SUMMARY")
        print(f"{'='*60}")
        print(f"✅ Successfully sent: {total_success}")
        print(f"❌ Failed: {total_failed}")
        print(f"⏭️ Skipped (past due): {total_skipped}")
        print(f"📊 Total processed: {len(future_jobs)}")
        
        if total_failed == 0:
            print("\n🎉 ALL POSTS SENT TO META NATIVE SCHEDULER!")
            print("✅ No daemon needed for one-time posts")
            print("✅ Laptop can be OFF")
            print("✅ Meta handles publishing at exact times")
        
    finally:
        await client.close()


if __name__ == "__main__":
    asyncio.run(main())