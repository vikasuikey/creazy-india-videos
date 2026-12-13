#!/usr/bin/env python3
"""
Review and Schedule Mia Sand Content for Facebook & Instagram
===============================================================
This script:
1. Scans image and video directories
2. Generates thumbnails for preview
3. Provides interactive review/approval workflow
4. Checks age restriction requirements
5. Schedules approved content on both platforms
"""

import os
import asyncio
import json
import sys
from datetime import datetime, timedelta
from pathlib import Path
from typing import List, Dict, Optional, Tuple
from dataclasses import dataclass, asdict
import uuid

# Image/video processing
try:
    from PIL import Image, ImageOps
    import cv2
    HAS_MEDIA_LIBS = True
except ImportError:
    HAS_MEDIA_LIBS = False
    print("[yellow]PIL/OpenCV not installed. Thumbnails won't be generated.[/yellow]")
    print("Install with: pip install pillow opencv-python")

# Rich for beautiful CLI
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn, TaskProgressColumn
from rich.prompt import Prompt, Confirm, IntPrompt
from rich.layout import Layout
from rich.columns import Columns
from rich.text import Text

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
# Tags/Hashtags for Mia Sand (@missmiafit)
MIA_SAND_TAGS = [
    "biceps flex", "tight dress", "see-through", "quads through dress",
    "white", "biceps", "quads", "european", "fitness model", "flex",
    "scandinavian", "form fitting clothing", "dress", "danish", "quads through clothes"
]

DEFAULT_POST_TEXT = "Content by Mia Sand 💪\n\n" + " ".join([f"#{tag.replace(' ', '')}" for tag in MIA_SAND_TAGS]) + " #missmiafit #miasand"
DEFAULT_TIMEZONE = "Asia/Kolkata"
BATCH_SIZE = 20  # Files to review per batch

# ============================================================================
# DATA MODELS
# ============================================================================

@dataclass
class MediaItem:
    path: str
    filename: str
    media_type: str  # "image" or "video"
    size_bytes: int
    thumbnail_path: Optional[str] = None
    width: Optional[int] = None
    height: Optional[int] = None
    duration: Optional[float] = None  # for videos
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


# ============================================================================
# UTILITY FUNCTIONS
# ============================================================================

def ensure_dirs():
    """Create necessary directories."""
    THUMBNAIL_DIR.mkdir(parents=True, exist_ok=True)
    REVIEW_STATE_FILE.parent.mkdir(parents=True, exist_ok=True)


def generate_image_thumbnail(image_path: Path, thumbnail_path: Path, max_size: Tuple[int, int] = (300, 300)) -> bool:
    """Generate thumbnail for image."""
    if not HAS_MEDIA_LIBS:
        return False
    try:
        with Image.open(image_path) as img:
            img = ImageOps.exif_transpose(img)  # Handle EXIF orientation
            img.thumbnail(max_size, Image.Resampling.LANCZOS)
            img.save(thumbnail_path, "JPEG", quality=85)
        return True
    except Exception as e:
        console.print(f"[red]Failed to generate thumbnail for {image_path.name}: {e}[/red]")
        return False


def generate_video_thumbnail(video_path: Path, thumbnail_path: Path, max_size: Tuple[int, int] = (300, 300)) -> bool:
    """Generate thumbnail from first frame of video."""
    if not HAS_MEDIA_LIBS:
        return False
    try:
        cap = cv2.VideoCapture(str(video_path))
        ret, frame = cap.read()
        cap.release()
        
        if not ret:
            return False
        
        # Convert BGR to RGB
        frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        img = Image.fromarray(frame_rgb)
        img.thumbnail(max_size, Image.Resampling.LANCZOS)
        img.save(thumbnail_path, "JPEG", quality=85)
        return True
    except Exception as e:
        console.print(f"[red]Failed to generate video thumbnail for {video_path.name}: {e}[/red]")
        return False


def get_media_info(file_path: Path) -> Dict:
    """Get media dimensions and duration."""
    info = {"width": None, "height": None, "duration": None}
    
    if not HAS_MEDIA_LIBS:
        return info
    
    try:
        if file_path.suffix.lower() in [".jpg", ".jpeg", ".png", ".webp"]:
            with Image.open(file_path) as img:
                info["width"] = img.width
                info["height"] = img.height
        elif file_path.suffix.lower() in [".mp4", ".mov", ".avi", ".mkv"]:
            cap = cv2.VideoCapture(str(file_path))
            info["width"] = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
            info["height"] = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
            fps = cap.get(cv2.CAP_PROP_FPS)
            frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            if fps > 0:
                info["duration"] = frame_count / fps
            cap.release()
    except Exception:
        pass
    
    return info


