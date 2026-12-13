"""Main CLI entrypoint for Meta Social Toolkit."""

import asyncio
import sys
from datetime import datetime, timedelta
from pathlib import Path
from typing import List, Optional

import typer
from rich.console import Console
from rich.table import Table
from rich.panel import Panel

from src.models.schemas import Config, Platform, PostRequest, MediaType, PostStatus
from src.api.graph import GraphClient, GraphAPIError, TokenError
from src.scheduler.jobs import PostScheduler
from src.analytics.insights import AnalyticsExporter


app = typer.Typer(
    name="meta-social",
    help="Meta Social Toolkit - Manage Facebook Page & Instagram",
    add_completion=False,
)
console = Console()

DATA_DIR = Path("data")
DATA_DIR.mkdir(exist_ok=True)


def load_config() -> Config:
    return Config()  # Loads from .env via pydantic-settings


def get_client(config: Config) -> GraphClient:
    return GraphClient(config)


@app.command()
def post(
    text: str = typer.Option(..., "--text", "-t", help="Post content"),
    platforms: str = typer.Option("facebook,instagram", "--platforms", "-p", help="Comma-separated: facebook,instagram"),
    image: Optional[List[str]] = typer.Option(None, "--image", "-i", help="Image/video path (can repeat)"),
    media_type: str = typer.Option("IMAGE", "--media-type", help="IMAGE, VIDEO, CAROUSEL, REEL, STORY"),
    reel: bool = typer.Option(False, "--reel", help="Post as Instagram Reel"),
    story: bool = typer.Option(False, "--story", help="Post as Instagram Story"),
):
    """Publish a post now."""
    async def _post():
        config = load_config()
        client = get_client(config)
        
        try:
            platforms_list = [Platform(p.strip()) for p in platforms.split(",")]
            request = PostRequest(
                text=text,
                platforms=platforms_list,
                media_paths=image or [],
                media_type=MediaType(media_type.upper()),
                is_reel=reel,
                is_story=story,
            )
            
            results = await client.publish_post(request)
            
            for r in results:
                status_color = "green" if r.status == PostStatus.PUBLISHED else "yellow"
                console.print(f"[{status_color}]{r.platform.value}[/{status_color}]: {r.id} - {r.status.value}")
                if r.permalink:
                    console.print(f"  Link: {r.permalink}")
                if r.error:
                    console.print(f"  [red]Error: {r.error}[/red]")
        except Exception as e:
            console.print(f"[red]Failed: {e}[/red]")
        finally:
            await client.close()
    
    asyncio.run(_post())


@app.command()
def schedule(
    text: str = typer.Option(..., "--text", "-t", help="Post content"),
    time: str = typer.Option(..., "--time", help="ISO format: 2025-01-15T09:00:00"),
    platforms: str = typer.Option("facebook,instagram", "--platforms", "-p"),
    image: Optional[List[str]] = typer.Option(None, "--image", "-i"),
    media_type: str = typer.Option("IMAGE", "--media-type"),
    reel: bool = typer.Option(False, "--reel"),
    story: bool = typer.Option(False, "--story"),
    cron: Optional[str] = typer.Option(None, "--cron", help="Recurring cron expression (e.g., '0 9 * * *')"),
):
    """Schedule a one-time or recurring post."""
    async def _schedule():
        config = load_config()
        client = get_client(config)
        scheduler = PostScheduler(config, client, DATA_DIR)
        
        try:
            platforms_list = [Platform(p.strip()) for p in platforms.split(",")]
            run_time = datetime.fromisoformat(time)
            
            request = PostRequest(
                text=text,
                platforms=platforms_list,
                media_paths=image or [],
                media_type=MediaType(media_type.upper()),
                is_reel=reel,
                is_story=story,
                scheduled_time=run_time if not cron else None,
            )
            
            if cron:
                job = scheduler.add_recurring_job(request, cron, run_time)
                console.print(f"[green]Recurring job scheduled:[/green] {job.id} (cron: {cron})")
            else:
                job = scheduler.add_job(request, run_time)
                console.print(f"[green]Job scheduled:[/green] {job.id} at {run_time}")
        except Exception as e:
            console.print(f"[red]Failed: {e}[/red]")
        finally:
            await client.close()
    
    asyncio.run(_schedule())


