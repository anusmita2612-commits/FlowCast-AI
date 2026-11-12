from __future__ import annotations

from pathlib import Path

from pipeline.ingest import load_raw_frames, summarize_quality, write_quality_report
from pipeline.train_models import run_benchmark


def run_pipeline() -> dict[str, object]:
    """Load the source files and materialize a data-quality summary from the real Northline Corridor inputs."""
    base_dir = Path(__file__).resolve().parents[2] / "data" / "raw"
    frames = load_raw_frames(base_dir)
    summary = summarize_quality(frames)
    report_path = Path(__file__).resolve().parents[2] / "reports" / "data_quality.md"
    write_quality_report(report_path, summary)
    benchmark = run_benchmark()
    return {"status": "ok", "summary": summary, "benchmark": benchmark, "report": str(report_path)}


if __name__ == "__main__":
    print(run_pipeline())
