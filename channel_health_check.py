#!/usr/bin/env python3
"""
Meta Channel Health Monitor
===========================
Checks for:
- Page Quality violations (Facebook)
- Instagram Account Status
- Copyright/Right Manager claims
- Community Standards warnings
- Monetization eligibility
- Page/Account restrictions
"""

import asyncio
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, Any, List, Optional
import sys

sys.path.insert(0, str(Path(__file__).parent))

from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich import box

from src.models.schemas import Config, Platform
from src.api.graph import GraphClient, GraphAPIError

console = Console()

# ============================================================================
# HEALTH CHECK FUNCTIONS
# ============================================================================

async def check_page_quality(client: GraphClient) -> Dict[str, Any]:
    """Check Facebook Page Quality for violations, restrictions, and health."""
    console.print("[cyan]Checking Facebook Page Quality...[/cyan]")
    
    results = {
        "page_quality": {},
        "violations": [],
        "restrictions": {},
        "monetization": {},
        "copyright": {}
    }
    
    try:
        # Page Quality - overall health
        # GET /{page-id}?fields=page_quality,quality_status
        page_data = await client._request("GET", client.config.page_id, params={
            "fields": "page_quality,quality_status,is_published,restrictions,verification_status,category,can_monetize"
        })
        results["page_quality"] = page_data.get("page_quality", {})
        results["quality_status"] = page_data.get("quality_status", "unknown")
        results["is_published"] = page_data.get("is_published", True)
        results["restrictions"] = page_data.get("restrictions", {})
        results["verification_status"] = page_data.get("verification_status", {})
        results["category"] = page_data.get("category", "")
        results["can_monetize"] = page_data.get("can_monetize", False)
        
        # Check for policy violations via Page Quality API
        # This may require Page Quality permission
        try:
            violations = await client._request("GET", f"{client.config.page_id}/page_quality_violations", params={
                "fields": "id,type,description,severity,status,create_time,update_time,appeal_status"
            })
            results["violations"] = violations.get("data", [])
        except GraphAPIError as e:
            if e.code != 100:  # Not "Unsupported get request"
                console.print(f"[yellow]Could not fetch violations: {e}[/yellow]")
            results["violations"] = []
        
        # Check monetization eligibility
        try:
            monetization = await client._request("GET", f"{client.config.page_id}/monetization_eligibility", params={
                "fields": "status,formatted_status,violations"
            })
            results["monetization"] = monetization
        except GraphAPIError as e:
            if e.code != 100:
                console.print(f"[yellow]Could not fetch monetization: {e}[/yellow]")
            results["monetization"] = {}
            
    except Exception as e:
        console.print(f"[red]Page quality check failed: {e}[/red]")
        results["error"] = str(e)
    
    return results


async def check_instagram_account_status(client: GraphClient) -> Dict[str, Any]:
    """Check Instagram Account Status for violations and health."""
    console.print("[cyan]Checking Instagram Account Status...[/cyan]")
    
    results = {
        "account_status": {},
        "violations": [],
        "copyright_claims": [],
        "restrictions": {}
    }
    
    try:
        # Instagram Account Status - requires Instagram Account Status permission
        # GET /{ig-user-id}?fields=account_status,account_type,media_count,username
        ig_data = await client._request("GET", client.config.ig_user_id, params={
            "fields": "id,username,account_type,media_count,account_status,biography,website"
        })
        results["account_info"] = ig_data
        results["account_status"] = ig_data.get("account_status", {})
        
        # Check for content violations
        try:
            violations = await client._request("GET", f"{client.config.ig_user_id}/content_violations", params={
                "fields": "id,violation_type,description,status,create_time,content_id,content_type"
            })
            results["violations"] = violations.get("data", [])
        except GraphAPIError as e:
            if e.code != 100:
                console.print(f"[yellow]Could not fetch IG violations: {e}[/yellow]")
            results["violations"] = []
        
        # Check copyright/rights manager claims
        try:
            copyright = await client._request("GET", f"{client.config.ig_user_id}/copyright_claims", params={
                "fields": "id,status,claim_type,create_time,content_id,owner_name"
            })
            results["copyright_claims"] = copyright.get("data", [])
        except GraphAPIError as e:
            if e.code != 100:
                console.print(f"[yellow]Could not fetch copyright claims: {e}[/yellow]")
            results["copyright_claims"] = []
            
    except Exception as e:
        console.print(f"[red]Instagram status check failed: {e}[/red]")
        results["error"] = str(e)
    
    return results