@app.command()
def jobs():
    """List scheduled jobs."""
    config = load_config()
    client = get_client(config)
    scheduler = PostScheduler(config, client, DATA_DIR)
    
    jobs = scheduler.list_jobs()
    if not jobs:
        console.print("[yellow]No scheduled jobs[/yellow]")
        return
    
    table = Table(title="Scheduled Jobs")
    table.add_column("ID", style="cyan")
    table.add_column("Next Run", style="green")
    table.add_column("Platforms", style="blue")
    table.add_column("Recurrence", style="yellow")
    table.add_column("Preview")
    
    for job in jobs:
        platforms = ", ".join(p.value for p in job.post_request.platforms)
        preview = job.post_request.text[:50] + "..." if len(job.post_request.text) > 50 else job.post_request.text
        table.add_row(
            job.id,
            job.next_run.strftime("%Y-%m-%d %H:%M"),
            platforms,
            job.recurrence or "once",
            preview,
        )
    
    console.print(table)


@app.command()
def cancel(job_id: str = typer.Argument(..., help="Job ID to cancel")):
    """Cancel a scheduled job."""
    config = load_config()
    client = get_client(config)
    scheduler = PostScheduler(config, client, DATA_DIR)
    
    if scheduler.remove_job(job_id):
        console.print(f"[green]Cancelled job {job_id}[/green]")
    else:
        console.print(f"[red]Job {job_id} not found[/red]")


@app.command()
def reply_comments(
    hours: int = typer.Option(24, "--hours", "-h", help="Look back N hours"),
    auto_reply: Optional[str] = typer.Option(None, "--auto-reply", "-r", help="Auto-reply text"),
    platform: str = typer.Option("both", "--platform", help="facebook, instagram, or both"),
):
    """Fetch recent comments and optionally auto-reply."""
    async def _reply():
        config = load_config()
        client = get_client(config)
        
        try:
            platforms = [Platform.FACEBOOK, Platform.INSTAGRAM] if platform == "both" else [Platform(platform)]
            since = datetime.utcnow() - timedelta(hours=hours)
            
            for plat in platforms:
                console.print(f"\n[bold]{plat.value.upper()} Comments (last {hours}h):[/bold]")
                # Note: Would need post IDs to fetch comments
                console.print("[yellow]Need post IDs to fetch comments. Use 'posts' command first.[/yellow]")
        finally:
            await client.close()
    
    asyncio.run(_reply())


@app.command()
def dms(
    platform: str = typer.Option("both", "--platform", help="facebook, instagram, or both"),
    limit: int = typer.Option(20, "--limit", "-l"),
):
    """List recent DM conversations."""
    async def _dms():
        config = load_config()
        client = get_client(config)
        
        try:
            platforms = [Platform.FACEBOOK, Platform.INSTAGRAM] if platform == "both" else [Platform(platform)]
            
            for plat in platforms:
                console.print(f"\n[bold]{plat.value.upper()} Conversations:[/bold]")
                convos = await client.get_conversations(plat, limit=limit)
                
                if not convos:
                    console.print("  (none)")
                    continue
                
                table = Table()
                table.add_column("ID", style="cyan")
                table.add_column("Participants", style="blue")
                table.add_column("Updated", style="green")
                table.add_column("Unread", style="red")
                
                for c in convos:
                    participants = ", ".join(c.participants[:3])
                    if len(c.participants) > 3:
                        participants += f" +{len(c.participants)-3} more"
                    table.add_row(
                        c.id[:20] + "...",
                        participants,
                        c.updated_time.strftime("%Y-%m-%d %H:%M"),
                        str(c.unread_count),
                    )
                console.print(table)
        finally:
            await client.close()
    
    asyncio.run(_dms())


@app.command()
def reply_dm(
    conversation_id: str = typer.Argument(..., help="Conversation ID"),
    message: str = typer.Argument(..., help="Reply text"),
    platform: str = typer.Option("facebook", "--platform", "-p", help="facebook or instagram"),
):
    """Reply to a DM conversation."""
    async def _reply_dm():
        config = load_config()
        client = get_client(config)
        
        try:
            resp = await client.send_dm(DMReply(
                conversation_id=conversation_id,
                platform=Platform(platform),
                message=message,
            ))
            console.print(f"[green]Sent:[/green] {resp}")
        finally:
            await client.close()
    
    asyncio.run(_reply_dm())


