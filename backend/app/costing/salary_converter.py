from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_UP


def _q2(value: Decimal) -> Decimal:
    return value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


@dataclass(frozen=True)
class SalaryConversionResult:
    """Transparent breakdown of annual salary to productive hourly cost."""

    annual_salary: Decimal
    benefits_multiplier: Decimal
    overhead_multiplier: Decimal
    utilization_rate: Decimal
    annual_working_hours: Decimal
    total_employer_cost: Decimal
    productive_hours_per_year: Decimal
    productive_hourly_rate: Decimal


def convert_salary_to_productive_hourly_rate(
    *,
    annual_salary: Decimal,
    benefits_multiplier: Decimal,
    overhead_multiplier: Decimal,
    utilization_rate: Decimal,
    annual_working_hours: Decimal,
) -> SalaryConversionResult:
    """Convert annual employee compensation into productive hourly cost.

    Formula:
      total_employer_cost = annual_salary * benefits_multiplier * overhead_multiplier
      productive_hours_per_year = annual_working_hours * utilization_rate
      productive_hourly_rate = total_employer_cost / productive_hours_per_year
    """
    if annual_salary <= Decimal("0"):
        raise ValueError("annual_salary must be positive")
    if benefits_multiplier <= Decimal("0") or overhead_multiplier <= Decimal("0"):
        raise ValueError("benefits_multiplier and overhead_multiplier must be positive")
    if utilization_rate <= Decimal("0") or utilization_rate > Decimal("1"):
        raise ValueError("utilization_rate must be in (0, 1]")
    if annual_working_hours <= Decimal("0"):
        raise ValueError("annual_working_hours must be positive")

    total_employer_cost = _q2(annual_salary * benefits_multiplier * overhead_multiplier)
    productive_hours = _q2(annual_working_hours * utilization_rate)
    hourly_rate = _q2(total_employer_cost / productive_hours)

    return SalaryConversionResult(
        annual_salary=_q2(annual_salary),
        benefits_multiplier=benefits_multiplier,
        overhead_multiplier=overhead_multiplier,
        utilization_rate=utilization_rate,
        annual_working_hours=annual_working_hours,
        total_employer_cost=total_employer_cost,
        productive_hours_per_year=productive_hours,
        productive_hourly_rate=hourly_rate,
    )
