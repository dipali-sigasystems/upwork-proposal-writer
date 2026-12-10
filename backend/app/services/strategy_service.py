"""
strategy_service.py — Proposal Strategy Recommendations

Analyzes job requirements against a freelancer's profile & portfolio using
evaluate_freelancer() (single source of truth for Match Score & Fit Score),
and calls Groq for structured strategy JSON with explicit fallback flagging.
"""

from __future__ import annotations
import json
import logging
import re
from typing import Any, Dict, List, Optional, Tuple

from app.schemas.proposal import ProposalStrategyRequest, ProposalStrategyResponse
from app.services.evaluation_service import evaluate_freelancer, split_job_requirements
from app.services.llm_client import chat_complete

logger = logging.getLogger(__name__)


def _select_best_format(
    job_description: str,
    best_project: Optional[Dict[str, Any]],
    budget_or_rate: Optional[str],
) -> Tuple[str, str]:
    """Deterministic format selection: strong metrics -> proof_first; short post -> concise; >$5k -> enterprise; else problem_solution."""
    word_count = len((job_description or "").split())

    proj_desc = (
        (best_project.get("project_description") or best_project.get("project_overview") or "")
        if best_project
        else ""
    )
    has_strong_metrics = len(re.findall(r"(\$[\d,\.]+[kmb]?|\d+x|\d+%\b|\d+[kmb]?\+|\d+ms\b)", proj_desc.lower())) >= 2

    if has_strong_metrics:
        return (
            "proof_first",
            f"Your top case study ('{best_project.get('title')}') has strong verified metrics — leading with proof wins immediate trust.",
        )

    if budget_or_rate and re.search(r"\$[5-9],?\d{3}|\$\d{2,},?\d{3}", budget_or_rate):
        return (
            "enterprise",
            "Budget signals an enterprise engagement — structured milestones, security, and testing fit best.",
        )

    if word_count < 35:
        return (
            "concise",
            "The job post is very short — a punchy under-100-word pitch respects the client's time.",
        )

    return (
        "problem_solution",
        "Clear technical requirements — diagnosing the core problem and outlining 3 concrete steps is strongest.",
    )