async def check_page_insights_health(client: GraphClient) -> Dict[str, Any]:
    """Check for unusual drops in metrics that might indicate issues."""
    console.print("[cyan]Checking Page Insights for anomalies...[/cyan]")
    
    results = {
        "reach_drop": False,
        "engagement_drop": False,
        "negative_feedback": 0,
        "page_unlikes": 0
    }
    
    try:
        until = datetime.utcnow()
        since = until - timedelta(days=7)
        
        # Get key metrics for last 7 days
        metrics = [
            "page_impressions", "page_impressions_unique",
            "page_engaged_users", "page_negative_feedback",
            "page_fan_removes", "page_fan_adds"
        ]
        
        for metric in metrics:
            try:
                data = await client._request("GET", f"{client.config.page_id}/insights", params={
                    "metric": metric,
                    "period": "day",
                    "since": int(since.timestamp()),
                    "until": int(until.timestamp())
                })
                # Store for analysis
                results[metric] = data.get("data", [{}])[0].get("values", [])
            except Exception:
                pass
        
        # Analyze trends
        if "page_impressions_unique" in results and results["page_impressions_unique"]:
            values = [v.get("value", 0) for v in results["page_impressions_unique"][-2:]]
            if len(values) == 2 and values[0] > 0:
                drop = (values[0] - values[1]) / values[0] * 100
                if drop > 50:
                    results["reach_drop"] = True
                    results["reach_drop_pct"] = drop
        
        if "page_negative_feedback" in results and results["page_negative_feedback"]:
            latest = results["page_negative_feedback"][-1].get("value", {})
            if isinstance(latest, dict):
                results["negative_feedback"] = latest.get("total", 0)
            else:
                results["negative_feedback"] = latest
                
        if "page_fan_removes" in results and results["page_fan_removes"]:
            latest = results["page_fan_removes"][-1].get("value", 0)
            results["page_unlikes"] = latest
            
    except Exception as e:
        console.print(f"[yellow]Insights health check failed: {e}[/yellow]")
        results["error"] = str(e)
    
    return results


async def check_content_standing(client: GraphClient) -> Dict[str, Any]:
    """Check recent posts for any flags or issues."""
    console.print("[cyan]Checking recent content standing...[/cyan]")
    
    results = {
        "facebook": {"total": 0, "flagged": [], "errors": []},
        "instagram": {"total": 0, "flagged": [], "errors": []}
    }
    
    try:
        # Get recent posts from both platforms
        for platform_name, endpoint in [("facebook", f"{client.config.page_id}/posts"), 
                                         ("instagram", f"{client.config.ig_user_id}/media")]:
            try:
                posts = await client._request("GET", endpoint, params={
                    "fields": "id,created_time,message,permalink_url,status_type",
                    "limit": 20
                })
                
                post_data = posts.get("data", [])
                results[platform_name]["total"] = len(post_data)
                
                # Check each post for insights that might indicate issues
                for post in post_data[:10]:  # Check last 10
                    post_id = post.get("id")
                    try:
                        # Check post-level insights
                        insights = await client._request("GET", f"{post_id}/insights", params={
                            "metric": "post_negative_feedback,post_negative_feedback_unique,post_impressions,post_impressions_unique",
                            "period": "lifetime"
                        })
                        
                        for insight in insights.get("data", []):
                            if "negative_feedback" in insight.get("name", ""):
                                val = insight.get("values", [{}])[0].get("value", 0)
                                if isinstance(val, dict):
                                    total = val.get("total", 0)
                                else:
                                    total = val
                                if total > 5:  # Threshold for concern
                                    results[platform_name]["flagged"].append({
                                        "post_id": post_id,
                                        "metric": insight.get("name"),
                                        "value": total,
                                        "created_time": post.get("created_time"),
                                        "permalink": post.get("permalink_url", "")
                                    })
                    except Exception:
                        pass
                        
            except Exception as e:
                results[platform_name]["errors"].append(str(e))
                
    except Exception as e:
        console.print(f"[yellow]Content standing check failed: {e}[/yellow]")
        results["error"] = str(e)
    
    return results


