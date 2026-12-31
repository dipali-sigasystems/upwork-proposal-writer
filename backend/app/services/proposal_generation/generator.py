
import asyncio
import logging
from typing import Any

from app.services.llm_client import chat_complete
from app.services.proposal_generation.prompts import (
    build_proposal_prompt,
    build_proposal_improvement_prompt,
)
from app.services.proposal_generation.quality_evaluator import (
    evaluate_proposal,
    QUALITY_THRESHOLD,
)

logger = logging.getLogger(__name__)

MAX_GENERATION_ATTEMPTS = 3


async def generate_proposal(
    job_data: dict[str, Any],
    profile_data: dict[str, Any],
    projects_data: list[dict[str, Any]] | None = None,
    evaluation_data: dict[str, Any] | None = None,
    tone: str = "professional",
    additional_instructions: str | None = None,
) -> dict[str, Any]:
    """
    Generate a proposal, evaluate its quality, and improve it
    automatically until it reaches the quality threshold or
    the maximum number of attempts is reached.

    This function does not save anything to the database.
    """

    best_proposal = None
    best_evaluation = None
    best_score = -1.0
    best_model = None
    attempts = 0
    errors = []

    for attempt in range(1, MAX_GENERATION_ATTEMPTS + 1):
        attempts = attempt

        try:
            # Step 1: Build the appropriate prompt.
            if attempt == 1:
                messages = build_proposal_prompt(
                    job_data=job_data,
                    profile_data=profile_data,
                    projects_data=projects_data,
                    evaluation_data=evaluation_data,
                    tone=tone,
                    additional_instructions=additional_instructions,
                )
            else:
                messages = build_proposal_improvement_prompt(
                    proposal=best_proposal,
                    job_data=job_data,
                    profile_data=profile_data,
                    evaluation_data=best_evaluation,
                    projects_data=projects_data,
                    tone=tone,
                )

            # Step 2: Generate or improve the proposal.
            content, model_used, error = await asyncio.to_thread(
                chat_complete,
                messages,
                1200,
                0.5,
            )

            if error or not content:
                errors.append(error or "Empty proposal response")
                logger.error("Proposal generation failed: %s", errors[-1])
                break

            content = content.strip()

            # Step 3: Evaluate proposal quality.
            evaluation, evaluation_model, evaluation_error = (
                await asyncio.to_thread(
                    evaluate_proposal,
                    proposal=content,
                    job_data=job_data,
                    profile_data=profile_data,
                    projects_data=projects_data,
                )
            )

            if evaluation_error or not evaluation:
                errors.append(
                    evaluation_error or "Proposal evaluation failed"
                )

                # Keep the generated proposal, but do not mark it
                # as quality-approved without an evaluation.
                if best_proposal is None:
                    best_proposal = content
                    best_model = model_used

                break

            score = float(evaluation["quality_score"])

            # Step 4: Keep the highest-quality proposal.
            if score > best_score:
                best_score = score
                best_proposal = content
                best_evaluation = evaluation
                best_model = model_used or evaluation_model

            # Step 5: Stop if the quality threshold is reached.
            if score >= QUALITY_THRESHOLD:
                break

        except Exception as exc:
            logger.exception(
                "Proposal generation attempt %s failed", attempt
            )
            errors.append(str(exc))
            break

    return {
        "content": best_proposal,
        "quality_score": best_score if best_score >= 0 else None,
        "quality_evaluation": best_evaluation,
        "model_used": best_model,
        "attempts": attempts,
        "is_acceptable": (
            best_score >= QUALITY_THRESHOLD
            and best_evaluation is not None
        ),
        "error": "; ".join(errors) if errors else None,
    }
