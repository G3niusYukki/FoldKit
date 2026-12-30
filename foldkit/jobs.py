from __future__ import annotations

import secrets
import threading
import time
import traceback
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Callable


@dataclass
class Job:
    id: str
    kind: str
    title: str
    status: str = "queued"
    progress: int = 0
    message: str = "排队中"
    logs: list[dict[str, str]] = field(default_factory=list)
    result: dict[str, Any] | None = None
    error: str | None = None
    created_at: float = field(default_factory=time.time)
    started_at: float | None = None
    finished_at: float | None = None
    _lock: threading.Lock = field(default_factory=threading.Lock, repr=False)

    def log(self, text: str, level: str = "info") -> None:
        with self._lock:
            self.logs.append({"at": datetime.now().strftime("%H:%M:%S"), "text": text, "level": level})
            if len(self.logs) > 500:
                self.logs = self.logs[-400:]

    def update(self, *, progress: int | None = None, message: str | None = None) -> None:
        with self._lock:
            if progress is not None:
                self.progress = max(0, min(100, int(progress)))
            if message is not None:
                self.message = message

    def public(self) -> dict[str, Any]:
        with self._lock:
            return {
                "id": self.id,
                "kind": self.kind,
                "title": self.title,
                "status": self.status,
                "progress": self.progress,
                "message": self.message,
                "logs": list(self.logs),
                "result": self.result,
                "error": self.error,
                "created_at": self.created_at,
                "started_at": self.started_at,
                "finished_at": self.finished_at,
            }


class JobManager:
    def __init__(self, max_workers: int = 1) -> None:
        self._executor = ThreadPoolExecutor(max_workers=max_workers, thread_name_prefix="foldkit-job")
        self._jobs: dict[str, Job] = {}
        self._order: list[str] = []
        self._lock = threading.Lock()

    def start(self, kind: str, title: str, operation: Callable[[Job], dict[str, Any] | None]) -> Job:
        job = Job(id=secrets.token_hex(5), kind=kind, title=title)
        with self._lock:
            self._jobs[job.id] = job
            self._order.append(job.id)
            while len(self._order) > 40:
                oldest = self._order.pop(0)
                self._jobs.pop(oldest, None)
        self._executor.submit(self._run, job, operation)
        return job

    def _run(self, job: Job, operation: Callable[[Job], dict[str, Any] | None]) -> None:
        job.status = "running"
        job.started_at = time.time()
        job.update(message="正在执行")
        try:
            result = operation(job) or {}
            job.result = result
            job.status = "success"
            job.progress = 100
            job.message = str(result.get("summary") or "完成")
            job.log(job.message, "success")
        except Exception as exc:  # noqa: BLE001 - job errors are user-facing
            job.status = "error"
            job.error = str(exc) or "操作失败"
            job.message = "操作没有完成"
            job.log(job.error, "error")
            try:
                from .config import ensure_runtime_dir

                path = ensure_runtime_dir() / "last-error.log"
                path.write_text(traceback.format_exc(), encoding="utf-8")
            except OSError:
                pass
        finally:
            job.finished_at = time.time()

    def get(self, job_id: str) -> Job | None:
        with self._lock:
            return self._jobs.get(job_id)

    def wait(self, job_id: str, timeout: float = 60) -> Job | None:
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            job = self.get(job_id)
            if job and job.status in ("success", "error"):
                return job
            time.sleep(0.05)
        return self.get(job_id)

    def recent(self, limit: int = 4) -> list[dict[str, Any]]:
        with self._lock:
            ids = list(reversed(self._order))[:limit]
            return [self._jobs[job_id].public() for job_id in ids if job_id in self._jobs]

    def active(self) -> list[dict[str, Any]]:
        return [item for item in self.recent(20) if item["status"] in ("queued", "running")]

    def shutdown(self) -> None:
        self._executor.shutdown(wait=False, cancel_futures=True)
