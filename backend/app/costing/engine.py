from dataclasses import dataclass, field
from decimal import Decimal, ROUND_HALF_UP
from typing import Any, Dict, List, Optional

from app.costing.wbs import build_deterministic_wbs


def _q2(value: Decimal) -> Decimal:
    return value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


class MissingRateError(Exception):
    """Raised in strict mode when one or more required role rates are absent from DB."""

    def __init__(self, missing_roles: List[str]) -> None:
        self.missing_roles = missing_roles
        super().__init__(f"Missing regional rates for roles: {', '.join(missing_roles)}")


@dataclass(frozen=True)
class ConfigItem:
    key: str
    value: Decimal
    unit: str
    justification: str


@dataclass(frozen=True)
class RateEntry:
    role_code: str
    role_name: str
    hourly_rate: Decimal
    currency: str
    source_label: str
    is_demo: bool
    matched_city: Optional[str] = None
    verification_status: str = "verified"
    source_url: Optional[str] = None
    collection_date: Optional[str] = None
    fallback_used: Optional[str] = None


@dataclass(frozen=True)
class TaskInput:
    title: str
    role_code: str
    estimated_hours: Decimal
    complexity: str = "medium"
    risk_allowance_hours: Decimal = Decimal("0.00")
    infrastructure_requirement: str = "Standard"
    dependencies: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class CostEngineInput:
    category: str
    region: str
    city: Optional[str]
    rate_type: str
    currency: str
    complexity_level: str = "medium"
    security_level: str = "standard"
    data_volume: str = "medium"
    modules: List[str] = field(default_factory=list)
    integrations: List[str] = field(default_factory=list)
    explicit_tasks: Optional[List[TaskInput]] = None
    strict_rates: bool = False
    sourced_monthly_cloud: Optional[Decimal] = None
    cloud_sourcing_note: Optional[str] = None


@dataclass(frozen=True)
class TaskLineResult:
    title: str
    role_code: str
    role_name: str
    complexity: str
    base_hours: Decimal
    scenario_hours: Decimal
    risk_allowance_hours: Decimal
    hourly_rate: Optional[Decimal]
    line_cost: Optional[Decimal]
    rate_source: str
    verification_status: str
    source_url: Optional[str]
    is_demo: bool
    rate_missing: bool
    infrastructure_requirement: str
    dependencies: List[str]


@dataclass(frozen=True)
class ScenarioBreakdown:
    scenario: str
    hours_factor: Decimal
    total_hours: Decimal
    timeline_weeks: Decimal
    development_cost: Decimal
    infrastructure_setup: Decimal
    software_licenses: Decimal
    third_party_services: Decimal
    qa_and_testing: Decimal
    project_management: Decimal
    deployment: Decimal
    subtotal_before_contingency: Decimal
    contingency: Decimal
    taxable_base: Decimal
    applicable_taxes: Decimal
    total_project_cost: Decimal
    monthly_cloud: Decimal
    monthly_apis: Decimal
    monthly_subscriptions: Decimal
    monthly_monitoring: Decimal
    monthly_support: Decimal
    recurring_monthly_cost: Decimal
    annual_maintenance: Decimal
    annual_cost: Decimal
    assumptions: List[str]
    wbs_tasks: List[TaskLineResult]


@dataclass(frozen=True)
class CostEngineOutput:
    engine_version: str
    currency: str
    region: str
    city: Optional[str]
    rate_type: str
    confidence_level: str
    data_coverage_pct: Decimal
    uses_demo_rates: bool
    missing_rates: List[str]
    warnings: List[str]
    scenarios: Dict[str, ScenarioBreakdown]
    config_snapshot: Dict[str, Dict[str, Any]]
    component_sourcing: Dict[str, str] = field(default_factory=dict)
    rate_type_notice: Optional[str] = None
    is_partial: bool = False
    estimate_status: str = "complete"


def _is_demo_cfg(config_map: Dict[str, ConfigItem], *keys: str) -> bool:
    for k in keys:
        item = config_map.get(k)
        if item is None or "demo" in (item.justification or "").lower():
            return True
    return False


def _cfg(config_map: Dict[str, ConfigItem], key: str, default: str) -> Decimal:
    item = config_map.get(key)
    return item.value if item is not None else Decimal(default)


def _tax_key_for_region(region: str) -> str:
    return "tax_rate_india_gst" if region.strip().lower() == "india" else "tax_rate_default"


