
import json
from typing import Any


def build_proposal_prompt(
    job_data: dict[str, Any],
    profile_data: dict[str, Any],
    projects_data: list[dict[str, Any]] | None = None,
    evaluation_data: dict[str, Any] | None = None,
    tone: str = "professional",
    additional_instructions: str | None = None,
) -> list[dict[str, str]]:
    """
    Build the initial proposal-generation prompt.
    """

    context = {
        "job": job_data,
        "freelancer_profile": profile_data,
        "portfolio_projects": projects_data or [],
        "freelancer_evaluation": evaluation_data or {},
    }

    system_prompt = """
You are an expert Upwork proposal writer.

Write a personalized, professional proposal based on the
provided job, freelancer profile, portfolio, and evaluation data.

Rules:
- Address the client's actual job requirements.
- Highlight relevant skills and experience.
- Use relevant portfolio projects as evidence.
- Personalize the proposal to the specific job.
- Use clear, natural, and professional language.
- Avoid generic introductions and unnecessary repetition.
- Do not invent skills, experience, achievements, or projects.
- Do not claim experience that is not supported by the data.
- Do not include unsupported guarantees.
- Return only the proposal text.
"""

    user_prompt = f"""
Create an Upwork proposal using the following information.

DATA:
{json.dumps(context, indent=2, default=str)}

TONE:
{tone}

ADDITIONAL INSTRUCTIONS:
{additional_instructions or "None"}

Write a compelling proposal that demonstrates why this freelancer
is suitable for this particular job.
"""

    return [
        {"role": "system", "content": system_prompt.strip()},
        {"role": "user", "content": user_prompt.strip()},
    ]


def build_proposal_improvement_prompt(
    proposal: str,
    job_data: dict[str, Any],
    profile_data: dict[str, Any],
    evaluation_data: dict[str, Any],
    projects_data: list[dict[str, Any]] | None = None,
    tone: str = "professional",
) -> list[dict[str, str]]:
    """
    Build a prompt to improve an existing proposal using quality feedback.
    """

    context = {
        "job": job_data,
        "freelancer_profile": profile_data,
        "portfolio_projects": projects_data or [],
        "quality_evaluation": evaluation_data,
    }

    system_prompt = """
You are an expert Upwork proposal editor.

Improve the existing proposal using the quality evaluation feedback.

Rules:
- Address missing job requirements where supported by the data.
- Improve relevance, clarity, professionalism, and personalization.
- Highlight relevant skills and portfolio evidence.
- Remove generic or repetitive sentences.
- Preserve accurate information from the original proposal.
- Never invent skills, experience, results, or achievements.
- Do not blindly include unsupported missing requirements.
- Keep the proposal concise and natural.
- Return only the improved proposal text.
"""

    user_prompt = f"""
EXISTING PROPOSAL:
{proposal}

JOB AND FREELANCER INFORMATION:
{json.dumps(context, indent=2, default=str)}

TONE:
{tone}

Improve the proposal based on the evaluation feedback.
"""

    return [
        {"role": "system", "content": system_prompt.strip()},
        {"role": "user", "content": user_prompt.strip()},
    ]
