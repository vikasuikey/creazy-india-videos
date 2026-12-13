"""Analytics fetching and export to CSV/Google Sheets."""

import csv
import json
from datetime import datetime, timedelta
from pathlib import Path
from typing import List, Dict, Any, Optional

import pandas as pd

from src.models.schemas import PageInsights, IGInsights, InsightsMetric, Config
from src.api.graph import GraphClient


# Default metrics to fetch (validated for Graph API v27.0+)
# Note: Many metrics require minimum page size/activity threshold
DEFAULT_PAGE_METRICS = [
    "page_post_engagements",
    "page_video_views",
]

DEFAULT_IG_METRICS = [
    "impressions",
    "reach",
    "profile_views",
    "follower_count",
    "email_contacts",
    "phone_call_clicks",
    "text_message_clicks",
    "get_directions_clicks",
    "website_clicks",
    "media_count",
]


class AnalyticsExporter:
    def __init__(self, config: Config, graph_client: GraphClient):
        self.config = config
        self.graph = graph_client
        self.gsheets_client = None
        self._init_gsheets()

    def _init_gsheets(self):
        if self.config.google_service_account_json and self.config.google_sheet_id:
            try:
                import gspread
                from google.oauth2.service_account import Credentials
                
                scopes = [
                    "https://www.googleapis.com/auth/spreadsheets",
                    "https://www.googleapis.com/auth/drive",
                ]
                creds = Credentials.from_service_account_file(
                    self.config.google_service_account_json, scopes=scopes
                )
                self.gsheets_client = gspread.authorize(creds)
            except Exception as e:
                print(f"Google Sheets init failed: {e}")

    async def fetch_page_insights(
        self,
        days: int = 30,
        metrics: Optional[List[str]] = None,
        period: str = "day"
    ) -> PageInsights:
        until = datetime.utcnow()
        since = until - timedelta(days=days)
        metrics = metrics or DEFAULT_PAGE_METRICS
        
        # Fetch metrics one by one to handle invalid metrics gracefully
        all_insights = []
        for metric in metrics:
            try:
                result = await self.graph.get_page_insights([metric], since, until, period)
                all_insights.extend(result.metrics)
            except Exception as e:
                print(f"Warning: Failed to fetch metric '{metric}': {e}")
        
        return PageInsights(
            page_id=self.config.page_id,
            period_start=since,
            period_end=until,
            metrics=all_insights,
        )

    async def fetch_ig_insights(
        self,
        days: int = 30,
        metrics: Optional[List[str]] = None,
        period: str = "day"
    ) -> IGInsights:
        until = datetime.utcnow()
        since = until - timedelta(days=days)
        metrics = metrics or DEFAULT_IG_METRICS
        
        # Fetch metrics one by one to handle permission errors gracefully
        all_insights = []
        for metric in metrics:
            try:
                result = await self.graph.get_ig_insights([metric], since, until, period)
                all_insights.extend(result.metrics)
            except Exception as e:
                print(f"Warning: Failed to fetch IG metric '{metric}': {e}")
        
        return IGInsights(
            ig_user_id=self.config.ig_user_id,
            period_start=since,
            period_end=until,
            metrics=all_insights,
        )

    def insights_to_dataframe(self, insights: PageInsights | IGInsights) -> pd.DataFrame:
        rows = []
        for metric in insights.metrics:
            for value in metric.values:
                row = {
                    "metric": metric.name,
                    "title": metric.title,
                    "description": metric.description,
                    "period": metric.period,
                    "end_time": value.get("end_time"),
                    "value": value.get("value"),
                }
                rows.append(row)
        
        df = pd.DataFrame(rows)
        if not df.empty and "end_time" in df.columns:
            df["end_time"] = pd.to_datetime(df["end_time"])
            df = df.sort_values(["metric", "end_time"])
        return df

    def export_csv(self, insights: PageInsights | IGInsights, output_path: Path) -> Path:
        df = self.insights_to_dataframe(insights)
        df.to_csv(output_path, index=False)
        return output_path

    def export_excel(self, insights: PageInsights | IGInsights, output_path: Path) -> Path:
        df = self.insights_to_dataframe(insights)
        df.to_excel(output_path, index=False)
        return output_path

    def export_gsheets(self, insights: PageInsights | IGInsights, worksheet_name: str = "Analytics") -> bool:
        if not self.gsheets_client or not self.config.google_sheet_id:
            print("Google Sheets not configured")
            return False
        
        try:
            df = self.insights_to_dataframe(insights)
            sheet = self.gsheets_client.open_by_key(self.config.google_sheet_id)
            
            try:
                ws = sheet.worksheet(worksheet_name)
                ws.clear()
            except gspread.WorksheetNotFound:
                ws = sheet.add_worksheet(title=worksheet_name, rows=1000, cols=20)
            
            # Write headers + data
            ws.update([df.columns.values.tolist()] + df.values.tolist())
            return True
        except Exception as e:
            print(f"Google Sheets export failed: {e}")
            return False

    async def generate_report(
        self,
        days: int = 30,
        output_dir: Optional[Path] = None,
        formats: List[str] = None
    ) -> Dict[str, Path]:
        formats = formats or ["csv"]
        output_dir = output_dir or Path("reports")
        output_dir.mkdir(parents=True, exist_ok=True)
        
        timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
        results = {}
        
        # Fetch both
        page_insights = await self.fetch_page_insights(days)
        ig_insights = await self.fetch_ig_insights(days)
        
        for fmt in formats:
            if fmt == "csv":
                page_path = output_dir / f"page_insights_{timestamp}.csv"
                ig_path = output_dir / f"ig_insights_{timestamp}.csv"
                self.export_csv(page_insights, page_path)
                self.export_csv(ig_insights, ig_path)
                results["page_csv"] = page_path
                results["ig_csv"] = ig_path
            
            elif fmt == "excel":
                page_path = output_dir / f"page_insights_{timestamp}.xlsx"
                ig_path = output_dir / f"ig_insights_{timestamp}.xlsx"
                self.export_excel(page_insights, page_path)
                self.export_excel(ig_insights, ig_path)
                results["page_excel"] = page_path
                results["ig_excel"] = ig_path
            
            elif fmt == "gsheets":
                self.export_gsheets(page_insights, "Facebook Page Analytics")
                self.export_gsheets(ig_insights, "Instagram Analytics")
                results["gsheets"] = True
        
        return results


class PostPerformanceTracker:
    """Track performance of published posts over time."""
    
    def __init__(self, config: Config, graph_client: GraphClient, data_dir: Path):
        self.config = config
        self.graph = graph_client
        self.data_dir = data_dir
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.posts_file = data_dir / "post_performance.json"

    def _load_posts(self) -> List[Dict[str, Any]]:
        if self.posts_file.exists():
            return json.loads(self.posts_file.read_text())
        return []

    def _save_posts(self, posts: List[Dict[str, Any]]):
        self.posts_file.write_text(json.dumps(posts, indent=2, default=str))

    def record_post(self, post_id: str, platform: str, content: str, media_count: int = 0):
        posts = self._load_posts()
        posts.append({
            "post_id": post_id,
            "platform": platform,
            "content_preview": content[:100],
            "media_count": media_count,
            "created_at": datetime.utcnow().isoformat(),
            "metrics_history": [],
        })
        self._save_posts(posts)

    async def update_metrics(self, post_id: str, platform: str):
        # Fetch post insights from Graph API
        # This would need specific post-level metrics
        pass

    def get_performance_df(self) -> pd.DataFrame:
        posts = self._load_posts()
        if not posts:
            return pd.DataFrame()
        return pd.DataFrame(posts)