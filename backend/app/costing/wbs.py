from dataclasses import dataclass
from decimal import Decimal
from typing import Dict, List


@dataclass(frozen=True)
class WbsTaskTemplate:
    title: str
    role_code: str
    base_hours: Decimal
    complexity: str
    risk_allowance_hours: Decimal
    infrastructure_requirement: str
    dependencies: List[str]


COMPLEXITY_HOURS_FACTOR: Dict[str, Decimal] = {
    "low": Decimal("0.75"),
    "medium": Decimal("1.00"),
    "high": Decimal("1.35"),
    "enterprise": Decimal("1.75"),
}


def build_deterministic_wbs(
    *,
    category: str,
    modules: List[str],
    integrations: List[str],
    complexity_level: str,
    security_level: str,
    data_volume: str,
) -> List[WbsTaskTemplate]:
    """Generate a deterministic Work Breakdown Structure from structured requirements."""
    factor = COMPLEXITY_HOURS_FACTOR.get(complexity_level.lower(), Decimal("1.00"))
    tasks: List[WbsTaskTemplate] = [
        WbsTaskTemplate(
            title="Requirement Analysis & Functional Specification",
            role_code="business_analyst",
            base_hours=(Decimal("24") * factor).quantize(Decimal("0.01")),
            complexity=complexity_level,
            risk_allowance_hours=Decimal("4.00"),
            infrastructure_requirement="None",
            dependencies=[],
        ),
        WbsTaskTemplate(
            title="System Architecture & Data Modeling",
            role_code="solution_architect",
            base_hours=(Decimal("32") * factor).quantize(Decimal("0.01")),
            complexity=complexity_level,
            risk_allowance_hours=Decimal("6.00"),
            infrastructure_requirement="Cloud staging environment",
            dependencies=["Requirement Analysis & Functional Specification"],
        ),
        WbsTaskTemplate(
            title="UI/UX Design & Design System",
            role_code="ui_ux_designer",
            base_hours=(Decimal("36") * factor).quantize(Decimal("0.01")),
            complexity=complexity_level,
            risk_allowance_hours=Decimal("4.00"),
            infrastructure_requirement="None",
            dependencies=["Requirement Analysis & Functional Specification"],
        ),
        WbsTaskTemplate(
            title="Authentication, RBAC & Core Backend APIs",
            role_code="backend_dev",
            base_hours=(Decimal("60") * factor).quantize(Decimal("0.01")),
            complexity=complexity_level,
            risk_allowance_hours=Decimal("8.00"),
            infrastructure_requirement="PostgreSQL + API runtime",
            dependencies=["System Architecture & Data Modeling"],
        ),
        WbsTaskTemplate(
            title="Core Frontend Application & State Management",
            role_code="frontend_dev",
            base_hours=(Decimal("56") * factor).quantize(Decimal("0.01")),
            complexity=complexity_level,
            risk_allowance_hours=Decimal("8.00"),
            infrastructure_requirement="Node.js / CDN hosting",
            dependencies=["UI/UX Design & Design System", "Authentication, RBAC & Core Backend APIs"],
        ),
    ]

    for mod in modules:
        clean_mod = mod.strip()
        if not clean_mod:
            continue
        mod_lower = clean_mod.lower()
        if any(kw in mod_lower for kw in ("ai", "rag", "llm", "agent", "nlp", "chatbot")):
            role_code = "ai_engineer"
            infra = "Vector store + LLM runtime"
        elif any(kw in mod_lower for kw in ("ml", "predict", "model", "anomaly")):
            role_code = "ml_engineer"
            infra = "ML training & artifact store"
        elif any(kw in mod_lower for kw in ("etl", "data", "warehouse", "pipeline", "analytics")):
            role_code = "data_engineer"
            infra = "Data pipeline & analytics DB"
        else:
            role_code = "fullstack_dev"
            infra = "Application runtime + DB"

        tasks.append(
            WbsTaskTemplate(
                title=f"Module Implementation: {clean_mod}",
                role_code=role_code,
                base_hours=(Decimal("40") * factor).quantize(Decimal("0.01")),
                complexity=complexity_level,
                risk_allowance_hours=Decimal("6.00"),
                infrastructure_requirement=infra,
                dependencies=["Authentication, RBAC & Core Backend APIs"],
            )
        )

    cat_lower = category.lower()
    if any(kw in cat_lower for kw in ("ai", "ml", "automation", "rag", "agent")) and not any(
        t.role_code in ("ai_engineer", "ml_engineer") for t in tasks
    ):
        tasks.append(
            WbsTaskTemplate(
                title="AI/Automation Pipeline & Orchestration",
                role_code="ai_engineer",
                base_hours=(Decimal("48") * factor).quantize(Decimal("0.01")),
                complexity=complexity_level,
                risk_allowance_hours=Decimal("8.00"),
                infrastructure_requirement="LLM / Vector runtime",
                dependencies=["System Architecture & Data Modeling"],
            )
        )

    if integrations:
        tasks.append(
            WbsTaskTemplate(
                title=f"Third-Party Integrations ({len(integrations)} connectors)",
                role_code="backend_dev",
                base_hours=(Decimal("20") * Decimal(len(integrations)) * factor).quantize(
                    Decimal("0.01")
                ),
                complexity=complexity_level,
                risk_allowance_hours=(Decimal("4.00") * Decimal(len(integrations))).quantize(
                    Decimal("0.01")
                ),
                infrastructure_requirement="API gateway & secrets vault",
                dependencies=["Authentication, RBAC & Core Backend APIs"],
            )
        )

    is_data_category = any(
        kw in cat_lower
        for kw in ("data", "etl", "elt", "warehouse", "lakehouse", "analytics", "business intelligence")
    )
    has_data_module_task = any(t.role_code == "data_engineer" for t in tasks)
    if data_volume.lower() in ("high", "large", "enterprise") or (
        is_data_category and not has_data_module_task
    ):
        tasks.append(
            WbsTaskTemplate(
                title="Data Engineering, ETL Pipeline & Performance Tuning",
                role_code="data_engineer",
                base_hours=(Decimal("32") * factor).quantize(Decimal("0.01")),
                complexity=complexity_level,
                risk_allowance_hours=Decimal("6.00"),
                infrastructure_requirement="Read replicas / caching",
                dependencies=["Authentication, RBAC & Core Backend APIs"],
            )
        )

    sec_hours = Decimal("16") if security_level.lower() == "standard" else Decimal("36")
    tasks.append(
        WbsTaskTemplate(
            title=f"Security Hardening & Vulnerability Review ({security_level})",
            role_code="security_engineer",
            base_hours=(sec_hours * factor).quantize(Decimal("0.01")),
            complexity=complexity_level,
            risk_allowance_hours=Decimal("4.00"),
            infrastructure_requirement="WAF / TLS / Audit logging",
            dependencies=["Core Frontend Application & State Management"],
        )
    )

    tasks.append(
        WbsTaskTemplate(
            title="CI/CD, Infrastructure Provisioning & Observability",
            role_code="devops_engineer",
            base_hours=(Decimal("28") * factor).quantize(Decimal("0.01")),
            complexity=complexity_level,
            risk_allowance_hours=Decimal("4.00"),
            infrastructure_requirement="Container orchestration & monitoring",
            dependencies=["Authentication, RBAC & Core Backend APIs"],
        )
    )

    return tasks
