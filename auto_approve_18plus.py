#!/usr/bin/env python3
"""
Auto-Approve All Mia Sand Content as 18+ and Schedule
=======================================================
This script:
1. Loads the existing review state (898 items already scanned)
2. Auto-approves ALL items with 18+ flag
3. Processes in batches (for progress monitoring)
4. Checks age restriction settings
5. Schedules on Facebook & Instagram
"""

import asyncio
import json
import sys
from datetime import datetime, timedelta
from pathlib import Path
from typing import List, Dict, Optional, Tuple
from dataclasses import dataclass, asdict

# Rich for beautiful CLI
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn, TaskProgressColumn, TimeRemainingColumn
from rich.prompt import Prompt, Confirm, IntPrompt

# Meta Social Toolkit
sys.path.insert(0, str(Path(__file__).parent))
from src.models.schemas import Config, Platform, PostRequest, MediaType, PostStatus
from src.api.graph import GraphClient, GraphAPIError
from src.scheduler.jobs import PostScheduler

console = Console()

# ============================================================================
# CONFIGURATION
# ============================================================================

IMAGES_DIR = Path(r"C:\Users\vikas.uikey\Downloads\link\Mia_Sand_images_ALL")
VIDEOS_DIR = Path(r"C:\Users\vikas.uikey\Downloads\link\Mia_Sand_videos_ALL")
THUMBNAIL_DIR = Path(__file__).parent / "data" / "thumbnails"
REVIEW_STATE_FILE = Path(__file__).parent / "data" / "review_state.json"

# Scheduling defaults
MIA_SAND_TAGS = [
    "biceps flex", "tight dress", "see-through", "quads through dress",
    "white", "biceps", "quads", "european", "fitness model", "flex",
    "scandinavian", "form fitting clothing", "dress", "danish", "quads through clothes"
]

DEFAULT_POST_TEXT = "Content by Mia Sand 💪\n\n" + " ".join([f"#{tag.replace(' ', '')}" for tag in MIA_SAND_TAGS]) + " #missmiafit #miasand"
DEFAULT_TIMEZONE = "Asia/Kolkata"
BATCH_SIZE = 20
POST_INTERVAL_MINUTES = 30  # Minutes between posts

# ============================================================================
# DATA MODELS (matching review_and_schedule.py)
# ============================================================================

@dataclass
class MediaItem:
    path: str
    filename: str
    media_type: str
    size_bytes: int
    thumbnail_path: Optional[str] = None
    width: Optional[int] = None
    height: Optional[int] = None
    duration: Optional[float] = None
    requires_18plus: bool = False
    approved: bool = False
    rejected: bool = False
    review_notes: str = ""
    scheduled: bool = False
    schedule_time: Optional[str] = None
    post_id: Optional[str] = None

    def to_dict(self):
        return asdict(self)
    
    @classmethod
    def from_dict(cls, data):
        return cls(**data)


@dataclass
class ReviewState:
    items: List[MediaItem]
    current_batch: int = 0
    batch_size: int = BATCH_SIZE
    total_approved: int = 0
    total_rejected: int = 0
    last_updated: str = ""
    
    def to_dict(self):
        return {
            "items": [item.to_dict() for item in self.items],
            "current_batch": self.current_batch,
            "batch_size": self.batch_size,
            "total_approved": self.total_approved,
            "total_rejected": self.total_rejected,
            "last_updated": self.last_updated
        }
    
    @classmethod
    def from_dict(cls, data):
        items = [MediaItem.from_dict(item) for item in data.get("items", [])]
        return cls(
            items=items,
            current_batch=data.get("current_batch", 0),
            batch_size=data.get("batch_size", BATCH_SIZE),
            total_approved=data.get("total_approved", 0),
            total_rejected=data.get("total_rejected", 0),
            last_updated=data.get("last_updated", "")
        )


def load_review_state() -> Optional[ReviewState]:
    """Load review state from JSON."""
    if REVIEW_STATE_FILE.exists():
        try:
            data = json.loads(REVIEW_STATE_FILE.read_text())
            return ReviewState.from_dict(data)
        except Exception as e:
            console.print(f"[red]Failed to load review state: {e}[/red]")
    return None


def save_review_state(state: ReviewState):
    """Save review state to JSON."""
    state.last_updated = datetime.now().isoformat()
    REVIEW_STATE_FILE.write_text(json.dumps(state.to_dict(), indent=2, default=str))


def auto_approve_all_18plus(state: ReviewState) -> int:
    """Auto-approve all pending items with 18+ flag."""
    count = 0
    for item in state.items:
        if not item.approved and not item.rejected:
            item.approved = True
            item.rejected = False
            item.requires_18plus = True
            state.total_approved += 1
            count += 1
    return count