def calculate_project_estimate(
    *,
    engine_input: CostEngineInput,
    rates_by_role: Dict[str, RateEntry],
    config_map: Dict[str, ConfigItem],
) -> CostEngineOutput:
    """Pure deterministic bottom-up project cost calculation engine.

    Implements Section 3.4 & 3.5 formulas from docs/PROJECT_SPEC.md with zero LLM or random usage.
    """
    if engine_input.explicit_tasks is not None and len(engine_input.explicit_tasks) > 0:
        raw_tasks = engine_input.explicit_tasks
    else:
        templates = build_deterministic_wbs(
            category=engine_input.category,
            modules=engine_input.modules,
            integrations=engine_input.integrations,
            complexity_level=engine_input.complexity_level,
            security_level=engine_input.security_level,
            data_volume=engine_input.data_volume,
        )
        raw_tasks = [
            TaskInput(
                title=t.title,
                role_code=t.role_code,
                estimated_hours=t.base_hours,
                complexity=t.complexity,
                risk_allowance_hours=t.risk_allowance_hours,
                infrastructure_requirement=t.infrastructure_requirement,
                dependencies=t.dependencies,
            )
            for t in templates
        ]

    missing_roles: List[str] = []
    labour_demo = False
    resolved_roles_count = 0
    unique_roles = {t.role_code for t in raw_tasks}
    fallback_warnings: List[str] = []
    verification_statuses: set[str] = set()

    for role_code in sorted(unique_roles):
        rate = rates_by_role.get(role_code)
        if rate is None:
            missing_roles.append(role_code)
        else:
            resolved_roles_count += 1
            verification_statuses.add(rate.verification_status)
            if rate.is_demo:
                labour_demo = True
            if rate.fallback_used:
                fallback_warnings.append(rate.fallback_used)

    if missing_roles and engine_input.strict_rates:
        raise MissingRateError(missing_roles)

    coverage_pct = (
        _q2((Decimal(resolved_roles_count) / Decimal(len(unique_roles))) * Decimal("100"))
        if unique_roles
        else Decimal("0.00")
    )

    labour_sourcing = (
        "DEMO"
        if labour_demo
        else ("unavailable" if resolved_roles_count == 0 else "sourced")
    )
    has_sourced_cloud = engine_input.sourced_monthly_cloud is not None
    component_sourcing: Dict[str, str] = {
        "labour": labour_sourcing,
        "infra": (
            "partially sourced"
            if has_sourced_cloud and _is_demo_cfg(config_map, "infra_setup_base_amount")
            else ("DEMO" if _is_demo_cfg(config_map, "infra_setup_base_amount") else "sourced")
        ),
        "licenses": (
            "DEMO"
            if _is_demo_cfg(
                config_map,
                "software_licenses_base_amount",
                "third_party_per_integration_amount",
            )
            else "sourced"
        ),
        "monthly": (
            "partially sourced"
            if has_sourced_cloud
            and _is_demo_cfg(
                config_map,
                "monthly_apis_base_amount",
                "monthly_subscriptions_base_amount",
                "monthly_monitoring_base_amount",
                "monthly_support_base_amount",
            )
            else (
                "DEMO"
                if _is_demo_cfg(
                    config_map,
                    "monthly_cloud_base_amount",
                    "monthly_apis_base_amount",
                    "monthly_subscriptions_base_amount",
                    "monthly_monitoring_base_amount",
                    "monthly_support_base_amount",
                )
                else "sourced"
            )
        ),
        "ratios": "assumption",
        "tax_gst": "sourced" if engine_input.region.strip().lower() == "india" else "assumption",
    }
    demo_components = [k for k, v in component_sourcing.items() if v == "DEMO"]
    uses_demo = len(demo_components) > 0
    is_partial = len(missing_roles) > 0
    estimate_status = "partial" if is_partial else "complete"

    rate_type_notice = (
        "Employee cost (annual salary converted via documented benefits, overhead, and utilization) — agency billing rate nahi."
        if engine_input.rate_type.lower() == "employee"
        else None
    )

    warnings: List[str] = []
    if uses_demo:
        warnings.append(
            f"DEMO - UNVERIFIED components used ({', '.join(demo_components)}). "
            "Cost figures for DEMO components are placeholder estimates for development/testing only "
            "and do not represent verified market benchmarks."
        )
    warnings.extend(fallback_warnings)
    if missing_roles:
        warnings.append(
            f"PARTIAL ESTIMATE: Missing regional rates for roles ({', '.join(missing_roles)}) in "
            f"{engine_input.city or engine_input.region} ({engine_input.rate_type}, "
            f"{engine_input.currency}). Affected roles are marked unavailable (not priced at 0.00/hr); "
            "totals exclude those roles."
        )

    if (
        missing_roles
        or labour_demo
        or coverage_pct < Decimal("70.00")
        or "estimated" in verification_statuses
    ):
        confidence_level = "low"
    elif coverage_pct == Decimal("100.00") and verification_statuses == {"verified"}:
        confidence_level = "high"
    else:
        confidence_level = "medium"

    qa_ratio = _cfg(config_map, "qa_ratio", "0.15")
    pm_ratio = _cfg(config_map, "pm_ratio", "0.12")
    deployment_ratio = _cfg(config_map, "deployment_ratio", "0.05")
    annual_maint_ratio = _cfg(config_map, "annual_maintenance_ratio", "0.18")
    tax_key = _tax_key_for_region(engine_input.region)
    tax_rate = _cfg(config_map, tax_key, "0.18" if tax_key == "tax_rate_india_gst" else "0.00")

    base_infra_setup = _cfg(config_map, "infra_setup_base_amount", "25000.00")
    base_licenses = _cfg(config_map, "software_licenses_base_amount", "15000.00")
    base_third_party_per_int = _cfg(config_map, "third_party_per_integration_amount", "10000.00")
    base_monthly_cloud = _cfg(config_map, "monthly_cloud_base_amount", "12000.00")
    base_monthly_apis = _cfg(config_map, "monthly_apis_base_amount", "6000.00")
    base_monthly_subs = _cfg(config_map, "monthly_subscriptions_base_amount", "4000.00")
    base_monthly_monitoring = _cfg(config_map, "monthly_monitoring_base_amount", "3000.00")
    base_monthly_support = _cfg(config_map, "monthly_support_base_amount", "10000.00")

    productive_hrs_per_week = _cfg(config_map, "timeline_productive_hours_per_week", "35.00")
    effective_team_size = _cfg(config_map, "timeline_effective_team_size", "3.00")
    parallelism_efficiency = _cfg(config_map, "timeline_parallelism_efficiency", "0.80")
    min_timeline_weeks = _cfg(config_map, "timeline_min_weeks", "1.00")

    # Adjust baseline infra/API amounts deterministically if currency is USD vs INR
    currency_scale = Decimal("0.012") if engine_input.currency.upper() == "USD" else Decimal("1.00")

    scenario_specs = [
        (
            "minimum",
            _cfg(config_map, "scenario_min_hours_factor", "0.80"),
            _cfg(config_map, "contingency_min", "0.05"),
            Decimal("0.75"),
            [
                "Lean scope: core MVP features only with minimal customization.",
                "Hours scaled by scenario_min_hours_factor (0.80) excluding risk buffer.",
                "Minimum contingency (5%) and baseline single-region cloud footprint.",
            ],
        ),
        (
            "expected",
            _cfg(config_map, "scenario_expected_hours_factor", "1.00"),
            _cfg(config_map, "contingency_expected", "0.15"),
            Decimal("1.00"),
            [
                "Fair market scope: full functional modules, standard testing and documentation.",
                "Hours use baseline WBS (1.00x) plus 50% of task risk allowance.",
                "Standard contingency (15%) and production-ready cloud + monitoring setup.",
            ],
        ),
        (
            "premium",
            _cfg(config_map, "scenario_premium_hours_factor", "1.30"),
            _cfg(config_map, "contingency_premium", "0.25"),
            Decimal("1.50"),
            [
                "Enterprise scope: high-availability architecture, hardened security, full observability.",
                "Hours scaled by scenario_premium_hours_factor (1.30) plus 100% of task risk allowance.",
                "Enterprise contingency (25%) and redundant multi-AZ infrastructure + SLA support.",
            ],
        ),
    ]

    scenarios: Dict[str, ScenarioBreakdown] = {}
    for name, hours_factor, contingency_ratio, infra_tier_factor, assumptions in scenario_specs:
        wbs_lines: List[TaskLineResult] = []
        dev_cost = Decimal("0.00")
        total_hours = Decimal("0.00")

        for task in raw_tasks:
            rate = rates_by_role.get(task.role_code)
            rate_missing = rate is None
            hourly_rate: Optional[Decimal] = rate.hourly_rate if rate is not None else None
            role_name = rate.role_name if rate is not None else task.role_code
            rate_source = rate.source_label if rate is not None else "UNAVAILABLE"
            verif_status = rate.verification_status if rate is not None else "unavailable"
            src_url = rate.source_url if rate is not None else None
            is_demo_rate = rate.is_demo if rate is not None else False

            if name == "minimum":
                risk_hrs = Decimal("0.00")
            elif name == "expected":
                risk_hrs = _q2(task.risk_allowance_hours * Decimal("0.50"))
            else:
                risk_hrs = task.risk_allowance_hours

            scenario_hours = _q2((task.estimated_hours * hours_factor) + risk_hrs)
            line_cost: Optional[Decimal] = (
                _q2(scenario_hours * hourly_rate) if hourly_rate is not None else None
            )

            if line_cost is not None:
                dev_cost = _q2(dev_cost + line_cost)
            total_hours = _q2(total_hours + scenario_hours)

            wbs_lines.append(
                TaskLineResult(
                    title=task.title,
                    role_code=task.role_code,
                    role_name=role_name,
                    complexity=task.complexity,
                    base_hours=task.estimated_hours,
                    scenario_hours=scenario_hours,
                    risk_allowance_hours=risk_hrs,
                    hourly_rate=hourly_rate,
                    line_cost=line_cost,
                    rate_source=rate_source,
                    verification_status=verif_status,
                    source_url=src_url,
                    is_demo=is_demo_rate,
                    rate_missing=rate_missing,
                    infrastructure_requirement=task.infrastructure_requirement,
                    dependencies=task.dependencies,
                )
            )

        infra_setup = _q2(base_infra_setup * currency_scale * infra_tier_factor)
        software_licenses = _q2(base_licenses * currency_scale * infra_tier_factor)
        third_party_services = _q2(
            base_third_party_per_int
            * Decimal(max(1, len(engine_input.integrations)))
            * currency_scale
            * infra_tier_factor
        )
        qa_and_testing = _q2(dev_cost * qa_ratio)
        project_management = _q2(dev_cost * pm_ratio)
        deployment = _q2(dev_cost * deployment_ratio)

        subtotal_before_contingency = _q2(
            dev_cost
            + infra_setup
            + software_licenses
            + third_party_services
            + qa_and_testing
            + project_management
            + deployment
        )
        contingency = _q2(subtotal_before_contingency * contingency_ratio)
        taxable_base = _q2(subtotal_before_contingency + contingency)
        applicable_taxes = _q2(taxable_base * tax_rate)
        total_project_cost = _q2(taxable_base + applicable_taxes)

        if engine_input.sourced_monthly_cloud is not None:
            monthly_cloud = _q2(engine_input.sourced_monthly_cloud * infra_tier_factor)
        else:
            monthly_cloud = _q2(base_monthly_cloud * currency_scale * infra_tier_factor)
        monthly_apis = _q2(base_monthly_apis * currency_scale * infra_tier_factor)
        monthly_subscriptions = _q2(base_monthly_subs * currency_scale * infra_tier_factor)
        monthly_monitoring = _q2(base_monthly_monitoring * currency_scale * infra_tier_factor)
        monthly_support = _q2(base_monthly_support * currency_scale * infra_tier_factor)
        recurring_monthly_cost = _q2(
            monthly_cloud
            + monthly_apis
            + monthly_subscriptions
            + monthly_monitoring
            + monthly_support
        )
        annual_maintenance = _q2(dev_cost * annual_maint_ratio)
        annual_cost = _q2((Decimal("12") * recurring_monthly_cost) + annual_maintenance)

        # Dependency-aware critical-path + parallel capacity timeline
        task_hours_map = {t.title: t.scenario_hours for t in wbs_lines}
        task_deps_map = {t.title: t.dependencies for t in wbs_lines}
        memo_cp: Dict[str, Decimal] = {}
        visiting: set[str] = set()

        def _longest_chain(title: str) -> Decimal:
            if title in memo_cp:
                return memo_cp[title]
            if title in visiting:
                return task_hours_map.get(title, Decimal("0.00"))
            visiting.add(title)
            dep_max = Decimal("0.00")
            for dep in task_deps_map.get(title, []):
                if dep in task_hours_map:
                    dep_max = max(dep_max, _longest_chain(dep))
            visiting.remove(title)
            total_chain = task_hours_map.get(title, Decimal("0.00")) + dep_max
            memo_cp[title] = total_chain
            return total_chain

        critical_path_hours = max(
            (_longest_chain(t.title) for t in wbs_lines),
            default=Decimal("0.00"),
        )
        role_hours: Dict[str, Decimal] = {}
        for t in wbs_lines:
            role_hours[t.role_code] = role_hours.get(t.role_code, Decimal("0.00")) + t.scenario_hours
        role_bottleneck_hours = max(role_hours.values(), default=Decimal("0.00"))
        role_bottleneck_weeks = (
            _q2(role_bottleneck_hours / productive_hrs_per_week)
            if productive_hrs_per_week > 0
            else min_timeline_weeks
        )

        distinct_roles = Decimal(max(1, len(role_hours)))
        actual_squad_size = min(effective_team_size, distinct_roles)
        effective_parallelism = (
            Decimal("1.00") if actual_squad_size <= Decimal("1.00") else parallelism_efficiency
        )

        effective_weekly_capacity = (
            productive_hrs_per_week * actual_squad_size * effective_parallelism
        )
        effort_weeks = (
            _q2(total_hours / effective_weekly_capacity)
            if effective_weekly_capacity > 0
            else min_timeline_weeks
        )
        critical_path_weeks = (
            _q2(critical_path_hours / productive_hrs_per_week)
            if productive_hrs_per_week > 0
            else min_timeline_weeks
        )
        timeline_weeks = max(
            min_timeline_weeks,
            effort_weeks,
            critical_path_weeks,
            role_bottleneck_weeks,
        )

        scenario_assumptions = list(assumptions) + [
            (
                f"Timeline: max(min={min_timeline_weeks}w, effort={effort_weeks}w "
                f"[{total_hours}h / ({productive_hrs_per_week}h/wk x {actual_squad_size} active roles x {parallelism_efficiency} efficiency)], "
                f"critical_path={critical_path_weeks}w [{critical_path_hours}h / {productive_hrs_per_week}h/wk], "
                f"role_bottleneck={role_bottleneck_weeks}w [{role_bottleneck_hours}h / {productive_hrs_per_week}h/wk]) = {timeline_weeks}w."
            ),
            (
                "UNCALIBRATED HEURISTIC WARNING: Effort multipliers, QA/PM/deployment/contingency ratios, "
                "and timeline capacity parameters in estimation_config are uncalibrated heuristics "
                "(not derived from historical delivery actuals)."
            ),
        ]
        if rate_type_notice:
            scenario_assumptions.append(rate_type_notice)
        if engine_input.cloud_sourcing_note:
            scenario_assumptions.append(engine_input.cloud_sourcing_note)

        scenarios[name] = ScenarioBreakdown(
            scenario=name,
            hours_factor=hours_factor,
            total_hours=total_hours,
            timeline_weeks=timeline_weeks,
            development_cost=dev_cost,
            infrastructure_setup=infra_setup,
            software_licenses=software_licenses,
            third_party_services=third_party_services,
            qa_and_testing=qa_and_testing,
            project_management=project_management,
            deployment=deployment,
            subtotal_before_contingency=subtotal_before_contingency,
            contingency=contingency,
            taxable_base=taxable_base,
            applicable_taxes=applicable_taxes,
            total_project_cost=total_project_cost,
            monthly_cloud=monthly_cloud,
            monthly_apis=monthly_apis,
            monthly_subscriptions=monthly_subscriptions,
            monthly_monitoring=monthly_monitoring,
            monthly_support=monthly_support,
            recurring_monthly_cost=recurring_monthly_cost,
            annual_maintenance=annual_maintenance,
            annual_cost=annual_cost,
            assumptions=scenario_assumptions,
            wbs_tasks=wbs_lines,
        )

    config_snapshot = {
        k: {
            "value": str(v.value),
            "unit": v.unit,
            "justification": v.justification,
        }
        for k, v in sorted(config_map.items())
    }
    if has_sourced_cloud:
        config_snapshot["_cloud_pricing_sourced"] = {
            "value": str(engine_input.sourced_monthly_cloud),
            "unit": f"{engine_input.currency.upper()}/month",
            "justification": engine_input.cloud_sourcing_note or "Sourced from cloud_pricing table",
        }

    heuristic_warning = (
        "UNCALIBRATED HEURISTIC WARNING: estimation_config multipliers (QA/PM/contingency ratios, "
        "scenario factors, and timeline capacity) are uncalibrated heuristics until calibrated with historical actuals."
    )
    if heuristic_warning not in warnings:
        warnings.append(heuristic_warning)

    return CostEngineOutput(
        engine_version="deterministic-v1.0",
        currency=engine_input.currency.upper(),
        region=engine_input.region,
        city=engine_input.city,
        rate_type=engine_input.rate_type,
        confidence_level=confidence_level,
        data_coverage_pct=coverage_pct,
        uses_demo_rates=uses_demo,
        missing_rates=missing_roles,
        warnings=warnings,
        scenarios=scenarios,
        config_snapshot=config_snapshot,
        component_sourcing=component_sourcing,
        rate_type_notice=rate_type_notice,
        is_partial=is_partial,
        estimate_status=estimate_status,
    )
