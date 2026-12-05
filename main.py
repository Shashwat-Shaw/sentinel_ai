"""Sentinel AI command line (spec 6.1).

  python main.py analyze --job ID    run one analysis job (used by the dashboard)
  python main.py dashboard           not implemented yet

Exit codes: 0 job DONE or CANCELLED, 1 job FAILED, 2 bad input (no such job,
video file missing, command not implemented).
"""
import argparse
import os
import sys

from config.settings import Settings
from database.storage import Storage


def video_path_for(settings: Settings, job: dict) -> str:
    """Convention (spec Section 11): data/videos/<job_id>/<video_name>."""
    return os.path.join(settings.data_dir, "videos", str(job["id"]), job["video_name"])


def analyze(job_id: int, settings: Settings = None) -> int:
    settings = settings or Settings()
    with Storage(settings.db_path) as storage:
        job = storage.get_job(job_id)
        if job is None:
            print(f"error: no job with id {job_id}", file=sys.stderr)
            return 2
        path = video_path_for(settings, job)
        if not os.path.isfile(path):
            storage.set_status(job_id, "FAILED", error=f"video file not found: {path}")
            print(f"error: video file not found: {path}", file=sys.stderr)
            return 2
        from core.pipeline import PipelineRunner  # lazy: keeps --help fast
        try:
            res = PipelineRunner(storage, settings).run(job_id, path)
        except Exception as e:  # the runner has already marked the job FAILED
            print(f"job {job_id} FAILED: {type(e).__name__}: {e}", file=sys.stderr)
            return 1
        state = "CANCELLED" if res["cancelled"] else "DONE"
        print(f"job {job_id} {state}: {res['frames']} frames, {res['track_points']} track points")
        if res["warning"]:
            print(res["warning"])
        return 0


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="main.py")
    sub = parser.add_subparsers(dest="command", required=True)
    a = sub.add_parser("analyze", help="run one analysis job")
    a.add_argument("--job", type=int, required=True, help="job id in the database")
    sub.add_parser("dashboard", help="not implemented yet")
    args = parser.parse_args(argv)
    if args.command == "analyze":
        return analyze(args.job)
    print("dashboard is not implemented yet", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
