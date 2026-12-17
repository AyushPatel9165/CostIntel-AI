import re
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
from xml.sax.saxutils import escape as xml_escape

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.models.company import Company, CompanyVerification
from app.models.costing import CostComponent, CostEstimate, ProjectModule, ProjectRequirement, ProjectTask, RegionalRate
from app.models.project import Project
from app.models.quotation import Quotation, RiskFinding
from app.models.report import ProjectReport
from app.schemas.estimate import EstimateResponse

_BACKEND_DIR = Path(__file__).resolve().parent.parent.parent
REPORTS_STORAGE_ROOT = (_BACKEND_DIR / "storage" / "reports").resolve()


@dataclass
class ReportBundle:
    project: Project
    requirement: Optional[ProjectRequirement]
    modules: List[ProjectModule]
    tasks: List[ProjectTask]
    estimate: Optional[CostEstimate]
    components: List[CostComponent]
    quotations: List[Quotation]
    findings: List[RiskFinding]
    regional_benchmarks: List[RegionalRate]
    companies: List[Tuple[Company, Optional[CompanyVerification]]]
    uses_demo_data: bool
    confidence_level: str
    sources: List[str]


def _safe_slug(name: str) -> str:
    cleaned = re.sub(r"[^a-zA-Z0-9_-]+", "_", name).strip("_")
    return (cleaned or "project")[:50]


def resolve_report_path(report: ProjectReport) -> Path:
    """Resolve private report path safely inside REPORTS_STORAGE_ROOT."""
    REPORTS_STORAGE_ROOT.mkdir(parents=True, exist_ok=True)
    candidate = Path(report.storage_path).resolve()
    if REPORTS_STORAGE_ROOT not in candidate.parents:
        raise ValueError("Invalid report storage path outside private root")
    return candidate


def collect_report_bundle(
    db: Session,
    *,
    project: Project,
    estimate_id: Optional[uuid.UUID] = None,
) -> ReportBundle:
    """Gather all existing DB records for a project without inventing or recalculating prices."""
    org_id = project.organization_id

    requirement = db.scalar(
        select(ProjectRequirement)
        .where(
            ProjectRequirement.project_id == project.id,
            ProjectRequirement.organization_id == org_id,
        )
        .order_by(ProjectRequirement.created_at.desc())
    )
    modules = db.scalars(
        select(ProjectModule)
        .where(ProjectModule.project_id == project.id)
        .order_by(ProjectModule.sort_order.asc())
    ).all()
    tasks = db.scalars(
        select(ProjectTask)
        .where(ProjectTask.project_id == project.id)
        .order_by(ProjectTask.created_at.asc())
    ).all()

    if estimate_id is not None:
        estimate = db.scalar(
            select(CostEstimate).where(
                CostEstimate.id == estimate_id,
                CostEstimate.project_id == project.id,
                CostEstimate.organization_id == org_id,
            )
        )
    else:
        estimate = db.scalar(
            select(CostEstimate)
            .where(
                CostEstimate.project_id == project.id,
                CostEstimate.organization_id == org_id,
            )
            .order_by(CostEstimate.created_at.desc())
        )

    components: List[CostComponent] = []
    if estimate is not None:
        components = db.scalars(
            select(CostComponent)
            .where(CostComponent.estimate_id == estimate.id)
            .order_by(CostComponent.scenario.asc(), CostComponent.component_group.asc())
        ).all()

    quotations = db.scalars(
        select(Quotation)
        .where(
            Quotation.project_id == project.id,
            Quotation.organization_id == org_id,
        )
        .order_by(Quotation.created_at.desc())
    ).all()

    q_ids = [q.id for q in quotations]
    findings: List[RiskFinding] = []
    if q_ids:
        findings = db.scalars(
            select(RiskFinding)
            .where(RiskFinding.quotation_id.in_(q_ids))
            .order_by(RiskFinding.severity.asc())
        ).all()

    region = estimate.region if estimate else project.target_country
    currency = estimate.currency if estimate else project.currency
    regional_benchmarks = db.scalars(
        select(RegionalRate)
        .options(selectinload(RegionalRate.source))
        .where(RegionalRate.region == region, RegionalRate.currency == currency)
        .order_by(RegionalRate.effective_date.desc())
        .limit(12)
    ).all()

    comp_rows = db.scalars(select(Company).order_by(Company.name.asc()).limit(10)).all()
    verif_map: Dict[uuid.UUID, CompanyVerification] = {}
    if comp_rows:
        verifs = db.scalars(
            select(CompanyVerification).where(
                CompanyVerification.company_id.in_([c.id for c in comp_rows])
            )
        ).all()
        verif_map = {v.company_id: v for v in verifs}
    companies = [(c, verif_map.get(c.id)) for c in comp_rows]

    sources_set = set()
    for comp in components:
        if comp.source_label:
            sources_set.add(comp.source_label)
    for rb in regional_benchmarks:
        if rb.source is not None:
            lic = f" [{rb.source.license}]" if rb.source.license else ""
            sources_set.add(f"{rb.source.name} ({rb.verification_status}){lic}")
    for c, _ in companies:
        if c.is_demo:
            sources_set.add(f"{c.name} [DEMO]")

    uses_demo_data = bool(
        (estimate and estimate.uses_demo_rates)
        or any(comp.is_demo for comp in components)
        or any(rb.is_demo for rb in regional_benchmarks)
    )
    confidence_level = estimate.confidence_level if estimate else "not_estimated"

    return ReportBundle(
        project=project,
        requirement=requirement,
        modules=modules,
        tasks=tasks,
        estimate=estimate,
        components=components,
        quotations=quotations,
        findings=findings,
        regional_benchmarks=regional_benchmarks,
        companies=companies,
        uses_demo_data=uses_demo_data,
        confidence_level=confidence_level,
        sources=sorted(sources_set),
    )