def scan_media_directories() -> List[MediaItem]:
    """Scan image and video directories and create MediaItem list."""
    items = []
    
    # Scan images
    if IMAGES_DIR.exists():
        console.print(f"[cyan]Scanning images from {IMAGES_DIR}[/cyan]")
        image_files = list(IMAGES_DIR.glob("*.jpg")) + list(IMAGES_DIR.glob("*.jpeg")) + \
                      list(IMAGES_DIR.glob("*.png")) + list(IMAGES_DIR.glob("*.webp"))
        
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            BarColumn(),
            TaskProgressColumn(),
            console=console
        ) as progress:
            task = progress.add_task("Scanning images...", total=len(image_files))
            for img_path in image_files:
                info = get_media_info(img_path)
                thumbnail_name = f"thumb_{img_path.stem}.jpg"
                thumbnail_path = THUMBNAIL_DIR / thumbnail_name
                
                # Generate thumbnail if doesn't exist
                if not thumbnail_path.exists():
                    generate_image_thumbnail(img_path, thumbnail_path)
                
                items.append(MediaItem(
                    path=str(img_path),
                    filename=img_path.name,
                    media_type="image",
                    size_bytes=img_path.stat().st_size,
                    thumbnail_path=str(thumbnail_path) if thumbnail_path.exists() else None,
                    width=info["width"],
                    height=info["height"]
                ))
                progress.advance(task)
    
    # Scan videos
    if VIDEOS_DIR.exists():
        console.print(f"[cyan]Scanning videos from {VIDEOS_DIR}[/cyan]")
        video_files = list(VIDEOS_DIR.glob("*.mp4")) + list(VIDEOS_DIR.glob("*.mov")) + \
                      list(VIDEOS_DIR.glob("*.avi")) + list(VIDEOS_DIR.glob("*.mkv"))
        
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            BarColumn(),
            TaskProgressColumn(),
            console=console
        ) as progress:
            task = progress.add_task("Scanning videos...", total=len(video_files))
            for vid_path in video_files:
                info = get_media_info(vid_path)
                thumbnail_name = f"thumb_{vid_path.stem}.jpg"
                thumbnail_path = THUMBNAIL_DIR / thumbnail_name
                
                if not thumbnail_path.exists():
                    generate_video_thumbnail(vid_path, thumbnail_path)
                
                items.append(MediaItem(
                    path=str(vid_path),
                    filename=vid_path.name,
                    media_type="video",
                    size_bytes=vid_path.stat().st_size,
                    thumbnail_path=str(thumbnail_path) if thumbnail_path.exists() else None,
                    width=info["width"],
                    height=info["height"],
                    duration=info["duration"]
                ))
                progress.advance(task)
    
    return items


def save_review_state(state: ReviewState):
    """Save review state to JSON."""
    state.last_updated = datetime.now().isoformat()
    REVIEW_STATE_FILE.write_text(json.dumps(state.to_dict(), indent=2, default=str))
    console.print(f"[green]Review state saved to {REVIEW_STATE_FILE}[/green]")


def load_review_state() -> Optional[ReviewState]:
    """Load review state from JSON."""
    if REVIEW_STATE_FILE.exists():
        try:
            data = json.loads(REVIEW_STATE_FILE.read_text())
            return ReviewState.from_dict(data)
        except Exception as e:
            console.print(f"[red]Failed to load review state: {e}[/red]")
    return None


