"""
decision_service.py — Rule-based Proposal Assessment

Computes a fit_score (0-100) and returns a structured assessment dict:
  - confidence_level: "High" | "Medium" | "Low"
  - decision:         "Send" | "Send with Modifications" | "Do Not Send"
  - fit_score:        float (0-100)
  - reasons:          list[str] (positive signals)
  - concerns:         list[str] (missing requirements, no metrics, rate above budget, etc.)
  - modifications:    list[str] (actionable fix per concern)

Scoring breakdown:
  40% Skill overlap (skills vs job skills)
  40% Requirement coverage (requirements covered in skills or proposal)
  10% Proposal contains case study metrics
  10% Rate within budget
"""

from __future__ import annotations
import re
from typing import Any, List, Dict, Optional

# Common English stopwords to ignore when analyzing requirement coverage
STOPWORDS = {
    "a", "about", "above", "after", "again", "against", "all", "also", "am", "an", "and", "any", "are",
    "as", "at", "be", "because", "been", "before", "being", "below", "between", "both", "build", "building",
    "built", "but", "by", "can", "could", "create", "creating", "design", "designing", "did", "do", "does",
    "doing", "down", "during", "each", "few", "for", "from", "further", "had", "has", "have", "having",
    "he", "her", "here", "hers", "herself", "him", "himself", "his", "how", "i", "if", "in", "into", "is",
    "it", "its", "itself", "just", "make", "making", "me", "more", "most", "must", "my", "myself", "need",
    "needed", "no", "nor", "not", "of", "off", "on", "once", "only", "or", "other", "ought", "our", "ours",
    "ourselves", "out", "over", "own", "same", "she", "should", "so", "some", "such", "than", "that", "the",
    "their", "theirs", "them", "themselves", "then", "there", "these", "they", "this", "those", "through",
    "to", "too", "under", "until", "up", "very", "was", "we", "were", "what", "when", "where", "which",
    "while", "who", "whom", "why", "will", "with", "would", "you", "your", "yours", "yourself", "yourselves"
}


def _normalize(text: str) -> str:
    """Normalize text: lowercased, stripped of non-alphanumeric chars except spaces."""
    return re.sub(r"[^\w\s]", "", str(text).lower()).strip()


def _normalize_list(items: Any) -> List[str]:
    """Return cleaned non-empty strings from list."""
    if not items:
        return []
    return [str(x).strip() for x in items if str(x).strip()]


def _extract_metric_tokens(metric: str) -> List[str]:
    """Extract numeric/percentage/multiplier tokens like '$2.2M', '4x', '100k', '20'."""
    raw = metric.lower()
    tokens = re.findall(r"[\$\£\€]?\d[\d,\.]*[kmb%x\+]?", raw)
    return [t.strip() for t in tokens if len(t.strip()) >= 2]