def _extract_scenarios(estimate: Optional[CostEstimate]) -> List[Tuple[str, Dict[str, Any]]]:
    if not estimate or not estimate.scenarios:
        return []
    ordered = []
    for key in ("minimum", "expected", "premium"):
        if key in estimate.scenarios:
            ordered.append((key, estimate.scenarios[key]))
    return ordered


def _extract_team_and_stack(bundle: ReportBundle) -> Tuple[List[Tuple[str, str]], List[str]]:
    role_hours: Dict[str, float] = {}
    for t in bundle.tasks:
        role_hours[t.role_code] = role_hours.get(t.role_code, 0.0) + float(t.estimated_hours)
    if not role_hours and bundle.estimate and bundle.estimate.scenarios:
        exp = bundle.estimate.scenarios.get("expected") or {}
        for line in exp.get("wbs_lines", []):
            rc = str(line.get("role_code", "unknown"))
            role_hours[rc] = role_hours.get(rc, 0.0) + float(line.get("scenario_hours", 0))

    team = [(role, f"{hrs:.1f} hrs") for role, hrs in sorted(role_hours.items())]

    stack: List[str] = []
    if bundle.requirement:
        stack.extend(bundle.requirement.integrations or [])
        if bundle.requirement.deployment_type:
            stack.append(f"Deployment: {bundle.requirement.deployment_type}")
    for q in bundle.quotations:
        for tech in q.technology_stack or []:
            if tech not in stack:
                stack.append(tech)
    return team, stack