def display_media_item(item: MediaItem, index: int, total: int):
    """Display a single media item for review."""
    # Create info panel
    info_lines = [
        f"[bold]File:[/bold] {item.filename}",
        f"[bold]Type:[/bold] {item.media_type.upper()}",
        f"[bold]Size:[/bold] {item.size_bytes / 1024 / 1024:.2f} MB",
    ]
    
    if item.width and item.height:
        info_lines.append(f"[bold]Dimensions:[/bold] {item.width}x{item.height}")
    
    if item.duration:
        mins = int(item.duration // 60)
        secs = int(item.duration % 60)
        info_lines.append(f"[bold]Duration:[/bold] {mins}:{secs:02d}")
    
    if item.requires_18plus:
        info_lines.append("[bold red]⚠ MARKED AS 18+ CONTENT[/bold red]")
    
    if item.approved:
        info_lines.append("[bold green]✓ APPROVED[/bold green]")
    elif item.rejected:
        info_lines.append("[bold red]✗ REJECTED[/bold red]")
    else:
        info_lines.append("[bold yellow]⏳ PENDING REVIEW[/bold yellow]")
    
    if item.review_notes:
        info_lines.append(f"[bold]Notes:[/bold] {item.review_notes}")
    
    if item.scheduled:
        info_lines.append(f"[bold blue]📅 SCHEDULED:[/bold blue] {item.schedule_time}")
        if item.post_id:
            info_lines.append(f"[bold]Post ID:[/bold] {item.post_id}")
    
    panel = Panel(
        "\n".join(info_lines),
        title=f"[bold cyan]Item {index + 1} of {total}[/bold cyan]",
        border_style="cyan" if not item.approved and not item.rejected else ("green" if item.approved else "red"),
        expand=False
    )
    console.print(panel)
    
    # Show thumbnail path
    if item.thumbnail_path and Path(item.thumbnail_path).exists():
        console.print(f"[dim]Thumbnail: {item.thumbnail_path}[/dim]")


def review_batch(state: ReviewState, batch_num: int):
    """Interactive review of a batch of items."""
    start_idx = batch_num * state.batch_size
    end_idx = min(start_idx + state.batch_size, len(state.items))
    batch_items = state.items[start_idx:end_idx]
    
    if not batch_items:
        console.print("[yellow]No items in this batch.[/yellow]")
        return
    
    console.print(Panel.fit(
        f"[bold]Reviewing Batch {batch_num + 1}[/bold]\n"
        f"Items {start_idx + 1} - {end_idx} of {len(state.items)}",
        title="Batch Review",
        border_style="blue"
    ))
    
    for i, item in enumerate(batch_items):
        global_idx = start_idx + i
        
        # Skip already reviewed
        if item.approved or item.rejected:
            console.print(f"[dim]Item {global_idx + 1}: {item.filename} - already reviewed[/dim]")
            continue
        
        display_media_item(item, global_idx, len(state.items))
        
        # Get user decision
        console.print("\n[bold]Actions:[/bold]")
        console.print("  [green]a[/green] - Approve")
        console.print("  [red]r[/red] - Reject")
        console.print("  [yellow]18[/yellow] - Mark as 18+ (approve with age restriction)")
        console.print("  [blue]n[/blue] - Add notes")
        console.print("  [cyan]s[/cyan] - Skip (review later)")
        console.print("  [magenta]q[/magenta] - Quit review")
        
        action = Prompt.ask("Action", choices=["a", "r", "18", "n", "s", "q"], default="s")
        
        if action == "a":
            item.approved = True
            item.rejected = False
            state.total_approved += 1
            console.print("[green]✓ Approved[/green]")
        elif action == "r":
            item.rejected = True
            item.approved = False
            state.total_rejected += 1
            console.print("[red]✗ Rejected[/red]")
        elif action == "18":
            item.approved = True
            item.rejected = False
            item.requires_18plus = True
            state.total_approved += 1
            console.print("[yellow]✓ Approved with 18+ restriction[/yellow]")
        elif action == "n":
            notes = Prompt.ask("Enter notes")
            item.review_notes = notes
            console.print(f"[cyan]Notes added: {notes}[/cyan]")
        elif action == "q":
            console.print("[yellow]Quitting review...[/yellow]")
            return False
        
        save_review_state(state)
        console.print("─" * 60)
    
    return True


def check_age_restrictions(client: GraphClient) -> Dict:
    """Check if Facebook Page and Instagram account have age restrictions configured."""
    console.print(Panel.fit(
        "[bold]Checking Age Restriction Settings[/bold]\n"
        "Note: Age restrictions are configured at Page/Account level, not per post.\n"
        "This checks the current settings.",
        title="Age Restriction Check",
        border_style="yellow"
    ))
    
    results = {"facebook": {}, "instagram": {}}
    
    try:
        # Check Facebook Page age restrictions
        # The Page settings can be checked via the Graph API
        # GET /{page-id}?fields=age_restriction,restrictions
        console.print("[cyan]Checking Facebook Page age restrictions...[/cyan]")
        fb_data = asyncio.run(client._request("GET", client.config.page_id, params={
            "fields": "age_restriction,restrictions,is_verified,category"
        }))
        results["facebook"] = fb_data
        
        age_restriction = fb_data.get("age_restriction", "none")
        console.print(f"  Facebook Age Restriction: [bold]{age_restriction}[/bold]")
        
        if age_restriction in ["anyone_18", "alcohol_related", "gambling"]:
            console.print("  [green]✓ Page has 18+ age gate enabled[/green]")
        else:
            console.print("  [yellow]⚠ Page does NOT have 18+ age restriction[/yellow]")
            console.print("  [dim]You can set this in Page Settings > General > Age Restriction[/dim]")
        
        restrictions = fb_data.get("restrictions", {})
        if restrictions:
            console.print(f"  Restrictions: {restrictions}")
        
    except Exception as e:
        console.print(f"[red]Failed to check Facebook age restrictions: {e}[/red]")
        results["facebook"] = {"error": str(e)}
    
    try:
        # Check Instagram account
        console.print("[cyan]Checking Instagram account...[/cyan]")
        ig_data = asyncio.run(client._request("GET", client.config.ig_user_id, params={
            "fields": "id,username,account_type,media_count"
        }))
        results["instagram"] = ig_data
        console.print(f"  Instagram Account: @{ig_data.get('username', 'unknown')}")
        console.print(f"  Account Type: {ig_data.get('account_type', 'unknown')}")
        
        # Instagram doesn't have per-account age gating like Facebook Pages
        # Age restrictions on Instagram are typically handled via:
        # 1. Account privacy settings
        # 2. Content sensitivity warnings
        # 3. Close Friends / restricted audiences
        console.print("  [dim]Note: Instagram uses content sensitivity settings, not page-level age gates[/dim]")
        
    except Exception as e:
        console.print(f"[red]Failed to check Instagram: {e}[/red]")
        results["instagram"] = {"error": str(e)}
    
    return results


def schedule_approved_items(state: ReviewState, client: GraphClient, scheduler: PostScheduler, 
                           post_text: str, start_time: datetime, interval_minutes: int = 30):
    """Schedule all approved items."""
    approved_items = [item for item in state.items if item.approved and not item.scheduled]
    
    if not approved_items:
        console.print("[yellow]No approved items to schedule.[/yellow]")
        return
    
    console.print(Panel.fit(
        f"[bold]Scheduling {len(approved_items)} Approved Items[/bold]\n"
        f"Start time: {start_time.strftime('%Y-%m-%d %H:%M')}\n"
        f"Interval: {interval_minutes} minutes between posts",
        title="Scheduling",
        border_style="green"
    ))
    
    if not Confirm.ask("Proceed with scheduling?", default=True):
        console.print("[yellow]Scheduling cancelled.[/yellow]")
        return
    
    current_time = start_time
    
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        BarColumn(),
        TaskProgressColumn(),
        console=console
    ) as progress:
        task = progress.add_task("Scheduling posts...", total=len(approved_items))
        
        for item in approved_items:
            try:
                # Determine media type for API
                media_type = MediaType.VIDEO if item.media_type == "video" else MediaType.IMAGE
                is_reel = item.media_type == "video"  # Post videos as Reels on Instagram
                
                request = PostRequest(
                    text=post_text,
                    platforms=[Platform.FACEBOOK, Platform.INSTAGRAM],
                    media_paths=[item.path],
                    media_type=media_type,
                    is_reel=is_reel,
                    scheduled_time=current_time
                )
                
                # Add job to scheduler
                job = scheduler.add_job(request, current_time)
                
                # Update item
                item.scheduled = True
                item.schedule_time = current_time.isoformat()
                item.post_id = job.id
                
                console.print(f"[green]✓[/green] Scheduled: {item.filename} at {current_time.strftime('%H:%M')}")
                
            except Exception as e:
                console.print(f"[red]✗ Failed to schedule {item.filename}: {e}[/red]")
            
            current_time += timedelta(minutes=interval_minutes)
            progress.advance(task)
    
    save_review_state(state)
    console.print(Panel.fit(
        f"[bold green]Scheduling Complete![/bold green]\n"
        f"Scheduled: {sum(1 for i in state.items if i.scheduled)} items\n"
        f"Next post: {state.items[0].schedule_time if state.items and state.items[0].scheduled else 'N/A'}",
        title="Done",
        border_style="green"
    ))


