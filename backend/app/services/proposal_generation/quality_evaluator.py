
"""
Proposal quality evaluation module.

Responsibilities:
- Evaluate generated proposals against job requirements.
- Check relevant skill coverage.
- Identify requirements not addressed in the proposal.
- Evaluate clarity, professionalism and personalization.
- Generate improvement suggestions.
- Return a structured quality evaluation.
"""

import json
import logging
import re
from typing import Any

from app.services.llm_client import chat_complete

logger = logging.getLogger(__name__)

QUALITY_THRESHOLD = 75


def _build_evaluation_prompt(
    proposal: str,
    job_data: dict[str, Any],
    profile_data: dict[str, Any],
    projects_data: list[dict[str, Any]] | None = None,
) -> list[dict[str, str]]:
    """
    Build messages for evaluating proposal quality.
    """

    context = {
        "job": job_data,
        "freelancer_profile": profile_data,
        "portfolio_projects": projects_data or [],
        "proposal": proposal,
    }

    system_prompt = """
You are an expert Upwork proposal quality evaluator.

Evaluate the proposal using the supplied job, freelancer,
portfolio and proposal information.

Evaluate these six criteria:

1. job_relevance:
   Does the proposal address the client's actual requirements?

2. skill_coverage:
   Does the proposal demonstrate relevant required skills?

3. requirement_coverage:
   Does the proposal address the important job requirements?

4. clarity:
   Is the proposal clear, readable and well organized?

5. professionalism:
   Is the language professional and appropriate?

6. personalization:
   Is the proposal specific to this freelancer and job?

Scoring rules:
- Give every criterion a score between 0 and 100.
- Calculate an overall quality_score between 0 and 100.
- Do not reward unsupported claims.
- Do not assume a freelancer lacks a skill just because
  the proposal does not mention it.
- Distinguish requirements not addressed in the proposal
  from skills or experience the freelancer does not possess.
- Only use the supplied information.
- Missing requirements should refer to job requirements
  not adequately addressed by the proposal.
- Provide specific and actionable improvement suggestions.

Return ONLY valid JSON in this exact structure:

{
    "quality_score": 0,
    "criteria_scores": {
        "job_relevance": 0,
        "skill_coverage": 0,
        "requirement_coverage": 0,
        "clarity": 0,
        "professionalism": 0,
        "personalization": 0
    },
    "covered_requirements": [],
    "missing_requirements": [],
    "strengths": [],
    "weaknesses": [],
    "improvement_suggestions": [],
    "summary": ""
}

Do not include markdown code fences or additional text.
"""

    user_prompt = f"""
Evaluate the following Upwork proposal.

CONTEXT:
{json.dumps(context, indent=2, ensure_ascii=False, default=str)}

Return the evaluation in the required JSON structure.
"""

    return [
        {"role": "system", "content": system_prompt.strip()},
        {"role": "user", "content": user_prompt.strip()},
    ]


def _parse_evaluation_response(response: str) -> dict[str, Any]:
    """
    Parse and validate Gemini's JSON evaluation response.
    """

    cleaned = response.strip()

    # Handle responses wrapped in JSON markdown fences.
    cleaned = re.sub(
        r"^```(?:json)?\s*|\s*```$",
        "",
        cleaned,
        flags=re.IGNORECASE,
    ).strip()

    try:
        result = json.loads(cleaned)
    except json.JSONDecodeError as exc:
        raise ValueError(
            f"Invalid JSON returned by Gemini: {exc}"
        ) from exc

    if not isinstance(result, dict):
        raise ValueError("Evaluation response must be a JSON object.")

    required_fields = [
        "quality_score",
        "criteria_scores",
        "covered_requirements",
        "missing_requirements",
        "strengths",
        "weaknesses",
        "improvement_suggestions",
        "summary",
    ]

    for field in required_fields:
        if field not in result:
            raise ValueError(
                f"Evaluation response is missing field: {field}"
            )

    def validate_score(value: Any, field_name: str) -> float:
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise ValueError(f"{field_name} must be numeric.")

        if not 0 <= value <= 100:
            raise ValueError(f"{field_name} must be between 0 and 100.")

        return float(value)

    result["quality_score"] = validate_score(
        result["quality_score"],
        "quality_score",
    )

    criteria = result["criteria_scores"]

    if not isinstance(criteria, dict):
        raise ValueError("criteria_scores must be an object.")

    expected_criteria = [
        "job_relevance",
        "skill_coverage",
        "requirement_coverage",
        "clarity",
        "professionalism",
        "personalization",
    ]

    for criterion in expected_criteria:
        if criterion not in criteria:
            raise ValueError(
                f"Missing criterion score: {criterion}"
            )

        criteria[criterion] = validate_score(
            criteria[criterion],
            criterion,
        )

    list_fields = [
        "covered_requirements",
        "missing_requirements",
        "strengths",
        "weaknesses",
        "improvement_suggestions",
    ]

    for field in list_fields:
        if not isinstance(result[field], list):
            raise ValueError(f"{field} must be a list.")

        if not all(isinstance(item, str) for item in result[field]):
            raise ValueError(f"All items in {field} must be strings.")

    if not isinstance(result["summary"], str):
        raise ValueError("summary must be a string.")

    return result


def evaluate_proposal(
    proposal: str,
    job_data: dict[str, Any],
    profile_data: dict[str, Any],
    projects_data: list[dict[str, Any]] | None = None,
) -> tuple[dict[str, Any] | None, str | None, str | None]:
    """
    Evaluate generated proposal quality using Gemini.

    Returns:
        (evaluation_result, model_used, error_message)
    """

    if not proposal or not proposal.strip():
        return None, None, "Proposal content cannot be empty."

    try:
        messages = _build_evaluation_prompt(
            proposal=proposal,
            job_data=job_data,
            profile_data=profile_data,
            projects_data=projects_data,
        )

        response, model_used, error = chat_complete(
            messages=messages,
            max_tokens=1200,
            temperature=0.1,
        )

        if error:
            return None, model_used, error

        if not response:
            return None, model_used, "Gemini returned an empty evaluation."

        evaluation = _parse_evaluation_response(response)

        evaluation["quality_threshold"] = QUALITY_THRESHOLD
        evaluation["is_acceptable"] = (
            evaluation["quality_score"] >= QUALITY_THRESHOLD
        )

        return evaluation, model_used, None

    except (ValueError, TypeError, KeyError) as exc:
        logger.exception("Proposal evaluation validation failed.")
        return None, None, str(exc)

    except Exception as exc:
        logger.exception("Unexpected proposal evaluation error.")
        return None, None, str(exc)