def render_pdf_report(bundle: ReportBundle, output_path: Path) -> None:
    """Render a structured enterprise PDF report using ReportLab."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    doc = SimpleDocTemplate(
        str(output_path),
        pagesize=A4,
        leftMargin=16 * mm,
        rightMargin=16 * mm,
        topMargin=16 * mm,
        bottomMargin=16 * mm,
    )
    styles = getSampleStyleSheet()
    h1 = ParagraphStyle("H1Navy", parent=styles["Heading1"], textColor=colors.HexColor("#0f172a"), fontSize=16, spaceAfter=6)
    h2 = ParagraphStyle("H2Navy", parent=styles["Heading2"], textColor=colors.HexColor("#1e293b"), fontSize=12, spaceBefore=10, spaceAfter=4)
    body = ParagraphStyle("BodySlate", parent=styles["BodyText"], textColor=colors.HexColor("#334155"), fontSize=9, leading=13)
    warn_style = ParagraphStyle("WarnAmber", parent=styles["BodyText"], textColor=colors.HexColor("#92400e"), backColor=colors.HexColor("#fef3c7"), fontSize=9, leading=13, borderPadding=6)

    story: List[Any] = []
    proj = bundle.project

    # 1. Project Overview
    story.append(Paragraph(f"CostIntel AI — Project Cost Intelligence Report", h1))
    story.append(Paragraph(f"<b>Project:</b> {xml_escape(proj.name)} | <b>Category:</b> {xml_escape(proj.category)} | <b>Target:</b> {xml_escape(proj.target_country)} ({xml_escape(proj.target_city or 'All Cities')}) | <b>Currency:</b> {xml_escape(proj.currency)}", body))
    story.append(Paragraph(f"<b>Confidence Level:</b> {xml_escape(bundle.confidence_level.upper())} | <b>Engine:</b> {xml_escape(bundle.estimate.engine_version if bundle.estimate else 'Not estimated yet')}", body))
    if proj.description:
        story.append(Paragraph(f"<b>Overview:</b> {xml_escape(proj.description)}", body))
    story.append(Spacer(1, 6))

    est_meta = EstimateResponse.model_validate(bundle.estimate) if bundle.estimate else None
    if bundle.uses_demo_data:
        story.append(Paragraph("<b>DEMO DATA WARNING:</b> One or more rates or reference records used in this report are labeled DEMO / UNVERIFIED. Replace with verified benchmarks in Admin Data before final budgeting.", warn_style))
        story.append(Spacer(1, 6))
    if est_meta and est_meta.is_partial:
        story.append(Paragraph(f"<b>PARTIAL ESTIMATE WARNING:</b> Missing rates for roles ({xml_escape(', '.join(est_meta.missing_roles))}). Missing roles are marked unavailable (not priced at 0.00/hr) and excluded from totals.", warn_style))
        story.append(Spacer(1, 6))
    if est_meta:
        src_summary = ", ".join(f"{k}: {v}" for k, v in est_meta.component_sourcing.items())
        story.append(Paragraph(f"<b>Component Sourcing:</b> {xml_escape(src_summary)}", body))
        if est_meta.rate_type_notice:
            story.append(Paragraph(f"<b>Rate Type Notice:</b> {xml_escape(est_meta.rate_type_notice)}", body))
        story.append(Spacer(1, 4))

    # 2. Requirements
    story.append(Paragraph("1. Project Requirements", h2))
    if bundle.requirement:
        req = bundle.requirement
        story.append(Paragraph(f"<b>Objective:</b> {xml_escape(req.business_objective or 'Not specified')}", body))
        story.append(Paragraph(f"<b>Complexity:</b> {xml_escape(req.complexity_level)} | <b>Security:</b> {xml_escape(req.security_level)} | <b>Data Volume:</b> {xml_escape(req.data_volume)} | <b>Rate Type:</b> {xml_escape(req.rate_type)}", body))
        story.append(Paragraph(f"<b>Modules:</b> {xml_escape(', '.join(req.modules or []) or 'None specified')}", body))
        story.append(Paragraph(f"<b>Integrations:</b> {xml_escape(', '.join(req.integrations or []) or 'None specified')}", body))
    else:
        story.append(Paragraph("No structured requirements recorded yet.", body))

    # 3. Scope Breakdown & Effort
    story.append(Paragraph("2. Scope Breakdown & Estimated Development Effort", h2))
    if bundle.tasks:
        task_rows = [["Task", "Role", "Complexity", "Hours", "Risk Hrs"]]
        for t in bundle.tasks[:30]:
            task_rows.append([t.title[:45], t.role_code, t.complexity, f"{t.estimated_hours}", f"{t.risk_allowance_hours}"])
        tbl = Table(task_rows, colWidths=[68 * mm, 34 * mm, 24 * mm, 22 * mm, 22 * mm])
        tbl.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0f172a")), ("TEXTCOLOR", (0, 0), (-1, 0), colors.white), ("FONTSIZE", (0, 0), (-1, -1), 8), ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#cbd5e1"))]))
        story.append(tbl)
    else:
        story.append(Paragraph("No WBS tasks persisted for this project.", body))

    # 4. Team Composition & Technology Stack
    team, stack = _extract_team_and_stack(bundle)
    story.append(Paragraph("3. Team Composition & Technology Stack", h2))
    story.append(Paragraph(f"<b>Roles & Effort:</b> {xml_escape(', '.join(f'{r} ({h})' for r, h in team) or 'Not available')}", body))
    story.append(Paragraph(f"<b>Technology & Deployment Stack:</b> {xml_escape(', '.join(stack) or 'Not specified')}", body))

    # 5. Cost Breakdown, Monthly Operating & Annual Maintenance
    story.append(Paragraph("4. Independent Cost Breakdown, Monthly Operating & Annual Maintenance", h2))
    scenarios = _extract_scenarios(bundle.estimate)
    if scenarios and bundle.estimate:
        curr = bundle.estimate.currency
        scen_rows = [["Scenario", "Total Hours", "Weeks", f"Dev Cost ({curr})", f"Total Cost ({curr})", f"Monthly ({curr})", f"Annual Maint ({curr})"]]
        for s_name, s_data in scenarios:
            scen_rows.append([
                s_name.title(),
                str(s_data.get("total_hours", 0)),
                str(s_data.get("timeline_weeks", 0)),
                str(s_data.get("development_cost", 0)),
                str(s_data.get("total_project_cost", 0)),
                str(s_data.get("recurring_monthly_cost", 0)),
                str(s_data.get("annual_maintenance", 0)),
            ])
        stbl = Table(scen_rows, colWidths=[24 * mm, 22 * mm, 18 * mm, 28 * mm, 28 * mm, 26 * mm, 26 * mm])
        stbl.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0f172a")), ("TEXTCOLOR", (0, 0), (-1, 0), colors.white), ("FONTSIZE", (0, 0), (-1, -1), 8), ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#cbd5e1"))]))
        story.append(stbl)
    else:
        story.append(Paragraph("No independent cost estimate recorded yet.", body))

    # 6. Regional Benchmark
    story.append(Paragraph("5. Regional Benchmark Rates", h2))
    if bundle.regional_benchmarks:
        rb_rows = [["Region", "City", "Rate Type", "Currency", "Hourly Rate", "Status", "Demo"]]
        for rb in bundle.regional_benchmarks[:10]:
            rb_rows.append([rb.region, rb.city or "All", rb.rate_type.value, rb.currency, str(rb.hourly_rate), rb.verification_status, "DEMO" if rb.is_demo else "No"])
        rtbl = Table(rb_rows, colWidths=[26 * mm, 26 * mm, 24 * mm, 20 * mm, 26 * mm, 26 * mm, 20 * mm])
        rtbl.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1e293b")), ("TEXTCOLOR", (0, 0), (-1, 0), colors.white), ("FONTSIZE", (0, 0), (-1, -1), 8), ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#cbd5e1"))]))
        story.append(rtbl)
    else:
        story.append(Paragraph("No regional benchmark records found for target region/currency.", body))

    # 7. Company Comparison
    story.append(Paragraph("6. Company Intelligence Summary", h2))
    if bundle.companies:
        for comp, verif in bundle.companies[:6]:
            status_lbl = verif.verification_status if verif else "unverified"
            demo_lbl = " [DEMO]" if comp.is_demo else ""
            story.append(Paragraph(f"• {xml_escape(comp.name)}{demo_lbl} ({xml_escape(comp.country)}, {xml_escape(comp.city or 'N/A')}) — Verification: {xml_escape(status_lbl)}", body))
    else:
        story.append(Paragraph("No company records available.", body))

    # 8. Quotation Analysis & Risks
    story.append(Paragraph("7. Quotation Analysis & Risk Findings", h2))
    if bundle.quotations:
        for q in bundle.quotations:
            story.append(Paragraph(f"• Vendor: <b>{xml_escape(q.vendor_name)}</b> | Quoted: {q.quoted_amount if q.quoted_amount is not None else 'not found'} {xml_escape(q.currency)} | Status: {xml_escape(q.status)}", body))
    else:
        story.append(Paragraph("No vendor quotations uploaded for this project.", body))
    if bundle.findings:
        for f in bundle.findings[:12]:
            story.append(Paragraph(f"  - [{xml_escape(f.severity.upper())}] {xml_escape(f.title)}: {xml_escape(f.explanation)}", body))

    # 9. Assumptions, Sources & Confidence
    story.append(Paragraph("8. Assumptions, Source References & Confidence", h2))
    story.append(Paragraph(f"<b>Confidence Level:</b> {xml_escape(bundle.confidence_level)} | <b>Data Coverage:</b> {bundle.estimate.data_coverage_pct if bundle.estimate else 0}%", body))
    for s_name, s_data in scenarios:
        assump = "; ".join(s_data.get("assumptions", []))
        story.append(Paragraph(f"<b>{s_name.title()} Assumptions:</b> {xml_escape(assump)}", body))
    if bundle.estimate and bundle.estimate.warnings:
        story.append(Paragraph(f"<b>Warnings:</b> {xml_escape(' | '.join(bundle.estimate.warnings))}", body))
    story.append(Paragraph(f"<b>Source References:</b> {xml_escape(', '.join(bundle.sources) or 'No external pricing sources linked')}", body))

    doc.build(story)


def render_excel_report(bundle: ReportBundle, output_path: Path) -> None:
    """Render a multi-sheet structured Excel workbook using openpyxl."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    wb = Workbook()
    header_fill = PatternFill(start_color="0F172A", end_color="0F172A", fill_type="solid")
    header_font = Font(color="FFFFFF", bold=True)

    def _style_header(ws: Any) -> None:
        for cell in ws[1]:
            cell.fill = header_fill
            cell.font = header_font
            cell.alignment = Alignment(horizontal="left")

    # Sheet 1: Overview & Confidence
    ws_ov = wb.active
    ws_ov.title = "Overview & Confidence"
    ws_ov.append(["Field", "Value"])
    _style_header(ws_ov)
    proj = bundle.project
    ws_ov.append(["Project Name", proj.name])
    ws_ov.append(["Category", proj.category])
    ws_ov.append(["Target Region", proj.target_country])
    ws_ov.append(["Target City", proj.target_city or "All"])
    ws_ov.append(["Currency", proj.currency])
    est_meta = EstimateResponse.model_validate(bundle.estimate) if bundle.estimate else None
    ws_ov.append(["Confidence Level", bundle.confidence_level])
    ws_ov.append(["Estimate Status", est_meta.estimate_status if est_meta else "not_estimated"])
    if est_meta and est_meta.is_partial:
        ws_ov.append(["PARTIAL ESTIMATE WARNING", f"Missing rates for roles: {', '.join(est_meta.missing_roles)} (marked unavailable, not priced at 0.00/hr)"])
    if est_meta:
        ws_ov.append(["Component Sourcing", ", ".join(f"{k}: {v}" for k, v in est_meta.component_sourcing.items())])
        if est_meta.rate_type_notice:
            ws_ov.append(["Rate Type Notice", est_meta.rate_type_notice])
    ws_ov.append(["Uses DEMO Data", "YES - DEMO WARNING" if bundle.uses_demo_data else "No"])
    if bundle.uses_demo_data:
        ws_ov.append(["DEMO Warning", "One or more rates/sources are DEMO - UNVERIFIED. Replace with verified benchmarks before final budgeting."])
    if bundle.requirement:
        ws_ov.append(["Business Objective", bundle.requirement.business_objective or ""])
        ws_ov.append(["Complexity", bundle.requirement.complexity_level])
        ws_ov.append(["Security Level", bundle.requirement.security_level])
        ws_ov.append(["Modules", ", ".join(bundle.requirement.modules or [])])
        ws_ov.append(["Integrations", ", ".join(bundle.requirement.integrations or [])])
    team, stack = _extract_team_and_stack(bundle)
    ws_ov.append(["Team Composition", ", ".join(f"{r} ({h})" for r, h in team) or "N/A"])
    ws_ov.append(["Technology Stack", ", ".join(stack) or "N/A"])

    # Sheet 2: Cost Scenarios & Components
    ws_cost = wb.create_sheet("Cost Breakdown")
    ws_cost.append(["Scenario", "Currency", "Total Hours", "Timeline Weeks", "Dev Cost", "Infra Setup", "Licenses", "QA", "PM", "Contingency", "Taxes", "Total Project Cost", "Monthly Operating", "Annual Maintenance", "Annual Cost"])
    _style_header(ws_cost)
    if bundle.estimate:
        for s_name, s_data in _extract_scenarios(bundle.estimate):
            ws_cost.append([
                s_name,
                bundle.estimate.currency,
                s_data.get("total_hours", 0),
                s_data.get("timeline_weeks", 0),
                s_data.get("development_cost", 0),
                s_data.get("infrastructure_setup", 0),
                s_data.get("software_licenses", 0),
                s_data.get("qa_and_testing", 0),
                s_data.get("project_management", 0),
                s_data.get("contingency", 0),
                s_data.get("applicable_taxes", 0),
                s_data.get("total_project_cost", 0),
                s_data.get("recurring_monthly_cost", 0),
                s_data.get("annual_maintenance", 0),
                s_data.get("annual_cost", 0),
            ])
        ws_cost.append([])
        ws_cost.append(["Scenario", "Component Group", "Item", "Quantity", "Unit", "Unit Cost", "Total Cost", "Source", "Is Demo"])
        for comp in bundle.components:
            ws_cost.append([comp.scenario, comp.component_group, comp.name, float(comp.quantity), comp.unit, float(comp.unit_cost), float(comp.total_cost), comp.source_label, comp.is_demo])

    # Sheet 3: Scope & Effort
    ws_scope = wb.create_sheet("Scope & Effort")
    ws_scope.append(["Task Title", "Role", "Complexity", "Estimated Hours", "Risk Allowance Hours", "Infra Requirement"])
    _style_header(ws_scope)
    for t in bundle.tasks:
        ws_scope.append([t.title, t.role_code, t.complexity, float(t.estimated_hours), float(t.risk_allowance_hours), t.infrastructure_requirement or ""])

    # Sheet 4: Regional Benchmarks & Companies
    ws_bench = wb.create_sheet("Benchmarks & Companies")
    ws_bench.append(["Type", "Name / Region", "Location / Rate Type", "Currency / Status", "Value / Verification", "Is Demo"])
    _style_header(ws_bench)
    for rb in bundle.regional_benchmarks:
        ws_bench.append(["Regional Rate", f"{rb.region} ({rb.city or 'All'})", rb.rate_type.value, rb.currency, float(rb.hourly_rate), rb.is_demo])
    for comp, verif in bundle.companies:
        ws_bench.append(["Company", comp.name, f"{comp.country} / {comp.city or 'N/A'}", comp.company_category, verif.verification_status if verif else "unverified", comp.is_demo])

    # Sheet 5: Quotations & Risks
    ws_q = wb.create_sheet("Quotations & Risks")
    ws_q.append(["Record Type", "Vendor / Severity", "Amount / Title", "Currency / Category", "Status / Explanation"])
    _style_header(ws_q)
    for q in bundle.quotations:
        ws_q.append(["Quotation", q.vendor_name, float(q.quoted_amount) if q.quoted_amount is not None else "not found", q.currency, q.status])
    for f in bundle.findings:
        ws_q.append(["Risk Finding", f.severity, f.title, f.finding_type, f.explanation])

    # Sheet 6: Assumptions & Sources
    ws_src = wb.create_sheet("Assumptions & Sources")
    ws_src.append(["Type", "Detail"])
    _style_header(ws_src)
    for s_name, s_data in _extract_scenarios(bundle.estimate):
        for a in s_data.get("assumptions", []):
            ws_src.append([f"{s_name.title()} Assumption", a])
    if bundle.estimate:
        for w in bundle.estimate.warnings or []:
            ws_src.append(["Warning", w])
    for src in bundle.sources:
        ws_src.append(["Source Reference", src])

    wb.save(str(output_path))