@app.command()
def analytics(
    days: int = typer.Option(30, "--days", "-d", help="Days of history"),
    output: str = typer.Option("analytics.csv", "--output", "-o", help="Output CSV file"),
    format: str = typer.Option("csv", "--format", "-f", help="csv, excel, or gsheets"),
):
    """Fetch insights and export to CSV/Excel/Google Sheets."""
    async def _analytics():
        config = load_config()
        client = get_client(config)
        exporter = AnalyticsExporter(config, client)
        
        try:
            console.print(f"[bold]Fetching {days} days of insights...[/bold]")
            
            page_insights = await exporter.fetch_page_insights(days)
            ig_insights = await exporter.fetch_ig_insights(days)
            
            output_path = Path(output)
            
            if format == "csv":
                exporter.export_csv(page_insights, output_path.with_name(f"page_{output_path.name}"))
                exporter.export_csv(ig_insights, output_path.with_name(f"ig_{output_path.name}"))
                console.print(f"[green]Exported to {output_path.with_name('page_*')} and {output_path.with_name('ig_*')}[/green]")
            
            elif format == "excel":
                exporter.export_excel(page_insights, output_path.with_name(f"page_{output_path.stem}.xlsx"))
                exporter.export_excel(ig_insights, output_path.with_name(f"ig_{output_path.stem}.xlsx"))
                console.print(f"[green]Exported to Excel[/green]")
            
            elif format == "gsheets":
                exporter.export_gsheets(page_insights, "Facebook Page Analytics")
                exporter.export_gsheets(ig_insights, "Instagram Analytics")
                console.print("[green]Exported to Google Sheets[/green]")
            
            # Print summary
            console.print("\n[bold]Page Metrics:[/bold]")
            for m in page_insights.metrics[:5]:
                latest = m.values[-1] if m.values else {}
                console.print(f"  {m.title}: {latest.get('value', 'N/A')}")
            
            console.print("\n[bold]Instagram Metrics:[/bold]")
            for m in ig_insights.metrics[:5]:
                latest = m.values[-1] if m.values else {}
                console.print(f"  {m.title}: {latest.get('value', 'N/A')}")
                
        except GraphAPIError as e:
            console.print(f"[red]API Error: {e}[/red]")
            if e.code == 190:
                console.print("[yellow]Token may be expired. Run 'meta-social token refresh'[/yellow]")
        except Exception as e:
            console.print(f"[red]Failed: {e}[/red]")
        finally:
            await client.close()
    
    asyncio.run(_analytics())


@app.command()
def token(action: str = typer.Argument(..., help="debug or refresh")):
    """Manage access tokens."""
    async def _token():
        config = load_config()
        client = get_client(config)
        
        try:
            if action == "debug":
                info = await client.debug_token()
                console.print(Panel.fit(str(info), title="Token Debug Info"))
            elif action == "refresh":
                new_token = await client.refresh_page_token()
                console.print(f"[green]Refreshed token:[/green] {new_token[:20]}...")
                console.print("[yellow]Update PAGE_ACCESS_TOKEN in .env[/yellow]")
        finally:
            await client.close()
    
    asyncio.run(_token())


@app.command()
def daemon():
    """Run scheduler daemon (checks jobs every minute)."""
    config = load_config()
    client = get_client(config)
    scheduler = PostScheduler(config, client, DATA_DIR)
    
    console.print("[bold]Starting scheduler daemon...[/bold]")
    console.print("Press Ctrl+C to stop")
    
    async def run_daemon():
        scheduler.start()
        try:
            # Keep the event loop running
            while True:
                await asyncio.sleep(60)
        except KeyboardInterrupt:
            console.print("\n[yellow]Shutting down...[/yellow]")
        finally:
            scheduler.shutdown()
            await client.close()
    
    asyncio.run(run_daemon())


@app.command()
def setup():
    """Interactive setup wizard."""
    console.print(Panel.fit(
        "[bold]Meta Social Toolkit Setup[/bold]\n\n"
        "This will create a .env file with your credentials.\n"
        "Get tokens from: https://developers.facebook.com/tools/explorer/",
        title="Setup"
    ))
    
    env_path = Path(".env")
    if env_path.exists():
        if not typer.confirm(".env already exists. Overwrite?"):
            return
    
    page_token = typer.prompt("Page Access Token")
    page_id = typer.prompt("Page ID (numeric)")
    ig_id = typer.prompt("Instagram Business Account ID (numeric)")
    app_id = typer.prompt("App ID (optional)", default="")
    app_secret = typer.prompt("App Secret (optional)", default="", hide_input=True)
    user_token = typer.prompt("User Access Token (optional, for auto-refresh)", default="")
    
    content = f"""# Meta Graph API Configuration
PAGE_ACCESS_TOKEN={page_token}
PAGE_ID={page_id}
IG_USER_ID={ig_id}
META_APP_ID={app_id}
META_APP_SECRET={app_secret}
USER_ACCESS_TOKEN={user_token}
TIMEZONE=Asia/Kolkata
"""
    env_path.write_text(content)
    console.print("[green]Created .env[/green]")
    console.print("Run 'meta-social token debug' to verify")


if __name__ == "__main__":
    app()