def show_summary(state: ReviewState):
    """Show review summary."""
    total = len(state.items)
    approved = sum(1 for i in state.items if i.approved)
    rejected = sum(1 for i in state.items if i.rejected)
    pending = total - approved - rejected
    eighteen_plus = sum(1 for i in state.items if i.requires_18plus)
    scheduled = sum(1 for i in state.items if i.scheduled)
    
    table = Table(title="Review Summary")
    table.add_column("Metric", style="cyan")
    table.add_column("Count", style="bold")
    
    table.add_row("Total Items", str(total))
    table.add_row("Approved", f"[green]{approved}[/green]")
    table.add_row("  → 18+ Content", f"[yellow]{eighteen_plus}[/yellow]")
    table.add_row("Rejected", f"[red]{rejected}[/red]")
    table.add_row("Pending Review", f"[yellow]{pending}[/yellow]")
    table.add_row("Scheduled", f"[blue]{scheduled}[/blue]")
    
    console.print(table)


def main_menu():
    """Main interactive menu."""
    ensure_dirs()
    
    # Load or create review state
    state = load_review_state()
    
    if state is None:
        console.print(Panel.fit(
            "[bold]First Run - Scanning Media Directories[/bold]\n"
            f"Images: {IMAGES_DIR}\n"
            f"Videos: {VIDEOS_DIR}",
            title="Initialization",
            border_style="blue"
        ))
        
        items = scan_media_directories()
        state = ReviewState(items=items)
        save_review_state(state)
        console.print(f"[green]Found {len(items)} media files[/green]")
    
    show_summary(state)
    
    # Load config and create clients
    try:
        config = Config()
        client = GraphClient(config)
        scheduler = PostScheduler(config, client, Path("data"))
    except Exception as e:
        console.print(f"[red]Failed to initialize Meta Social Toolkit: {e}[/red]")
        console.print("Make sure .env is configured with valid tokens.")
        return
    
    while True:
        console.print("\n" + "=" * 60)
        console.print("[bold cyan]MAIN MENU[/bold cyan]")
        console.print("=" * 60)
        
        console.print("1. [green]Review Next Batch[/green] - Review pending items")
        console.print("2. [blue]Review Specific Batch[/blue] - Jump to batch number")
        console.print("3. [yellow]Check Age Restrictions[/yellow] - Verify Page/Account settings")
        console.print("4. [magenta]Schedule Approved Items[/magenta] - Post to Facebook & Instagram")
        console.print("5. [cyan]View Summary[/cyan] - Show review statistics")
        console.print("6. [white]Rescan Directories[/white] - Refresh file list")
        console.print("7. [red]Exit[/red]")
        
        choice = Prompt.ask("Select option", choices=["1", "2", "3", "4", "5", "6", "7"], default="1")
        
        if choice == "1":
            # Review next batch with pending items
            next_batch = state.current_batch
            while next_batch * state.batch_size < len(state.items):
                batch_items = state.items[next_batch * state.batch_size : (next_batch + 1) * state.batch_size]
                if any(not i.approved and not i.rejected for i in batch_items):
                    break
                next_batch += 1
            
            if next_batch * state.batch_size >= len(state.items):
                console.print("[yellow]All items reviewed![/yellow]")
            else:
                state.current_batch = next_batch
                if not review_batch(state, next_batch):
                    break
                state.current_batch = next_batch + 1
        
        elif choice == "2":
            max_batch = (len(state.items) + state.batch_size - 1) // state.batch_size
            batch_num = IntPrompt.ask(f"Batch number (0-{max_batch - 1})", default=state.current_batch)
            if 0 <= batch_num < max_batch:
                state.current_batch = batch_num
                review_batch(state, batch_num)
        
        elif choice == "3":
            check_age_restrictions(client)
        
        elif choice == "4":
            # Schedule approved items
            post_text = Prompt.ask("Post caption/text", default=DEFAULT_POST_TEXT)
            
            # Get start time
            console.print("\n[bold]Scheduling Options:[/bold]")
            console.print("1. Start now (next available slot)")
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
                    continue
            else:
                tomorrow = datetime.now().date() + timedelta(days=1)
                start_time = datetime.combine(tomorrow, datetime.min.time().replace(hour=9))
            
            interval = IntPrompt.ask("Minutes between posts", default=30)
            
            schedule_approved_items(state, client, scheduler, post_text, start_time, interval)
        
        elif choice == "5":
            show_summary(state)
        
        elif choice == "6":
            # Rescan
            if Confirm.ask("Rescan directories? This will add new files but keep existing reviews.", default=True):
                new_items = scan_media_directories()
                # Merge with existing (keep review status for existing files)
                existing_paths = {item.path for item in state.items}
                for new_item in new_items:
                    if new_item.path not in existing_paths:
                        state.items.append(new_item)
                save_review_state(state)
                console.print(f"[green]Rescan complete. Total items: {len(state.items)}[/green]")
        
        elif choice == "7":
            console.print("[yellow]Goodbye![/yellow]")
            break


if __name__ == "__main__":
    console.print(Panel.fit(
        "[bold]Mia Sand Content Review & Scheduler[/bold]\n"
        "Facebook & Instagram Auto-Posting Tool\n"
        "Using Meta Social Toolkit",
        title="Welcome",
        border_style="blue"
    ))
    
    try:
        main_menu()
    except KeyboardInterrupt:
        console.print("\n[yellow]Interrupted. Saving state...[/yellow]")
    except Exception as e:
        console.print(f"[red]Error: {e}[/red]")
        import traceback
        traceback.print_exc()