from datetime import date
from io import StringIO
from typing import Literal

import pandas as pd
from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import PlainTextResponse, Response

from app.core.config import settings
from app.services.report_service import _load_traffic_frame, build_summary_report

router = APIRouter(prefix="/reports", tags=["reports"])


@router.get("/summary")
def summary(
    from_date: date | None = Query(default=None, alias="from"),
    to_date: date | None = Query(default=None, alias="to"),
    output_format: Literal["json", "csv", "md"] = Query(default="json", alias="format"),
):
    if from_date is None and to_date is None:
        report = build_summary_report()
    else:
        frame = _load_traffic_frame()
        if from_date:
            frame = frame[frame["timestamp"] >= pd.Timestamp(from_date)]
        if to_date:
            frame = frame[frame["timestamp"] < pd.Timestamp(to_date) + pd.Timedelta(days=1)]
        report = build_summary_report_for_frame(frame)

    if output_format == "json":
        return report
    if output_format == "csv":
        output = StringIO()
        pd.DataFrame([report]).to_csv(output, index=False)
        return Response(output.getvalue(), media_type="text/csv", headers={"Content-Disposition": "attachment; filename=flowcast-summary.csv"})
    lines = ["# FlowCast summary", ""] + [f"- {key.replace('_', ' ').title()}: {value}" for key, value in report.items()]
    return PlainTextResponse("\n".join(lines) + "\n", media_type="text/markdown")


def build_summary_report_for_frame(frame: pd.DataFrame) -> dict[str, object]:
    if frame.empty:
        return {"roads": 0, "samples": 0, "average_volume": 0.0, "average_speed": 0.0, "from": None, "to": None}
    return {
        "roads": int(frame["road_id"].nunique()),
        "samples": int(len(frame)),
        "average_volume": round(float(frame["traffic_volume"].mean()), 2),
        "average_speed": round(float(frame["avg_speed"].mean()), 2),
        "from": frame["timestamp"].min().isoformat(),
        "to": frame["timestamp"].max().isoformat(),
    }


@router.get("/data-quality")
def data_quality() -> dict[str, str]:
    path = settings.PROJECT_ROOT / "reports" / "data_quality.md"
    if not path.exists():
        raise HTTPException(status_code=404, detail="Data quality report has not been generated yet.")
    return {"report": path.read_text(encoding="utf-8")}