def show_progress(state: ReviewState, phase: str):
    """Show current progress."""
    total = len(state.items)
    approved = sum(1 for i in state.items if i.approved)
    eighteen_plus = sum(1 for i in state.items if i.requires_18plus)
    scheduled = sum(1 for i in state.items if i.scheduled)
    pending = total - approved
    
    table = Table(title=f"Progress: {phase}")
    table.add_column("Metric", style="cyan")
    table.add_column("Count", style="bold")
    
    table.add_row("Total Items", str(total))
    table.add_row("Approved (18+)", f"[green]{approved}[/green]")
    table.add_row("  → 18+ Flagged", f"[yellow]{eighteen_plus}[/yellow]")
    table.add_row("Pending", f"[yellow]{pending}[/yellow]")
    table.add_row("Scheduled", f"[blue]{scheduled}[/blue]")
    
    console.print(table)


async def check_age_restrictions(client: GraphClient) -> Dict:
    """Check Facebook Page and Instagram age restriction settings."""
    console.print(Panel.fit(
        "[bold]Checking Age Restriction Settings[/bold]\n"
        "Verifying Facebook Page has 18+ age gate enabled...",
        title="Age Restriction Check",
        border_style="yellow"
    ))
    
    results = {"facebook": {}, "instagram": {}}
    
    try:
        fb_data = await client._request("GET", client.config.page_id, params={
            "fields": "age_restriction,restrictions,is_verified,category,name"
        })
        results["facebook"] = fb_data
        
        age_restriction = fb_data.get("age_restriction", "none")
        page_name = fb_data.get("name", "Unknown")
        
        console.print(f"  Page: [bold]{page_name}[/bold]")
        console.print(f"  Age Restriction: [bold]{age_restriction}[/bold]")
        
        if age_restriction in ["anyone_18", "alcohol_related", "gambling"]:
            console.print("  [green]✓ Page has 18+ age gate ENABLED[/green]")
        else:
            console.print("  [red]✗ Page does NOT have 18+ age restriction![/red]")
            console.print("  [yellow]⚠ You MUST enable this in Facebook Page Settings:[/yellow]")
            console.print("     Settings → General → Age Restriction → Anyone (18+)")
        
    except Exception as e:
        console.print(f"[red]Failed to check Facebook: {e}[/red]")
        results["facebook"] = {"error": str(e)}
    
    try:
        ig_data = await client._request("GET", client.config.ig_user_id, params={
            "fields": "id,username,account_type"
        })
        results["instagram"] = ig_data
        console.print(f"  Instagram: @{ig_data.get('username', 'unknown')} ({ig_data.get('account_type', 'unknown')})")
        console.print("  [dim]Note: Instagram uses content sensitivity, not page-level age gates[/dim]")
    except Exception as e:
        console.print(f"[red]Failed to check Instagram: {e}[/red]")
        results["instagram"] = {"error": str(e)}
    
    return results


async def schedule_all_approved(state: ReviewState, client: GraphClient, scheduler: PostScheduler,
                                post_text: str, start_time: datetime, interval_minutes: int):
    """Schedule all approved items that aren't already scheduled."""
    approved_items = [item for item in state.items if item.approved and not item.scheduled]
    
    if not approved_items:
        console.print("[yellow]No new approved items to schedule.[/yellow]")
        return
    
    console.print(Panel.fit(
        f"[bold]Scheduling {len(approved_items)} Approved Items (All 18+)[/bold]\n"
        f"Start: {start_time.strftime('%Y-%m-%d %H:%M')}\n"
        f"Interval: {interval_minutes} min\n"
        f"Platforms: Facebook Page + Instagram",
        title="Scheduling",
        border_style="green"
    ))
    
    if not Confirm.ask("Proceed with scheduling ALL approved items?", default=True):
        console.print("[yellow]Scheduling cancelled.[/yellow]")
        return
    
    current_time = start_time
    success_count = 0
    fail_count = 0
    
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        BarColumn(),
        TaskProgressColumn(),
        TimeRemainingColumn(),
        console=console
    ) as progress:
        task = progress.add_task("Scheduling posts...", total=len(approved_items))
        
        for item in approved_items:
            try:
                media_type = MediaType.VIDEO if item.media_type == "video" else MediaType.IMAGE
                is_reel = item.media_type == "video"
                
                request = PostRequest(
                    text=post_text,
                    platforms=[Platform.FACEBOOK, Platform.INSTAGRAM],
                    media_paths=[item.path],
                    media_type=media_type,
                    is_reel=is_reel,
                    scheduled_time=current_time
                )
                
                job = scheduler.add_job(request, current_time)
                
                item.scheduled = True
                item.schedule_time = current_time.isoformat()
                item.post_id = job.id
                success_count += 1
                
            except Exception as e:
                console.print(f"[red]✗ Failed: {item.filename} - {e}[/red]")
                fail_count += 1
            
            current_time += timedelta(minutes=interval_minutes)
            progress.advance(task)
    
    save_review_state(state)
    
    console.print(Panel.fit(
        f"[bold green]Scheduling Complete![/bold green]\n"
        f"✓ Successfully scheduled: {success_count}\n"
        f"✗ Failed: {fail_count}\n"
        f"First post: {approved_items[0].schedule_time if approved_items else 'N/A'}\n"
        f"Last post: {current_time - timedelta(minutes=interval_minutes)}",
        title="Done",
        border_style="green"
    ))