def display_health_report(fb_results: Dict, ig_results: Dict, insights_results: Dict, content_results: Dict):
    """Display comprehensive health report."""
    
    console.print("\n" + "=" * 70)
    console.print(Panel.fit(
        "[bold]📊 CHANNEL HEALTH REPORT[/bold]\n"
        f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        border_style="blue"
    ))
    
    # Facebook Page Quality
    console.print("\n[bold blue]📘 FACEBOOK PAGE QUALITY[/bold blue]")
    fb_table = Table(show_header=True, header_style="bold blue", box=box.ROUNDED)
    fb_table.add_column("Check", style="cyan")
    fb_table.add_column("Status", style="green")
    fb_table.add_column("Details")
    
    quality = fb_results.get("page_quality", {})
    fb_table.add_row("Quality Status", fb_results.get("quality_status", "Unknown"), str(quality))
    fb_table.add_row("Published", "✅ Yes" if fb_results.get("is_published") else "❌ No", "")
    fb_table.add_row("Can Monetize", "✅ Yes" if fb_results.get("can_monetize") else "❌ No", "")
    fb_table.add_row("Category", fb_results.get("category", "N/A"), "")
    fb_table.add_row("Verification", str(fb_results.get("verification_status", {})), "")
    
    restrictions = fb_results.get("restrictions", {})
    if restrictions:
        fb_table.add_row("Restrictions", "⚠️ Present", str(restrictions))
    else:
        fb_table.add_row("Restrictions", "✅ None", "")
    
    violations = fb_results.get("violations", [])
    if violations:
        fb_table.add_row("Policy Violations", f"❌ {len(violations)} found", "")
        for v in violations[:3]:
            fb_table.add_row("  → " + v.get("type", "Unknown"), 
                           f"Severity: {v.get('severity', 'N/A')}", 
                           v.get("description", "")[:80])
    else:
        fb_table.add_row("Policy Violations", "✅ None", "")
    
    monetization = fb_results.get("monetization", {})
    if monetization:
        fb_table.add_row("Monetization Status", monetization.get("formatted_status", "Unknown"), 
                        str(monetization.get("status", "")))
    
    console.print(fb_table)
    
    # Instagram Account Status
    console.print("\n[bold purple]📸 INSTAGRAM ACCOUNT STATUS[/bold purple]")
    ig_table = Table(show_header=True, header_style="bold purple", box=box.ROUNDED)
    ig_table.add_column("Check", style="cyan")
    ig_table.add_column("Status", style="green")
    ig_table.add_column("Details")
    
    acc_info = ig_results.get("account_info", {})
    ig_table.add_row("Username", f"@{acc_info.get('username', 'N/A')}", "")
    ig_table.add_row("Account Type", acc_info.get("account_type", "N/A"), "")
    ig_table.add_row("Media Count", str(acc_info.get("media_count", 0)), "")
    ig_table.add_row("Account Status", str(ig_results.get("account_status", {})), "")
    
    ig_violations = ig_results.get("violations", [])
    if ig_violations:
        ig_table.add_row("Content Violations", f"❌ {len(ig_violations)} found", "")
        for v in ig_violations[:3]:
            ig_table.add_row("  → " + v.get("violation_type", "Unknown"), 
                           f"Status: {v.get('status', 'N/A')}", 
                           v.get("description", "")[:80])
    else:
        ig_table.add_row("Content Violations", "✅ None", "")
    
    copyright_claims = ig_results.get("copyright_claims", [])
    if copyright_claims:
        ig_table.add_row("Copyright Claims", f"⚠️ {len(copyright_claims)} found", "")
        for c in copyright_claims[:3]:
            ig_table.add_row("  → Claim ID: " + c.get("id", "N/A"), 
                           f"Type: {c.get('claim_type', 'N/A')}", 
                           f"Owner: {c.get('owner_name', 'N/A')}")
    else:
        ig_table.add_row("Copyright Claims", "✅ None", "")
    
    console.print(ig_table)
    
    # Insights Health
    console.print("\n[bold yellow]📈 INSIGHTS HEALTH (Last 7 Days)[/bold yellow]")
    insights_table = Table(show_header=True, header_style="bold yellow", box=box.ROUNDED)
    insights_table.add_column("Metric", style="cyan")
    insights_table.add_column("Status", style="green")
    insights_table.add_column("Value")
    
    if insights_results.get("reach_drop"):
        insights_table.add_row("Reach Drop Alert", f"⚠️ {insights_results.get('reach_drop_pct', 0):.1f}% drop", "Significant reach decline detected")
    else:
        insights_table.add_row("Reach Trend", "✅ Stable", "No significant drop")
    
    neg_feedback = insights_results.get("negative_feedback", 0)
    if neg_feedback > 10:
        insights_table.add_row("Negative Feedback", f"⚠️ {neg_feedback}", "High negative feedback")
    elif neg_feedback > 0:
        insights_table.add_row("Negative Feedback", f"ℹ️ {neg_feedback}", "Some negative feedback")
    else:
        insights_table.add_row("Negative Feedback", "✅ 0", "No negative feedback")
    
    unlikes = insights_results.get("page_unlikes", 0)
    if unlikes > 50:
        insights_table.add_row("Page Unlikes", f"⚠️ {unlikes}", "High unlikes this week")
    elif unlikes > 0:
        insights_table.add_row("Page Unlikes", f"ℹ️ {unlikes}", "Some unlikes")
    else:
        insights_table.add_row("Page Unlikes", "✅ 0", "No unlikes")
    
    console.print(insights_table)
    
    # Content Standing
    console.print("\n[bold magenta]📝 RECENT CONTENT STANDING[/bold magenta]")
    content_table = Table(show_header=True, header_style="bold magenta", box=box.ROUNDED)
    content_table.add_column("Platform", style="cyan")
    content_table.add_column("Posts Checked", style="green")
    content_table.add_column("Flagged Posts", style="red")
    content_table.add_column("Details")
    
    for platform in ["facebook", "instagram"]:
        data = content_results.get(platform, {})
        flagged = data.get("flagged", [])
        errors = data.get("errors", [])
        
        status = "✅ Clean" if not flagged else f"⚠️ {len(flagged)} flagged"
        details = ""
        for f in flagged[:2]:
            details += f"{f['metric']}: {f['value']} | "
        if errors:
            details += f"Errors: {len(errors)}"
        
        content_table.add_row(
            platform.capitalize(),
            str(data.get("total", 0)),
            status,
            details[:100] if details else "All clear"
        )
    
    console.print(content_table)
    
    # Summary
    console.print("\n" + "=" * 70)
    has_issues = (
        len(violations) > 0 or 
        len(ig_violations) > 0 or 
        len(copyright_claims) > 0 or
        insights_results.get("reach_drop") or
        len(content_results.get("facebook", {}).get("flagged", [])) > 0 or
        len(content_results.get("instagram", {}).get("flagged", [])) > 0
    )
    
    if has_issues:
        console.print(Panel.fit(
            "[bold red]⚠️ ISSUES DETECTED[/bold red]\n"
            "Review the flagged items above. Consider:\n"
            "• Appealing violations if incorrect\n"
            "• Removing copyright-claimed content\n"
            "• Reviewing content strategy for negative feedback\n"
            "• Checking Page Quality dashboard in Meta Business Suite",
            border_style="red"
        ))
    else:
        console.print(Panel.fit(
            "[bold green]✅ ALL CLEAR[/bold green]\n"
            "No violations, copyright claims, or significant health issues detected.\n"
            "Channel appears to be in good standing.",
            border_style="green"
        ))


async def main():
    console.print(Panel.fit(
        "[bold]Meta Channel Health Monitor[/bold]\n"
        "Checking Facebook Page & Instagram for violations, copyright, and health issues",
        border_style="blue"
    ))
    
    try:
        config = Config()
        client = GraphClient(config)
        
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            console=console
        ) as progress:
            task1 = progress.add_task("Checking Facebook Page Quality...", total=None)
            fb_results = await check_page_quality(client)
            progress.update(task1, completed=True)
            
            task2 = progress.add_task("Checking Instagram Account Status...", total=None)
            ig_results = await check_instagram_account_status(client)
            progress.update(task2, completed=True)
            
            task3 = progress.add_task("Analyzing Insights Health...", total=None)
            insights_results = await check_page_insights_health(client)
            progress.update(task3, completed=True)
            
            task4 = progress.add_task("Checking Recent Content...", total=None)
            content_results = await check_content_standing(client)
            progress.update(task4, completed=True)
        
        display_health_report(fb_results, ig_results, insights_results, content_results)
        
        await client.close()
        
    except Exception as e:
        console.print(f"[red]Health check failed: {e}[/red]")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(main())