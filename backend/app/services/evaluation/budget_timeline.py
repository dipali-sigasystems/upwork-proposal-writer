
"""
Budget and timeline evaluation.

Responsibilities:
- Parse hourly budget ranges.
- Compare freelancer hourly rates with job budgets.
- Avoid unsupported fixed-price estimates.
- Evaluate deadline feasibility using transparent heuristics.
"""

import re
from typing import Any

from app.services.evaluation.helpers import (
    clean_text,
    safe_float,
)


# ---------------------------------------------------------------------
# Budget evaluation
# ---------------------------------------------------------------------

def _extract_hourly_budget(
    budget_str: Any,
) -> tuple[float | None, float | None]:
    """
    Extract minimum and maximum hourly rates.

    Examples:
        $20-$40/hr
        $20 - $40 per hour
        $30/hr

    Returns:
        (minimum, maximum)
    """
    text = clean_text(budget_str).casefold()

    if not text:
        return None, None

    # Do not treat fixed-price budgets as hourly budgets.
    if any(
        term in text
        for term in (
            "fixed",
            "fixed price",
            "fixed-price",
            "project budget",
        )
    ):
        return None, None

    if not any(
        term in text
        for term in (
            "/hr",
            "per hour",
            "hourly",
            "hr",
        )
    ):
        return None, None

    numbers = re.findall(
        r"\d+(?:,\d{3})*(?:\.\d+)?",
        text,
    )

    values = [
        float(number.replace(",", ""))
        for number in numbers
    ]

    if not values:
        return None, None

    if len(values) == 1:
        return values[0], values[0]

    return min(values), max(values)


def evaluate_budget(
    hourly_rate: Any,
    budget_str: Any,
) -> dict[str, Any]:
    """
    Evaluate freelancer hourly rate against job hourly budget.

    Fixed-price budgets are marked unavailable because an hourly
    rate alone cannot establish total project cost compatibility.
    """
    rate = safe_float(hourly_rate)

    minimum, maximum = _extract_hourly_budget(
        budget_str
    )

    if rate is None or rate <= 0:
        return {
            "score": None,
            "compatible": None,
            "unavailable": True,
            "budget_min": minimum,
            "budget_max": maximum,
            "note": "Freelancer hourly rate is unavailable or invalid.",
        }

    if minimum is None or maximum is None:
        return {
            "score": None,
            "compatible": None,
            "unavailable": True,
            "budget_min": None,
            "budget_max": None,
            "note": "Could not parse an hourly job budget.",
        }

    # Rate inside the job budget.
    if minimum <= rate <= maximum:
        return {
            "score": 100.0,
            "compatible": True,
            "unavailable": False,
            "budget_min": minimum,
            "budget_max": maximum,
            "note": "Freelancer rate is within the job budget.",
        }

    # Freelancer rate is below the budget.
    if rate < minimum:
        return {
            "score": 100.0,
            "compatible": True,
            "unavailable": False,
            "budget_min": minimum,
            "budget_max": maximum,
            "note": "Freelancer rate is below the job budget range.",
        }

    # Freelancer rate exceeds the maximum budget.
    excess_percentage = (
        (rate - maximum) / maximum
    ) * 100

    score = max(
        0.0,
        100.0 - excess_percentage,
    )

    return {
        "score": round(score, 2),
        "compatible": False,
        "unavailable": False,
        "budget_min": minimum,
        "budget_max": maximum,
        "note": (
            f"Freelancer rate exceeds the maximum budget "
            f"by {excess_percentage:.1f}%."
        ),
    }


# ---------------------------------------------------------------------
# Timeline evaluation
# ---------------------------------------------------------------------

def _parse_duration_days(
    deadline: Any,
) -> float | None:
    """
    Parse common deadline formats into days.

    Supported examples:
        1 day
        2 days
        1 week
        2 weeks
        1 month
        30 days

    Does not guess unknown deadlines.
    """
    text = clean_text(deadline).casefold()

    if not text:
        return None

    if text in {"today", "tomorrow"}:
        return 1.0

    match = re.search(
        r"(\d+(?:\.\d+)?)\s*"
        r"(day|days|d|week|weeks|wk|wks|month|months|mo)",
        text,
    )

    if not match:
        return None

    amount = float(match.group(1))
    unit = match.group(2)

    if unit in {"day", "days", "d"}:
        return amount

    if unit in {"week", "weeks", "wk", "wks"}:
        return amount * 7

    if unit in {"month", "months", "mo"}:
        return amount * 30

    return None


def evaluate_timeline(
    deadline: Any,
    job_description: str | None = None,
    estimated_duration_days: Any = None,
) -> dict[str, Any]:
    """
    Evaluate whether a stated deadline appears feasible.

    If an estimated implementation duration is supplied, compare
    the deadline against it.

    Otherwise, return a heuristic score based on available deadline
    information. This score is not a verified delivery estimate.
    """
    deadline_days = _parse_duration_days(deadline)

    if deadline_days is None:
        return {
            "score": None,
            "compatible": None,
            "deadline_days": None,
            "unavailable": True,
            "note": "Could not determine the job deadline.",
        }

    estimated_days = safe_float(
        estimated_duration_days
    )

    if estimated_days is not None:
        if estimated_days <= 0:
            return {
                "score": None,
                "compatible": None,
                "deadline_days": deadline_days,
                "unavailable": True,
                "note": "Estimated duration must be positive.",
            }

        ratio = deadline_days / estimated_days

        if ratio >= 1.5:
            score = 100.0
            compatible = True
        elif ratio >= 1.0:
            score = 75.0
            compatible = True
        else:
            score = max(
                0.0,
                ratio * 75.0,
            )
            compatible = False

        return {
            "score": round(score, 2),
            "compatible": compatible,
            "deadline_days": deadline_days,
            "estimated_duration_days": estimated_days,
            "unavailable": False,
            "note": (
                "Deadline evaluated against the supplied "
                "estimated implementation duration."
            ),
        }

    # Fallback heuristic when no implementation estimate exists.
    if deadline_days <= 1:
        score = 35.0
    elif deadline_days <= 3:
        score = 50.0
    elif deadline_days <= 7:
        score = 65.0
    elif deadline_days <= 14:
        score = 85.0
    else:
        score = 100.0

    return {
        "score": score,
        "compatible": None,
        "deadline_days": deadline_days,
        "unavailable": False,
        "note": (
            "Heuristic deadline score; actual feasibility "
            "requires an implementation duration estimate."
        ),
    }
