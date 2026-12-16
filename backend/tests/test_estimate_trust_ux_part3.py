from pypdf import PdfReader

from app.chatbot.graph import run_consultant_graph
from app.models.organization import Organization
from app.models.project import Project
from app.models.user import User
from app.schemas.estimate import EstimateResponse
from app.services.cost_estimation_service import create_and_persist_estimate
from app.services.report_service import collect_report_bundle, render_pdf_report


def test_chatbot_first_sentence_mentions_partial_for_partial_estimate(db_session):
    org = Organization(name="Partial Chat Org", slug="partial-chat-org")
    db_session.add(org)
    db_session.flush()
    user = User(
        organization_id=org.id,
        email="partial_chat@example.com",
        hashed_password="x",
        full_name="Partial Chat User",
        role="member",
    )
    db_session.add(user)
    db_session.flush()
    project = Project(
        organization_id=org.id,
        created_by_user_id=user.id,
        name="Partial Chat Project",
        category="Web Application Development",
        target_country="India",
        target_city="Indore",
        currency="INR",
    )
    db_session.add(project)
    db_session.flush()

    res = create_and_persist_estimate(
        db_session,
        project=project,
        current_user=user,
        category="Web Application Development",
        business_objective="Build portal",
        modules=["Auth", "Dashboard"],
        integrations=[],
        complexity_level="medium",
        security_level="standard",
        data_volume="low",
        availability_tier="standard",
        deployment_type="cloud",
        region="India",
        city="Indore",
        rate_type="agency",
        currency="INR",
        strict_rates=False,
    )
    assert EstimateResponse.model_validate(res).is_partial is True

    graph_out = run_consultant_graph(
        db_session,
        user=user,
        project=project,
        user_message="How much will this project cost?",
        llm_consent=False,
    )
    first_sentence = graph_out["final_response"].split(".", 1)[0].split("\n", 1)[0].lower()
    assert "partial" in first_sentence


def test_pdf_first_page_contains_partial_and_demo_warnings(db_session, tmp_path):
    org = Organization(name="PDF Warn Org", slug="pdf-warn-org")
    db_session.add(org)
    db_session.flush()
    user = User(
        organization_id=org.id,
        email="pdf_warn@example.com",
        hashed_password="x",
        full_name="PDF Warn User",
        role="member",
    )
    db_session.add(user)
    db_session.flush()
    project = Project(
        organization_id=org.id,
        created_by_user_id=user.id,
        name="PDF Warn Project",
        category="Web Application Development",
        target_country="India",
        target_city="Jaipur",
        currency="INR",
    )
    db_session.add(project)
    db_session.flush()

    est = create_and_persist_estimate(
        db_session,
        project=project,
        current_user=user,
        category="Web Application Development",
        business_objective="Build portal",
        modules=["Auth"],
        integrations=[],
        complexity_level="medium",
        security_level="standard",
        data_volume="low",
        availability_tier="standard",
        deployment_type="cloud",
        region="India",
        city="Jaipur",
        rate_type="agency",
        currency="INR",
        strict_rates=False,
    )
    est.uses_demo_rates = True
    db_session.flush()

    out_pdf = tmp_path / "partial_demo_report.pdf"
    bundle = collect_report_bundle(db_session, project=project)
    render_pdf_report(bundle, out_pdf)
    reader = PdfReader(str(out_pdf))
    assert len(reader.pages) >= 1
    page1_text = reader.pages[0].extract_text() or ""
    assert "PARTIAL ESTIMATE WARNING" in page1_text
    assert "DEMO DATA WARNING" in page1_text
