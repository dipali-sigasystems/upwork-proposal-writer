"""
Semantic Job Matcher Router.

Uses the unified `evaluate_freelancer` scoring function to:
1. Evaluate every candidate with the single, unified scoring algorithm.
2. Rank candidates by their true unified total_score.
3. Display the exact same Profile Match % and Project Fit % on the card as in the Suitability Report.
"""

import logging
from typing import List, Dict, Any
from fastapi import APIRouter, HTTPException, status
from app.schemas.matching import (
    JobRequirementInput,
    MatchResponse,
    ProfileMatchResult
    
)


from app.schemas.profile import ProfileResponse
from app.services import supabase_service
from app.services.evaluation_service import evaluate_freelancer

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/match", tags=["Semantic Matcher"])


def _build_match_reasons(matched_skills: List[str], similarity_pct: float, best_project: Dict[str, Any]) -> List[str]:
    """Helper to synthesize human-readable justification for the candidate match."""
    reasons: List[str] = []
    if matched_skills:
        reasons.append(f"Direct alignment on target skills: {', '.join(matched_skills[:4])}")

    if similarity_pct >= 80.0:
        reasons.append("High overall suitability across requirements, experience, and verified projects")
    elif similarity_pct >= 60.0:
        reasons.append("Solid capability match with relevant workflows and tools")
    else:
        reasons.append("Partial capability match")

    if best_project:
        reasons.append(f"Verified Case Study: {best_project.get('title')} ({round(best_project.get('score', 0))}% fit)")

    return reasons


@router.post(
    "",
    response_model=MatchResponse,
    summary="Match job requirements against profiles using unified evaluation",
    description="Evaluates all profiles with the unified evaluate_freelancer scoring engine and ranks them by suitability."
)
def match_job_requirements(job_input: JobRequirementInput) -> MatchResponse:
    """
    Evaluates freelancer profiles against the job post using the unified scoring engine.
    Ensures that card scores and Suitability Report scores are 100% identical.
    """
    try:
        # Step 1: Fetch all profiles from Supabase/cache
        all_profiles = supabase_service.list_profiles()
        if not all_profiles:
            return MatchResponse(total_profiles=0, matches=[])

        evaluated_matches = []

        for p_resp in all_profiles:
            profile_dict = p_resp.dict() if hasattr(p_resp, "dict") else dict(p_resp)
            pid = str(profile_dict.get("id"))

            # Fetch portfolio projects for this freelancer
            try:
                portfolio_projects = supabase_service.list_portfolio_projects(profile_id=pid)
            except Exception:
                portfolio_projects = []

            # Step 2: Run the SINGLE UNIFIED SCORING FUNCTION
            eval_res = evaluate_freelancer(
                job_title=job_input.job_title,
                job_description=job_input.job_description,
                freelancer=profile_dict,
                portfolio_projects=portfolio_projects,
                required_skills=job_input.required_skills,
                budget_or_rate=job_input.budget_or_rate,
                deadline=getattr(job_input, "deadline", None),
                debug=False,
            )

            total_score = eval_res["final_score"]
            best_project = eval_res.get("best_project")
            portfolio_fit_pct = best_project["score"] if best_project else 0.0

            # Step 3: Package result
            top_project_dict = None
            if best_project:
                top_project_dict = {
                    "id": str(best_project.get("id")),
                    "title": best_project.get("title"),
                    "role": best_project.get("role", ""),
                    "project_description": best_project.get("project_description", ""),
                    "skills": best_project.get("skills", []),
                    "project_overview": best_project.get("project_overview", ""),
                    "related_builds": best_project.get("related_builds", ""),
                    "live_url": best_project.get("live_url", ""),
                    "measurable_outcome": best_project.get("project_description", ""),
                    "score": best_project.get("score", 0.0),
                }

            reasons = _build_match_reasons(eval_res["matched_skills"], total_score, best_project)

            evaluated_matches.append({
                "profile": p_resp,
                "similarity_percentage": total_score,          # Card score = Unified Final Score
                "matched_skills": eval_res["matched_skills"],
                "match_reasons": reasons,
                "portfolio_similarity": portfolio_fit_pct,     # Project Fit % = Best Project Score
                "top_project": top_project_dict,
                "evaluation": eval_res,                        # Embedded full evaluation result!
                "total_score": total_score,
            })

        # Step 4: Rank candidates by total unified score descending
        evaluated_matches.sort(key=lambda x: x["total_score"], reverse=True)
        top_candidates = evaluated_matches[:job_input.match_count]

        # Convert to ProfileMatchResult objects
        results: List[ProfileMatchResult] = []
        for m in top_candidates:
            results.append(ProfileMatchResult(
                profile=m["profile"],
                similarity_percentage=m["similarity_percentage"],
                matched_skills=m["matched_skills"],
                match_reasons=m["match_reasons"],
                portfolio_similarity=m["portfolio_similarity"],
                top_project=m["top_project"],
            ))

        return MatchResponse(
            total_profiles=len(all_profiles),
            matches=results,
        )

    except Exception as e:
        logger.error(f"Error matching job requirements: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Semantic matching failed: {str(e)}"
        )
