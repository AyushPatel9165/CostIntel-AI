from typing import List, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.responses import FileResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_roles
from app.core.database import get_db
from app.models.project import Project
from app.models.report import ProjectReport
from app.models.user import User, UserRole
from app.schemas.report import ProjectReportResponse, ReportCreateRequest
from app.services.audit import record_audit_log
from app.services.report_service import create_and_store_report, resolve_report_path

router = APIRouter(tags=["reports"])


def _get_org_project(db: Session, project_id: UUID, org_id: UUID) -> Project:
    project = db.scalar(
        select(Project).where(
            Project.id == project_id,
            Project.organization_id == org_id,
        )
    )
    if project is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")
    return project


@router.get("/projects/{project_id}/reports", response_model=List[ProjectReportResponse])
def list_project_reports(
    project_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> List[ProjectReportResponse]:
    """List generated reports for an organization's project."""
    _get_org_project(db, project_id, current_user.organization_id)
    reports = db.scalars(
        select(ProjectReport)
        .where(
            ProjectReport.project_id == project_id,
            ProjectReport.organization_id == current_user.organization_id,
        )
        .order_by(ProjectReport.created_at.desc())
    ).all()
    return [ProjectReportResponse.model_validate(r) for r in reports]


def _generate_report(
    *,
    project_id: UUID,
    report_format: str,
    payload: Optional[ReportCreateRequest],
    request: Request,
    current_user: User,
    db: Session,
) -> ProjectReportResponse:
    project = _get_org_project(db, project_id, current_user.organization_id)
    report = create_and_store_report(
        db,
        project=project,
        user_id=current_user.id,
        report_format=report_format,
        estimate_id=payload.estimate_id if payload else None,
    )
    record_audit_log(
        db,
        action="report.generate",
        resource_type="project_report",
        resource_id=str(report.id),
        organization_id=current_user.organization_id,
        user_id=current_user.id,
        details={"project_id": str(project.id), "format": report_format},
        request=request,
    )
    db.commit()
    db.refresh(report)
    return ProjectReportResponse.model_validate(report)


@router.post(
    "/projects/{project_id}/reports/pdf",
    response_model=ProjectReportResponse,
    status_code=status.HTTP_201_CREATED,
)
def generate_pdf_report(
    project_id: UUID,
    request: Request,
    payload: Optional[ReportCreateRequest] = None,
    current_user: User = Depends(
        require_roles(UserRole.OWNER, UserRole.ADMIN, UserRole.ANALYST, UserRole.MEMBER)
    ),
    db: Session = Depends(get_db),
) -> ProjectReportResponse:
    """Generate and store a private PDF cost intelligence report for a project."""
    return _generate_report(
        project_id=project_id,
        report_format="pdf",
        payload=payload,
        request=request,
        current_user=current_user,
        db=db,
    )


@router.post(
    "/projects/{project_id}/reports/excel",
    response_model=ProjectReportResponse,
    status_code=status.HTTP_201_CREATED,
)
def generate_excel_report(
    project_id: UUID,
    request: Request,
    payload: Optional[ReportCreateRequest] = None,
    current_user: User = Depends(
        require_roles(UserRole.OWNER, UserRole.ADMIN, UserRole.ANALYST, UserRole.MEMBER)
    ),
    db: Session = Depends(get_db),
) -> ProjectReportResponse:
    """Generate and store a private Excel cost intelligence report for a project."""
    return _generate_report(
        project_id=project_id,
        report_format="xlsx",
        payload=payload,
        request=request,
        current_user=current_user,
        db=db,
    )


@router.get("/reports/{report_id}/download")
def download_project_report(
    report_id: UUID,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> FileResponse:
    """Download a private report with strict org isolation and audit logging."""
    report = db.scalar(
        select(ProjectReport).where(
            ProjectReport.id == report_id,
            ProjectReport.organization_id == current_user.organization_id,
        )
    )
    if report is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Report not found")

    try:
        file_path = resolve_report_path(report)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc

    if not file_path.exists():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Report file not found in private storage",
        )

    record_audit_log(
        db,
        action="report.download",
        resource_type="project_report",
        resource_id=str(report.id),
        organization_id=current_user.organization_id,
        user_id=current_user.id,
        details={"project_id": str(report.project_id), "format": report.report_format},
        request=request,
    )
    db.commit()

    media_type = (
        "application/pdf"
        if report.report_format == "pdf"
        else "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
    return FileResponse(
        path=str(file_path),
        media_type=media_type,
        filename=report.stored_filename,
    )
