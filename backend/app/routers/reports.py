from pathlib import Path
from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Report
from app.schemas import ReportGenerateRequest, ReportOut
from app.security import require_admin_access
from app.services.reporting import generate_report, render_performance_chart_png

router = APIRouter(prefix="/api/reports", tags=["Reports"])


@router.get("", response_model=list[ReportOut])
def list_reports(db: Session = Depends(get_db)) -> list[Report]:
    return db.query(Report).order_by(Report.created_at.desc(), Report.id.desc()).limit(50).all()


@router.post("/generate", response_model=ReportOut, status_code=status.HTTP_201_CREATED, dependencies=[Depends(require_admin_access)])
def create_report(payload: ReportGenerateRequest, db: Session = Depends(get_db)) -> Report:
    return generate_report(
        db=db,
        report_type=payload.report_type,
        title=payload.title,
        time_range_hours=payload.time_range_hours,
    )


@router.get("/chart.png")
def get_performance_chart(
    hours: int = Query(default=24, ge=1, le=168),
    db: Session = Depends(get_db),
) -> Response:
    png_bytes = render_performance_chart_png(db, hours=hours)
    return Response(content=png_bytes, media_type="image/png")


@router.get("/{report_id}/download")
def download_report(report_id: int, db: Session = Depends(get_db)) -> FileResponse:
    report = db.query(Report).filter(Report.id == report_id).first()
    if not report:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Report not found.")
    path = Path(report.file_path)
    if not path.exists():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Report file missing from disk.")
    media_type = "text/csv" if report.report_type == "csv" else "application/pdf"
    return FileResponse(path=str(path), media_type=media_type, filename=report.file_name)