def assess(
    job_skills: List[str],
    job_requirements: List[str],
    case_study: Dict[str, Any],
    proposal_text: str,
    freelancer_rate: Optional[float],
    client_budget: Optional[float],
    freelancer_skills: Optional[List[str]] = None,
    **kwargs: Any,
) -> Dict[str, Any]:
    """
    Deterministic rule-based proposal assessment.
    """
    job_skills = _normalize_list(job_skills)
    job_requirements = _normalize_list(job_requirements)
    case_study = case_study or {}
    cs_skills = _normalize_list(case_study.get("skills", []))
    outcome_metrics = _normalize_list(case_study.get("outcome_metrics", []))
    fl_skills = _normalize_list(freelancer_skills) if freelancer_skills else cs_skills
    proposal_raw = str(proposal_text or "")
    proposal_lower = proposal_raw.lower()

    reasons: List[str] = []
    concerns: List[str] = []
    modifications: List[str] = []

    # ── 1. Skill Overlap (40%) ────────────────────────────────────────────────
    fl_skills_normalized = {_normalize(s) for s in fl_skills if _normalize(s)}
    
    if not job_skills:
        skill_ratio = 1.0
        matched_skills = []
        missing_skills = []
    else:
        matched_skills = [
            s for s in job_skills
            if _normalize(s) in fl_skills_normalized or any(_normalize(s) in f or f in _normalize(s) for f in fl_skills_normalized)
        ]
        missing_skills = [s for s in job_skills if s not in matched_skills]
        skill_ratio = len(matched_skills) / len(job_skills)

    skill_score = round(skill_ratio * 100, 1)

    if matched_skills:
        reasons.append(f"Strong skill alignment: {', '.join(matched_skills[:4])}")
    if missing_skills:
        concerns.append(f"Missing required skills: {', '.join(missing_skills)}")
        modifications.append(
            f"Address missing skill{'s' if len(missing_skills) > 1 else ''} ({', '.join(missing_skills)}) "
            f"in the opening or highlight adjacent experience."
        )

    # ── 2. Requirement Coverage (40%) ─────────────────────────────────────────
    total_reqs = len(job_requirements) if job_requirements else 1
    covered_reqs: List[str] = []
    uncovered_reqs: List[str] = []

    if not job_requirements:
        req_ratio = 1.0
    else:
        proposal_words = set(re.findall(r"\b[a-z]{3,}\b", proposal_lower)) - STOPWORDS

        for req in job_requirements:
            req_words = [w for w in re.findall(r"\b[a-z]{3,}\b", req.lower()) if w not in STOPWORDS]

            # Check if requirement matches freelancer skills (e.g., "fastapi" in skills)
            skill_hit = any(
                any(w == sk or w in sk or sk in w for sk in fl_skills_normalized)
                for w in req_words
            )
            # Check if requirement keywords appear in proposal
            proposal_hit = any(w in proposal_words for w in req_words)

            if skill_hit or proposal_hit:
                covered_reqs.append(req)
            else:
                uncovered_reqs.append(req)

        req_ratio = len(covered_reqs) / total_reqs

    req_score = round(req_ratio * 100, 1)

    if req_ratio >= 0.75:
        reasons.append(f"{len(covered_reqs)}/{total_reqs} requirements fully backed by verified experience")
    elif req_ratio >= 0.40:
        reasons.append(f"{len(covered_reqs)}/{total_reqs} requirements covered (transferable experience)")

    if uncovered_reqs:
        uncovered_summary = "; ".join([r[:60] for r in uncovered_reqs[:3]])
        concerns.append(f"Uncovered requirements: {uncovered_summary}")
        modifications.append(
            f"Clarify execution plan for uncovered requirements: {uncovered_summary}."
        )

    # ── 3. Case-Study Metrics in Proposal (10%) ───────────────────────────────
    metrics_present = False
    if outcome_metrics:
        for m in outcome_metrics:
            tokens = _extract_metric_tokens(m)
            if any(t in proposal_lower for t in tokens if len(t) >= 2):
                metrics_present = True
                break
    else:
        # Fallback check if proposal mentions metrics/numbers
        if re.search(r"(\$[\d,\.]+[kmb]?|\d+x|\d+%\b|\d+[\+,]?\s*(hours|records|leads|clients|users|tickets))", proposal_lower):
            metrics_present = True

    metrics_score = 100.0 if metrics_present else 0.0

    if metrics_present:
        reasons.append("Proposal references concrete case-study outcome metrics")
    elif not outcome_metrics:
        concerns.append("Matched portfolio project has no quantified outcome metrics")
        modifications.append("Add an outcome metric to this portfolio project.")
    else:
        concerns.append("Proposal contains no quantified outcome metrics from the case study")
        modifications.append(
            "Add specific measurable metrics from your matched case study into the proposal."
        )

    # ── 4. Rate within Budget (10%) ───────────────────────────────────────────
    rate_score = 100.0
    if freelancer_rate is not None and client_budget is not None and client_budget > 0:
        if freelancer_rate <= client_budget:
            reasons.append(f"Hourly rate (${freelancer_rate}/hr) is within client budget (${client_budget}/hr)")
        else:
            over_ratio = (freelancer_rate - client_budget) / client_budget
            rate_score = max(0.0, round((1.0 - over_ratio) * 100, 1))
            concerns.append(
                f"Freelancer rate (${freelancer_rate}/hr) exceeds client budget (${client_budget}/hr)"
            )
            modifications.append(
                "Acknowledge the rate difference proactively or propose milestone-based pricing to align with client budget."
            )

    # ── Overall Fit Score (0-100) ──────────────────────────────────────────────
    fit_score = round(
        0.40 * skill_score +
        0.40 * req_score +
        0.10 * metrics_score +
        0.10 * rate_score,
        1
    )

    # ── Confidence Level ──────────────────────────────────────────────────────
    # High: at least 75% of requirements covered AND proof present in the proposal
    # Medium: at least 40% covered
    # Low: otherwise
    if req_ratio >= 0.75 and metrics_present:
        confidence_level = "High"
    elif req_ratio >= 0.40:
        confidence_level = "Medium"
    else:
        confidence_level = "Low"

    # ── Decision ──────────────────────────────────────────────────────────────
    # Send: score >= 80 and no concerns
    # Send with Modifications: score 50-79
    # Do Not Send: score < 50
    if fit_score >= 80.0 and len(concerns) == 0:
        decision = "Send"
    elif fit_score >= 50.0:
        decision = "Send with Modifications"
    else:
        decision = "Do Not Send"

    return {
        "confidence_level": confidence_level,
        "decision": decision,
        "fit_score": fit_score,
        "suitability_score": fit_score,  # Alias for backward compatibility with UI
        "reasons": reasons,
        "concerns": concerns,
        "modifications": modifications,
        "suggested_modifications": modifications,  # Alias for UI
    }