def generate_proposal_strategy(
    req: ProposalStrategyRequest,
    freelancer: Dict[str, Any],
    portfolio_projects: Optional[List[Dict[str, Any]]] = None,
) -> ProposalStrategyResponse:
    """Build a structured proposal strategy grounded in unified evaluation results."""
    eval_res = evaluate_freelancer(
        job_title=req.job_title,
        job_description=req.job_description,
        freelancer=freelancer,
        portfolio_projects=portfolio_projects or [],
        required_skills=req.required_skills,
        budget_or_rate=req.budget_or_rate,
        deadline=req.deadline,
        debug=False,
    )

    match_score = float(eval_res.get("final_score", 0.0))
    best_project = eval_res.get("best_project")
    rec_format, format_reason = _select_best_format(
        req.job_description, best_project, req.budget_or_rate
    )

    # Capabilities & outcomes only — never copy raw job title
    job_text_lower = f"{req.job_title} {req.job_description}".lower()
    matched_skills: List[str] = eval_res.get("matched_skills") or []
    tech_skills = [
        s for s in (freelancer.get("skills") or [])
        if s.lower() in job_text_lower or s in matched_skills
    ] or (freelancer.get("skills") or [])[:5]

    reqs = split_job_requirements(f"{req.job_title}. {req.job_description}")
    key_highlights = [
        r.strip() for r in reqs
        if len(r.strip()) > 6 and r.strip().lower() != req.job_title.strip().lower()
    ][:4] or [f"Deliverable: {', '.join(tech_skills[:3])}"]

    freelancer_strengths = [
        f"Verified stack: {', '.join(tech_skills[:6])}",
    ] + [
        s for s in (eval_res.get("experience_strengths") or [])
        if s.strip().lower() != req.job_title.strip().lower()
    ][:3]

    top_projects = eval_res.get("top_portfolio_projects") or []
    relevant_projects = [
        {
            "id": p.get("id"),
            "title": p.get("title", "Portfolio Project"),
            "score": round(float(p.get("score") or p.get("similarity_pct") or 0.0), 1),
            "project_description": p.get("project_description") or p.get("project_overview") or "",
            "skills": (p.get("skills") or [])[:5],
        }
        for p in top_projects[:3]
    ]

    primary_cs_title = relevant_projects[0]["title"] if relevant_projects else None
    do_not_cite = [p["title"] for p in relevant_projects[1:]]
    gaps_to_address = [str(g).strip() for g in (eval_res.get("experience_gaps") or []) if str(g).strip()]

    rate = float(freelancer.get("hourly_rate") or 0.0)
    budget_note = (
        f"Rate (${rate:g}/hr) vs client budget ({req.budget_or_rate}): offer milestone-based pricing."
        if req.budget_or_rate
        else "No budget stated: omit pricing."
    )

    recommended_approach = [
        f"Open with the result and real metrics from '{primary_cs_title or 'your top case study'}'.",
        f"Connect {', '.join(tech_skills[:3])} directly to the client's deliverables.",
        "Outline concrete implementation steps using the job's own nouns.",
        "End with one specific technical question about their setup.",
    ]

    ai_fallback = False
    ai_error: Optional[str] = None

    strategy_prompt = (
        f"Freelancer: {freelancer.get('name', '')}, {freelancer.get('title', '')}, ${rate:g}/hr\n"
        f"Skills: {', '.join(tech_skills)}\n"
        f"Job Title: {req.job_title}\n"
        f"Job Description: {req.job_description}\n"
        f"Client Budget: {req.budget_or_rate or 'Not specified'}\n"
        f"Match Score: {match_score}\n"
        f"Recommended Format: {rec_format}\n"
        f"Primary Case Study: {primary_cs_title or 'None'}\n"
        f"Secondary (do_not_cite): {do_not_cite}\n\n"
        "Rules: highlights and strengths must be capabilities and outcomes (never copy job title or sentences from job description). "
        "approach_steps[0] must be 'Open with the result and metrics', never 'repeat the job title'. "
        "If the freelancer has proof for a requirement, do not call it a gap.\n"
        'Return ONLY valid JSON: {"match_score": number, "recommended_format": string, "format_reason": string, '
        '"highlights": [string], "strengths": [string], "primary_case_study": string, '
        '"do_not_cite": [string], "budget_note": string, "approach_steps": [string]}'
    )

    raw, _, err = chat_complete(
        [{"role": "user", "content": strategy_prompt}],
        max_tokens=450,
        temperature=0.3,
    )
    if raw:
        try:
            m = re.search(r"\{[\s\S]*\}", raw)
            if m:
                parsed = json.loads(m.group(0))
                if isinstance(parsed.get("highlights"), list) and parsed["highlights"]:
                    key_highlights = [str(x).strip() for x in parsed["highlights"][:4] if str(x).strip()]
                if isinstance(parsed.get("strengths"), list) and parsed["strengths"]:
                    freelancer_strengths = [str(x).strip() for x in parsed["strengths"][:4] if str(x).strip()]
                if isinstance(parsed.get("approach_steps"), list) and len(parsed["approach_steps"]) >= 3:
                    recommended_approach = [str(x).strip() for x in parsed["approach_steps"][:4] if str(x).strip()]
                if parsed.get("format_reason"):
                    format_reason = str(parsed["format_reason"]).strip()
                if parsed.get("budget_note"):
                    budget_note = str(parsed["budget_note"]).strip()
        except Exception as parse_err:
            ai_fallback = True
            ai_error = f"Invalid strategy JSON from Groq: {parse_err}"
            logger.error(ai_error)
    else:
        ai_fallback = True
        ai_error = err or "Groq strategy call failed."

    return ProposalStrategyResponse(
        job_title=req.job_title,
        freelancer_name=freelancer.get("name", ""),
        match_score=match_score,
        recommendation=eval_res.get("recommendation", "Review"),
        recommended_format=rec_format,
        format_reason=format_reason,
        key_highlights=key_highlights,
        freelancer_strengths=freelancer_strengths,
        relevant_portfolio_projects=relevant_projects,
        recommended_approach=recommended_approach,
        primary_case_study=primary_cs_title,
        do_not_cite=do_not_cite,
        gaps_to_address=gaps_to_address,
        budget_note=budget_note,
        ai_fallback=ai_fallback,
        ai_error=ai_error,
    )
