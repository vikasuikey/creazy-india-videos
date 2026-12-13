"""APScheduler-based job queue for scheduled posts and recurring tasks."""

import json
import uuid
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional, List, Callable, Awaitable

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.date import DateTrigger
from apscheduler.triggers.cron import CronTrigger
from apscheduler.jobstores.memory import MemoryJobStore

from src.models.schemas import PostRequest, ScheduledJob, Platform, Config
from src.api.graph import GraphClient


class PostScheduler:
    def __init__(self, config: Config, graph_client: GraphClient, data_dir: Path):
        self.config = config
        self.graph = graph_client
        self.data_dir = data_dir
        self.data_dir.mkdir(parents=True, exist_ok=True)
        
        self.scheduler = AsyncIOScheduler(
            jobstores={"default": MemoryJobStore()},
            timezone=config.timezone,
        )
        self._load_jobs()

    def _load_jobs(self):
        jobs_file = self.data_dir / "scheduled_jobs.json"
        if jobs_file.exists():
            try:
                jobs_data = json.loads(jobs_file.read_text())
                for job_data in jobs_data:
                    job = ScheduledJob(**job_data)
                    if job.enabled and job.next_run > datetime.utcnow():
                        self._schedule_job(job)
            except Exception as e:
                print(f"Failed to load scheduled jobs: {e}")

    def _save_jobs(self, jobs: List[ScheduledJob]):
        jobs_file = self.data_dir / "scheduled_jobs.json"
        jobs_data = [job.model_dump(mode="json") for job in jobs]
        jobs_file.write_text(json.dumps(jobs_data, indent=2, default=str))

    def _get_jobs_from_scheduler(self) -> List[ScheduledJob]:
        jobs = []
        for job in self.scheduler.get_jobs():
            if job.id.startswith("post_"):
                job_data = job.kwargs.get("job_data")
                if job_data:
                    jobs.append(ScheduledJob(**job_data))
        return jobs

    def _schedule_job(self, job: ScheduledJob):
        trigger = DateTrigger(run_date=job.next_run, timezone=self.config.timezone)
        
        self.scheduler.add_job(
            self._execute_post,
            trigger=trigger,
            id=f"post_{job.id}",
            kwargs={"job_data": job.model_dump(mode="json")},
            replace_existing=True,
        )

    async def _execute_post(self, job_data: dict):
        job = ScheduledJob(**job_data)
        try:
            results = await self.graph.publish_post(job.post_request)
            for r in results:
                print(f"[{datetime.utcnow()}] Posted to {r.platform.value}: {r.id} ({r.status.value})")
        except Exception as e:
            print(f"[{datetime.utcnow()}] Failed to execute scheduled post {job.id}: {e}")

    def add_job(self, request: PostRequest, run_time: datetime, recurrence: Optional[str] = None) -> ScheduledJob:
        job = ScheduledJob(
            id=str(uuid.uuid4())[:8],
            post_request=request,
            next_run=run_time,
            recurrence=recurrence,
        )
        self._schedule_job(job)
        
        all_jobs = self._get_jobs_from_scheduler() + [job]
        self._save_jobs(all_jobs)
        return job

    def add_recurring_job(self, request: PostRequest, cron_expr: str, start_time: Optional[datetime] = None) -> ScheduledJob:
        if start_time is None:
            start_time = datetime.utcnow() + timedelta(minutes=1)
        
        job = ScheduledJob(
            id=str(uuid.uuid4())[:8],
            post_request=request,
            next_run=start_time,
            recurrence=cron_expr,
        )
        
        trigger = CronTrigger.from_crontab(cron_expr, timezone=self.config.timezone)
        self.scheduler.add_job(
            self._execute_recurring_post,
            trigger=trigger,
            id=f"recurring_{job.id}",
            kwargs={"job_data": job.model_dump(mode="json")},
            replace_existing=True,
        )
        
        all_jobs = self._get_jobs_from_scheduler() + [job]
        self._save_jobs(all_jobs)
        return job

    async def _execute_recurring_post(self, job_data: dict):
        job = ScheduledJob(**job_data)
        try:
            results = await self.graph.publish_post(job.post_request)
            for r in results:
                print(f"[{datetime.utcnow()}] Recurring post to {r.platform.value}: {r.id} ({r.status.value})")
        except Exception as e:
            print(f"[{datetime.utcnow()}] Failed recurring post {job.id}: {e}")

    def remove_job(self, job_id: str) -> bool:
        try:
            self.scheduler.remove_job(f"post_{job_id}")
            self.scheduler.remove_job(f"recurring_{job_id}")
            
            jobs = self._get_jobs_from_scheduler()
            jobs = [j for j in jobs if j.id != job_id]
            self._save_jobs(jobs)
            return True
        except Exception:
            return False

    def list_jobs(self) -> List[ScheduledJob]:
        return self._get_jobs_from_scheduler()

    def start(self):
        self.scheduler.start()

    def shutdown(self):
        self.scheduler.shutdown()


class CommentMonitor:
    """Monitor and auto-reply to new comments."""
    
    def __init__(self, config: Config, graph_client: GraphClient, data_dir: Path):
        self.config = config
        self.graph = graph_client
        self.data_dir = data_dir
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.scheduler = AsyncIOScheduler(timezone=config.timezone)
        self._auto_reply_rules: List[tuple[str, str, Callable[[Comment], Awaitable[bool]]]] = []

    def add_auto_reply_rule(
        self,
        platform: Platform,
        keyword: str,
        reply_text: str,
        condition: Optional[Callable[[Comment], Awaitable[bool]]] = None
    ):
        self._auto_reply_rules.append((platform.value, keyword.lower(), reply_text, condition))

    async def check_comments(self, hours_back: int = 1):
        since = datetime.utcnow() - timedelta(hours=hours_back)
        
        for platform in [Platform.FACEBOOK, Platform.INSTAGRAM]:
            # Would need to track which posts to monitor
            # For now, this is a placeholder
            pass

    def start(self, interval_minutes: int = 5):
        self.scheduler.add_job(
            self.check_comments,
            "interval",
            minutes=interval_minutes,
            id="comment_monitor",
        )
        self.scheduler.start()

    def shutdown(self):
        self.scheduler.shutdown()