def run_batch_processing(state: ReviewState, batch_size: int = BATCH_SIZE):
    """Process items in batches - auto-approve with 18+ flag."""
    total = len(state.items)
    num_batches = (total + batch_size - 1) // batch_size
    
    console.print(Panel.fit(
        f"[bold]Batch Auto-Approval: 18+ for ALL Items[/bold]\n"
        f"Total: {total} items\n"
        f"Batch size: {batch_size}\n"
        f"Batches: {num_batches}",
        title="Batch Processing",
        border_style="blue"
    ))
    
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        BarColumn(),
        TaskProgressColumn(),
        console=console
    ) as progress:
        task = progress.add_task("Auto-approving batches...", total=num_batches)
        
        for batch_num in range(num_batches):
            start_idx = batch_num * batch_size
            end_idx = min(start_idx + batch_size, total)
            batch_items = state.items[start_idx:end_idx]
            
            # Auto-approve all in this batch
            for item in batch_items:
                if not item.approved and not item.rejected:
                    item.approved = True
                    item.requires_18plus = True
                    state.total_approved += 1
            
            state.current_batch = batch_num + 1
            save_review_state(state)
            progress.advance(task)
            progress.update(task, description=f"Batch {batch_num + 1}/{num_batches} done")
    
    console.print(f"[green]✓ All {total} items approved with 18+ flag![/green]")


async def main():
    console.print(Panel.fit(
        "[bold]Mia Sand Auto-Approve & Schedule (18+)[/bold]\n"
        "Auto-approves ALL 898 items with 18+ flag, batch by batch\n"
        "Then schedules on Facebook & Instagram",
        title="Auto Mode",
        border_style="blue"
    ))
    
    # Load state
    state = load_review_state()
    if state is None:
        console.print("[red]No review state found! Run review_and_schedule.py first to scan files.[/red]")
        return
    
    show_progress(state, "Loaded State")
    
    # Step 1: Auto-approve all with 18+
    console.print("\n[bold cyan]Step 1: Auto-approving ALL items as 18+...[/bold cyan]")
    run_batch_processing(state)
    show_progress(state, "After Auto-Approval")
    
    # Step 2: Check age restrictions
    console.print("\n[bold cyan]Step 2: Checking age restriction settings...[/bold cyan]")
    config = Config()
    client = GraphClient(config)
    age_results = await check_age_restrictions(client)
    
    # Warn if Facebook doesn't have 18+ gate
    fb_age = age_results.get("facebook", {}).get("age_restriction", "none")
    if fb_age not in ["anyone_18", "alcohol_related", "gambling"]:
        console.print(Panel.fit(
            "[bold red]WARNING: Facebook Page does NOT have 18+ age restriction![/bold red]\n\n"
            "Your posts are marked 18+ but the Page itself allows all ages.\n"
            "You MUST enable this in Facebook Page Settings:\n"
            "Settings → General → Age Restriction → Anyone (18+)\n\n"
            "Do you want to continue anyway?",
            title="⚠ Age Gate Warning",
            border_style="red"
        ))
        if not Confirm.ask("Continue scheduling anyway?", default=False):
            console.print("[yellow]Cancelled. Please enable 18+ age restriction on Facebook Page first.[/yellow]")
            await client.close()
            return
    
    # Step 3: Schedule
    console.print("\n[bold cyan]Step 3: Scheduling approved posts...[/bold cyan]")
    
    post_text = Prompt.ask("Post caption (press Enter for default with all tags)", default=DEFAULT_POST_TEXT)
    
    console.print("\n[bold]Scheduling Options:[/bold]")
    console.print("1. Start in 5 minutes")
    console.print("2. Start at specific time")
    console.print("3. Start tomorrow at 9:00 AM")
    
    sched_choice = Prompt.ask("Choose", choices=["1", "2", "3"], default="1")
    
    if sched_choice == "1":
        start_time = datetime.now() + timedelta(minutes=5)
    elif sched_choice == "2":
        time_str = Prompt.ask("Enter time (YYYY-MM-DD HH:MM)", default=datetime.now().strftime("%Y-%m-%d %H:%M"))
        try:
            start_time = datetime.strptime(time_str, "%Y-%m-%d %H:%M")
        except ValueError:
            console.print("[red]Invalid time format[/red]")
            await client.close()
            return
    else:
        tomorrow = datetime.now().date() + timedelta(days=1)
        start_time = datetime.combine(tomorrow, datetime.min.time().replace(hour=9))
    
    interval = IntPrompt.ask("Minutes between posts", default=POST_INTERVAL_MINUTES)
    
    scheduler = PostScheduler(config, client, Path("data"))
    
    await schedule_all_approved(state, client, scheduler, post_text, start_time, interval)
    
    # Final summary
    show_progress(state, "Final")
    
    await client.close()
    console.print("\n[bold green]All done! Posts are scheduled and will publish automatically.[/bold green]")


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        console.print("\n[yellow]Interrupted by user[/yellow]")
    except Exception as e:
        console.print(f"[red]Error: {e}[/red]")
        import traceback
        traceback.print_exc()