"""Checks for database/storage.py (jobs and track_points). Run: python -m tests.test_storage"""
import sqlite3
import tempfile
from pathlib import Path

from database.storage import Storage

passed = 0


def check(name, condition):
    global passed
    if not condition:
        raise AssertionError(f"FAILED: {name}")
    passed += 1
    print(f"ok  {name}")


with tempfile.TemporaryDirectory() as tmp:
    db_path = str(Path(tmp) / "sub" / "dir" / "test.sqlite")

    with Storage(db_path) as st:
        check("parent folders created", Path(db_path).exists())
        mode = st._conn.execute("PRAGMA journal_mode").fetchone()[0]
        check("WAL mode on", mode.lower() == "wal")

        check("missing job returns None", st.get_job(999) is None)
        jid = st.create_job("clip.mp4", settings_json="{}", scene_config_path=None)
        job = st.get_job(jid)
        check("new job is QUEUED with progress 0", job["status"] == "QUEUED" and job["progress"] == 0.0)
        check("new job has created_at and no started_at", job["created_at"] and job["started_at"] is None)

        st.set_pid(jid, 4242)
        st.set_run_info(jid, stride=3, processed_fps=10.0)
        job = st.get_job(jid)
        check("pid stored", job["pid"] == 4242)
        check("run info stored", job["stride"] == 3 and job["processed_fps"] == 10.0)

        st.set_status(jid, "RUNNING")
        job = st.get_job(jid)
        check("RUNNING sets started_at", job["status"] == "RUNNING" and job["started_at"] is not None)

        st.update_progress(jid, 0.4)
        check("progress stored", st.get_job(jid)["progress"] == 0.4)
        st.update_progress(jid, 7)
        check("progress clamped high", st.get_job(jid)["progress"] == 1.0)
        st.update_progress(jid, -3)
        check("progress clamped low", st.get_job(jid)["progress"] == 0.0)

        st.set_status(jid, "FAILED", error="boom")
        job = st.get_job(jid)
        check("FAILED stores error and finished_at",
              job["status"] == "FAILED" and job["error"] == "boom" and job["finished_at"] is not None)

        try:
            st.set_status(jid, "BOGUS")
            check("unknown status rejected", False)
        except ValueError:
            check("unknown status rejected", True)

        check("empty batch writes 0", st.add_track_points(jid, []) == 0)
        rows = [
            (2, 0.2, 10.0, 20.0, 30.0, 90.0, "UNKNOWN"),
            (1, 0.1, 11.0, 21.0, 31.0, 91.0, "UNKNOWN"),
            (1, 0.2, 12.0, 22.0, 32.0, 92.0, "UNKNOWN"),
        ]
        check("batch writes 3", st.add_track_points(jid, rows) == 3)
        all_rows = st.get_track_points(jid)
        check("all rows read back", len(all_rows) == 3)
        check("ordered by t then track_id",
              [(r["t"], r["track_id"]) for r in all_rows] == [(0.1, 1), (0.2, 1), (0.2, 2)])
        t1 = st.get_track_points(jid, track_id=1)
        check("filter by track", len(t1) == 2 and all(r["track_id"] == 1 for r in t1))
        check("values preserved", t1[0]["x"] == 11.0 and t1[0]["box_h"] == 91.0 and t1[0]["posture"] == "UNKNOWN")

        other = st.create_job("other.mp4")
        check("other job has no points", st.get_track_points(other) == [])

        # A second connection (like the dashboard) can read what the writer committed.
        reader = sqlite3.connect(db_path)
        n = reader.execute("SELECT COUNT(*) FROM track_points WHERE job_id = ?", (jid,)).fetchone()[0]
        reader.close()
        check("second connection reads committed rows", n == 3)

        # Cancel flag (Step 23): the dashboard sets it, the pipeline reads it.
        check("new job is not cancel-requested",
              st.get_job(jid)["cancel_requested"] == 0 and st.is_cancel_requested(jid) is False)
        st.request_cancel(jid)
        check("request_cancel sets the flag", st.is_cancel_requested(jid) is True)
        check("other job unaffected by cancel", st.is_cancel_requested(other) is False)
        check("unknown job is not cancel-requested", st.is_cancel_requested(999) is False)

# Migration: a database made before Step 23 has no cancel_requested column.
with tempfile.TemporaryDirectory() as tmp:
    old_path = str(Path(tmp) / "old.sqlite")
    old = sqlite3.connect(old_path)
    old.execute("CREATE TABLE jobs (id INTEGER PRIMARY KEY AUTOINCREMENT, video_name TEXT NOT NULL,"
                " status TEXT NOT NULL, progress REAL NOT NULL DEFAULT 0.0, pid INTEGER,"
                " created_at TEXT NOT NULL, started_at TEXT, finished_at TEXT, error TEXT,"
                " settings_json TEXT, scene_config_path TEXT, stride INTEGER, processed_fps REAL)")
    old.execute("INSERT INTO jobs (video_name, status, created_at) VALUES ('old.mp4', 'DONE', 'x')")
    old.commit()
    old.close()
    with Storage(old_path) as st2:
        check("migration adds the column, old job reads as not cancelled",
              st2.get_job(1)["cancel_requested"] == 0 and st2.is_cancel_requested(1) is False)
        st2.request_cancel(1)
        check("migrated database accepts a cancel request", st2.is_cancel_requested(1) is True)
    with Storage(old_path) as st3:
        check("opening a migrated database again does not fail", st3.get_job(1) is not None)

print(f"\nall {passed} checks passed")
