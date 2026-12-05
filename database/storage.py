"""SQLite storage (spec Section 11).

Step 20 scope: the jobs and track_points tables only. The analysis process is
the single writer during a job; the dashboard opens its own connection and reads.
Progress is a fraction from 0.0 to 1.0 (offline analysis progress, never "live").
"""
import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Iterable, Optional

JOB_STATUSES = ("QUEUED", "RUNNING", "DONE", "FAILED", "CANCELLED")
_FINISHED_STATUSES = ("DONE", "FAILED", "CANCELLED")

_SCHEMA = """
CREATE TABLE IF NOT EXISTS jobs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    video_name TEXT NOT NULL,
    status TEXT NOT NULL,
    progress REAL NOT NULL DEFAULT 0.0,
    pid INTEGER,
    created_at TEXT NOT NULL,
    started_at TEXT,
    finished_at TEXT,
    error TEXT,
    settings_json TEXT,
    scene_config_path TEXT,
    stride INTEGER,
    processed_fps REAL,
    cancel_requested INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS track_points (
    job_id INTEGER NOT NULL,
    track_id INTEGER NOT NULL,
    t REAL NOT NULL,
    x REAL NOT NULL,
    y REAL NOT NULL,
    box_w REAL NOT NULL,
    box_h REAL NOT NULL,
    posture TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_track_points_job_t ON track_points (job_id, t);
CREATE INDEX IF NOT EXISTS idx_track_points_job_track ON track_points (job_id, track_id);
"""


def _now() -> str:
    return datetime.now().isoformat(timespec="seconds")


class Storage:
    def __init__(self, db_path: str, busy_timeout_ms: int = 5000):
        path = Path(db_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        self.db_path = str(path)
        self._conn = sqlite3.connect(self.db_path, timeout=busy_timeout_ms / 1000.0)
        self._conn.row_factory = sqlite3.Row
        self._conn.execute("PRAGMA journal_mode=WAL")
        self._conn.execute(f"PRAGMA busy_timeout={int(busy_timeout_ms)}")
        self._conn.executescript(_SCHEMA)
        # A database made before Step 23 has no cancel_requested column.
        cols = [r["name"] for r in self._conn.execute("PRAGMA table_info(jobs)")]
        if "cancel_requested" not in cols:
            self._conn.execute(
                "ALTER TABLE jobs ADD COLUMN cancel_requested INTEGER NOT NULL DEFAULT 0")
        self._conn.commit()

    def close(self) -> None:
        self._conn.close()

    def __enter__(self) -> "Storage":
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        self.close()

    # ---- jobs ----

    def create_job(self, video_name: str, settings_json: Optional[str] = None,
                   scene_config_path: Optional[str] = None) -> int:
        cur = self._conn.execute(
            "INSERT INTO jobs (video_name, status, progress, created_at, settings_json, scene_config_path)"
            " VALUES (?, 'QUEUED', 0.0, ?, ?, ?)",
            (video_name, _now(), settings_json, scene_config_path),
        )
        self._conn.commit()
        return int(cur.lastrowid)

    def get_job(self, job_id: int) -> Optional[dict]:
        row = self._conn.execute("SELECT * FROM jobs WHERE id = ?", (job_id,)).fetchone()
        return dict(row) if row else None

    def set_status(self, job_id: int, status: str, error: Optional[str] = None) -> None:
        if status not in JOB_STATUSES:
            raise ValueError(f"unknown job status: {status!r}")
        if status == "RUNNING":
            self._conn.execute(
                "UPDATE jobs SET status = ?, started_at = ? WHERE id = ?",
                (status, _now(), job_id))
        elif status in _FINISHED_STATUSES:
            self._conn.execute(
                "UPDATE jobs SET status = ?, finished_at = ?, error = ? WHERE id = ?",
                (status, _now(), error, job_id))
        else:
            self._conn.execute("UPDATE jobs SET status = ? WHERE id = ?", (status, job_id))
        self._conn.commit()

    def update_progress(self, job_id: int, progress: float) -> None:
        progress = min(1.0, max(0.0, float(progress)))
        self._conn.execute("UPDATE jobs SET progress = ? WHERE id = ?", (progress, job_id))
        self._conn.commit()

    def set_pid(self, job_id: int, pid: int) -> None:
        self._conn.execute("UPDATE jobs SET pid = ? WHERE id = ?", (pid, job_id))
        self._conn.commit()

    def set_run_info(self, job_id: int, stride: int, processed_fps: float) -> None:
        self._conn.execute(
            "UPDATE jobs SET stride = ?, processed_fps = ? WHERE id = ?",
            (stride, processed_fps, job_id))
        self._conn.commit()

    # ---- track_points ----

    def add_track_points(self, job_id: int, rows: Iterable[tuple]) -> int:
        """Batched insert. Each row: (track_id, t, x, y, box_w, box_h, posture_text).
        Returns the number of rows written."""
        data = [(job_id, *r) for r in rows]
        if not data:
            return 0
        self._conn.executemany(
            "INSERT INTO track_points (job_id, track_id, t, x, y, box_w, box_h, posture)"
            " VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            data,
        )
        self._conn.commit()
        return len(data)

    def get_track_points(self, job_id: int, track_id: Optional[int] = None) -> list[dict]:
        if track_id is None:
            cur = self._conn.execute(
                "SELECT * FROM track_points WHERE job_id = ? ORDER BY t, track_id", (job_id,))
        else:
            cur = self._conn.execute(
                "SELECT * FROM track_points WHERE job_id = ? AND track_id = ? ORDER BY t",
                (job_id, track_id))
        return [dict(r) for r in cur.fetchall()]

    def request_cancel(self, job_id: int) -> None:
        """Dashboard side: ask a job to stop. The pipeline only reads the flag."""
        self._conn.execute("UPDATE jobs SET cancel_requested = 1 WHERE id = ?", (job_id,))
        self._conn.commit()

    def is_cancel_requested(self, job_id: int) -> bool:
        """Pipeline side: True if a cancel was requested. Unknown job gives False."""
        row = self._conn.execute(
            "SELECT cancel_requested FROM jobs WHERE id = ?", (job_id,)).fetchone()
        return bool(row["cancel_requested"]) if row else False