def create_and_store_report(
    db: Session,
    *,
    project: Project,
    user_id: uuid.UUID,
    report_format: str,
    estimate_id: Optional[uuid.UUID] = None,
) -> ProjectReport:
    """Collect DB records, generate PDF or Excel into private org storage, and persist ProjectReport."""
    fmt = report_format.lower()
    if fmt not in {"pdf", "xlsx"}:
        raise ValueError("Unsupported report format")

    bundle = collect_report_bundle(db, project=project, estimate_id=estimate_id)
    org_dir = (REPORTS_STORAGE_ROOT / str(project.organization_id)).resolve()
    if REPORTS_STORAGE_ROOT not in org_dir.parents:
        raise ValueError("Invalid organization report directory")
    org_dir.mkdir(parents=True, exist_ok=True)

    stored_filename = f"{uuid.uuid4().hex}_{_safe_slug(project.name)}.{fmt}"
    output_path = (org_dir / stored_filename).resolve()
    if org_dir not in output_path.parents:
        raise ValueError("Path traversal detected")

    if fmt == "pdf":
        render_pdf_report(bundle, output_path)
    else:
        render_excel_report(bundle, output_path)

    size_bytes = output_path.stat().st_size
    report = ProjectReport(
        organization_id=project.organization_id,
        project_id=project.id,
        estimate_id=bundle.estimate.id if bundle.estimate else None,
        created_by_user_id=user_id,
        report_format=fmt,
        title=f"{project.name} — Cost Intelligence Report ({fmt.upper()})",
        stored_filename=stored_filename,
        storage_path=str(output_path),
        file_size_bytes=size_bytes,
        uses_demo_data=bundle.uses_demo_data,
        confidence_level=bundle.confidence_level,
    )
    db.add(report)
    db.flush()
    return report
