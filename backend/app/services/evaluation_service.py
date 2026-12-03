"""
Job Suitability Evaluation Service.

Single unified scoring engine for Upwork jobs against freelancer profiles & portfolios.

Design Principles:
1. Unified Evaluation:
   - `evaluate_freelancer(job_title, job_description, freelancer, budget_or_rate, deadline, debug=False)`
     is the single source of truth used for:
     (a) Ranking candidate cards,
     (b) "Profile Match %" on the candidate card,
     (c) "Project Fit %" on the candidate card (= best project's score),
     (d) The Suitability Report modal.
2. Requirement Splitting:
   - Splits on punctuation (without breaking "Make.com", "n8n.io", "$15.0/hr") using regex:
     re.split(r'(?<=[.!?])\s+|\n|•|^- ', text)
   - Splits sentences on commas, semicolons, and " and " so each item is ONE specific need.
   - Cleans filler words while keeping >= 2 words (or known single technical tokens).
3. Portfolio Matching:
   - For each portfolio project, aggregates title, overview, problem, solution, outcome, tools, builds, skills.
   - Splits into sentences/phrases.
   - Evaluates each project against the requirement list using:
     mean(clip((best_sim - FLOOR) / SCALE, 0, 1)) * 100.
   - Portfolio Match = score of the best project. Also tracks the best project per requirement.
4. Thresholds Configuration:
   - STRENGTH >= 0.50
   - PARTIAL >= 0.40
   - GAP < 0.40
5. Dynamic Timeline Weight:
   - When no deadline is given, Timeline (10%) is omitted and redistributed across the other 4 criteria:
     Skills: 38.89%, Portfolio: 33.33%, Experience: 16.67%, Budget: 11.11%.
   - When a deadline is given, base weights apply: 35%, 30%, 15%, 10%, 10%.
"""

from __future__ import annotations

import logging
import re
from typing import Any, Dict, List, Optional, Tuple

import numpy as np

from app.services import embedding_service

logger = logging.getLogger(__name__)

# ── Configurable Thresholds & Parameters (Task 4) ────────────────────────────
SIM_THRESHOLD_STRENGTH = 0.50
SIM_THRESHOLD_PARTIAL = 0.40
# Below SIM_THRESHOLD_PARTIAL (< 0.40) is classified as GAP

SIM_FLOOR = 0.20
SIM_SCALE = 0.50

# ── Weights Config ────────────────────────────────────────────────────────────
BASE_WEIGHT_SKILLS = 0.35
BASE_WEIGHT_PORTFOLIO = 0.30
BASE_WEIGHT_EXPERIENCE = 0.15
BASE_WEIGHT_BUDGET = 0.10
BASE_WEIGHT_TIMELINE = 0.10

NO_TIMELINE_WEIGHTS = {
    "skills_match": round(0.35 / 0.90, 4),        # 0.3889 (38.89%)
    "portfolio_match": round(0.30 / 0.90, 4),     # 0.3333 (33.33%)
    "experience_match": round(0.15 / 0.90, 4),    # 0.1667 (16.67%)
    "budget_compatibility": round(0.10 / 0.90, 4), # 0.1111 (11.11%)
    "timeline_compatibility": 0.0,
}

BAND_APPLY = 80
BAND_REVIEW = 60

# Filler prefixes and phrases to strip from extracted job requirement clauses
FILLER_PATTERNS = [
    r'^(?:we\s+need|we\s+are\s+looking\s+for|looking\s+for|we\s+require|seeking|wanted)\s+(?:an?\s+)?(?:experienced\s+|senior\s+|skilled\s+)?(?:developer|engineer|specialist|freelancer|expert|consultant)?(?:\s+to)?\s*',
    r'^(?:you\s+will|you\s+must|must\s+have|responsible\s+for|role\s+includes)\s*',
    r'^(?:to\s+automate|automate)\s*',
    r'^(?:to\s+build|build\s+workflows\s+in|build)\s*',
    r'^(?:our|the)\s+',
]

# Recognizable technical tokens allowed even if single word
TECH_TOKENS = {
    "n8n", "make.com", "make", "zapier", "python", "fastapi", "supabase", "postgres",
    "postgresql", "openai", "gpt-4", "claude", "crm", "api", "apis", "docker", "react",
    "langchain", "crewai", "celery", "hubspot", "airtable", "stripe", "graphql"
}


# ---------------------------------------------------------------------------
# Requirement & Text Splitting Helpers (Task 2 & 3)
# ---------------------------------------------------------------------------

def _clean_project_title(title: str) -> str:
    """Strip UI artifacts like 'Copy title' from project titles."""
    return re.sub(r"\bcopy\s+title\b", "", (title or ""), flags=re.IGNORECASE).strip(" -|:\t\n")


SKILL_ALIASES: Dict[str, str] = {
    "react.js": "react",
    "reactjs": "react",
    "node.js": "node",
    "nodejs": "node",
    "postgres": "postgresql",
    "fast api": "fastapi",
    "open ai": "openai",
    "nextjs": "next.js",
}


def _normalize_skill(skill: str) -> str:
    s = (skill or "").strip().lower()
    return SKILL_ALIASES.get(s, s)


def extract_tech_skills(text: str) -> List[str]:
    """Extract normalized tech skills (languages, frameworks, platforms) from job text."""
    low = (text or "").lower()
    catalog = [
        ("python", "Python"), ("fastapi", "FastAPI"), ("django", "Django"), ("flask", "Flask"),
        ("react", "React"), ("react.js", "React"), ("next.js", "Next.js"), ("typescript", "TypeScript"),
        ("javascript", "JavaScript"), ("node.js", "Node.js"), ("postgresql", "PostgreSQL"), ("postgres", "PostgreSQL"),
        ("supabase", "Supabase"), ("pgvector", "pgvector"), ("openai", "OpenAI"), ("langchain", "LangChain"),
        ("rag", "RAG"), ("embeddings", "Embeddings"), ("llm", "LLMs"), ("llms", "LLMs"),
        ("n8n", "n8n"), ("make.com", "Make.com"), ("zapier", "Zapier"), ("docker", "Docker"),
        ("aws", "AWS"), ("gcp", "GCP"), ("azure", "Azure"), ("stripe", "Stripe"),
        ("tailwind", "Tailwind CSS"), ("graphql", "GraphQL"), ("redis", "Redis"),
    ]
    found: List[str] = []
    for needle, label in catalog:
        if re.search(rf"(?<![a-z0-9]){re.escape(needle)}(?![a-z0-9])", low) and label not in found:
            found.append(label)
    return found


def split_job_requirements(job_text: str) -> List[str]:
    """
    Build the requirement shopping list:
    - If bullet lines exist (e.g. under Responsibilities), extract ONE requirement per bullet
      without splitting bullets into fragments or including the job title / intro sentences.
    - Otherwise fall back to sentence splitting.
    """
    if not job_text:
        return []

    bullet_lines = [
        re.sub(r"^\s*(?:[-*•]|\d+[\.\)])\s+", "", line).strip().rstrip(".")
        for line in job_text.splitlines()
        if re.match(r"^\s*(?:[-*•]|\d+[\.\)])\s+\S+", line)
    ]
    if bullet_lines:
        seen = set()
        out = []
        for b in bullet_lines:
            if len(b.split()) >= 2 and b.lower() not in seen:
                seen.add(b.lower())
                out.append(b)
        if out:
            return out

    # Fallback for paragraph-only descriptions
    raw_sentences = re.split(r'(?<=[.!?])\s+|\n', job_text)
    raw_items = [s.strip().strip('.') for s in raw_sentences if s.strip()]
    final_requirements = []
    seen = set()
    for item in raw_items:
        c = item
        for pat in FILLER_PATTERNS:
            c = re.sub(pat, '', c, flags=re.IGNORECASE).strip()
        c = c.strip(" ,.-:;")
        if not c:
            continue
        c_lower = c.lower()
        if (len(c.split()) >= 2 or c_lower in TECH_TOKENS) and c_lower not in seen:
            seen.add(c_lower)
            final_requirements.append(c)
    return final_requirements


def extract_project_sentences(p: Dict[str, Any]) -> List[str]:
    """
    Extracts sentences and clauses from ALL project fields:
    title, overview, description, problem, solution, outcome, tools, related_builds, skills.
    Includes both full sentences and atomic sub-clauses/tools.
    """
    parts = []
    if p.get("title"):
        parts.append(p["title"].strip())
    if p.get("role"):
        parts.append(p["role"].strip())

    for k in ["project_overview", "project_description", "problem_solved", "solution", "outcome", "measurable_outcome"]:
        val = p.get(k)
        if isinstance(val, str) and val.strip():
            # Full sentences
            sents = re.split(r'(?<=[.!?])\s+|\n', val)
            for s in sents:
                clean_s = s.strip()
                if clean_s:
                    parts.append(clean_s)
                    # Sub-clauses
                    for sub in re.split(r'[,;]|\s+and\s+|[•·|]+', clean_s):
                        clean_sub = sub.strip(' .•·-')
                        if len(clean_sub.split()) >= 2:
                            parts.append(clean_sub)

    # Related builds & tools - middle-dot, bullet, comma splitting
    rb = p.get("related_builds")
    if isinstance(rb, str) and rb.strip():
        parts.append(rb.strip())
        for item in re.split(r'[•·|,\n]+', rb):
            clean_item = item.strip(' .•·-')
            if clean_item:
                parts.append(clean_item)
                # Expand standard abbreviations for semantic matching
                if "hubspot" in clean_item.lower():
                    parts.append(f"{clean_item} (CRM API Integration)")

    # Skills list
    skills_val = p.get("skills", [])
    if isinstance(skills_val, list):
        for sk in skills_val:
            if isinstance(sk, str) and sk.strip():
                parts.append(sk.strip())
    elif isinstance(skills_val, str) and skills_val.strip():
        for sk in re.split(r'[•·|,\n]+', skills_val):
            if sk.strip():
                parts.append(sk.strip())

    # Deduplicate while preserving order
    seen = set()
    deduped = []
    for prt in parts:
        prt_l = prt.lower()
        if prt_l not in seen:
            seen.add(prt_l)
            deduped.append(prt)
    return deduped


def extract_experience_sentences(freelancer: Dict[str, Any]) -> List[str]:
    """
    Extracts sentences and clauses from freelancer bio, experience summary, and work history.
    """
    parts = []
    bio = freelancer.get("bio") or ""
    exp_summary = freelancer.get("experience_summary") or ""
    skills = freelancer.get("skills") or []
    work_hist = freelancer.get("work_history") or []

    # Bio sentences & clauses
    for text_block in [bio, exp_summary]:
        if text_block:
            sents = re.split(r'(?<=[.!?])\s+|\n', text_block)
            for s in sents:
                clean_s = s.strip()
                if clean_s:
                    parts.append(clean_s)
                    for sub in re.split(r'[,;]|\s+and\s+|[•·|]+', clean_s):
                        clean_sub = sub.strip(' .•·-')
                        if len(clean_sub.split()) >= 2 or clean_sub.lower() in TECH_TOKENS:
                            parts.append(clean_sub)

    # Skills
    if skills:
        parts.append(", ".join(skills))
        for sk in skills:
            if isinstance(sk, str) and sk.strip():
                parts.append(sk.strip())

    # Work history items
    for h in work_hist:
        t = h.get("title", "")
        d = h.get("description", "")
        if t:
            parts.append(t)
        if d:
            parts.append(d)
            for sub in re.split(r'[,;]|\s+and\s+|[•·|]+', d):
                clean_sub = sub.strip(' .•·-')
                if len(clean_sub.split()) >= 2:
                    parts.append(clean_sub)
        if h.get("skills"):
            parts.append(", ".join(h.get("skills", [])))

    seen = set()
    deduped = []
    for prt in parts:
        prt_l = prt.lower()
        if prt_l not in seen:
            seen.add(prt_l)
            deduped.append(prt)
    return deduped


# ---------------------------------------------------------------------------
# Embeddings & Cosine Matrix Operations
# ---------------------------------------------------------------------------

def _embed_texts(texts: List[str]) -> np.ndarray:
    """Batch-encodes text strings into normalized 2D numpy array."""
    if not texts:
        return np.empty((0, embedding_service.EMBEDDING_DIM), dtype=np.float32)

    model = embedding_service.get_embedding_model()
    if model is not None:
        try:
            return model.encode(texts, normalize_embeddings=True)
        except Exception as e:
            logger.warning(f"Batch embedding encode failed: {e}. Falling back to single-item.")

    vectors = [embedding_service.generate_embedding(t) for t in texts]
    return np.array(vectors, dtype=np.float32)


def _cosine_similarity_matrix(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    """
    Computes cosine similarity between requirement embeddings a (N, d)
    and target sentences b (M, d). Output shape: (N, M).
    """
    if a.size == 0 or b.size == 0:
        return np.zeros((a.shape[0], b.shape[0]))
    norm_a = np.linalg.norm(a, axis=1, keepdims=True)
    norm_b = np.linalg.norm(b, axis=1, keepdims=True)
    norm_a[norm_a == 0] = 1e-10
    norm_b[norm_b == 0] = 1e-10
    return (a / norm_a) @ (b / norm_b).T


def score_requirements_against_text(
    requirements: List[str],
    target_clauses: List[str],
    emb_requirements: Optional[np.ndarray] = None,
) -> Tuple[float, np.ndarray, List[int], List[str], List[str], List[str], List[Dict[str, Any]]]:
    """
    Scores requirements against target clauses.
    Returns:
      (score_0_to_100, best_sims, best_indices, strengths, partials, gaps, matches_info)
    Formula:
      mean(clip((best_sim - SIM_FLOOR) / SIM_SCALE, 0, 1)) * 100
    """
    if not requirements or not target_clauses:
        return 0.0, np.zeros(len(requirements)), [0]*len(requirements), [], [], requirements.copy(), []

    if emb_requirements is None:
        emb_requirements = _embed_texts(requirements)
    emb_targets = _embed_texts(target_clauses)

    sim_matrix = _cosine_similarity_matrix(emb_requirements, emb_targets)
    best_sims = sim_matrix.max(axis=1)
    best_indices = sim_matrix.argmax(axis=1).tolist()

    strengths = []
    partials = []
    gaps = []
    matches_info = []

    for i, req in enumerate(requirements):
        s_val = float(best_sims[i])
        matched_clause = target_clauses[best_indices[i]] if len(target_clauses) > best_indices[i] else ""
        classification = "Strength" if s_val >= SIM_THRESHOLD_STRENGTH else ("Partial" if s_val >= SIM_THRESHOLD_PARTIAL else "Gap")

        matches_info.append({
            "requirement": req,
            "similarity": round(s_val, 3),
            "matched_sentence": matched_clause,
            "classification": classification,
        })

        if s_val >= SIM_THRESHOLD_STRENGTH:
            strengths.append(req)
        elif s_val >= SIM_THRESHOLD_PARTIAL:
            partials.append(req)
        else:
            gaps.append(req)

    normalized = np.clip((best_sims - SIM_FLOOR) / SIM_SCALE, 0.0, 1.0)
    score = round(float(normalized.mean()) * 100.0, 1)

    return score, best_sims, best_indices, strengths, partials, gaps, matches_info


# ---------------------------------------------------------------------------
# Skills, Budget, and Timeline Evaluators
# ---------------------------------------------------------------------------

def _normalize_skill(s: str) -> str:
    return s.strip().lower()


def evaluate_skills(
    profile_skills: List[str],
    required_skills: List[str],
    job_requirements: List[str],
) -> Dict[str, Any]:
    """
    Evaluates profile technical skills against required skills and job requirements.
    """
    p_norm = [_normalize_skill(s) for s in profile_skills]
    target_skills = required_skills if required_skills else []

    if not target_skills:
        for r in job_requirements:
            r_low = r.lower()
            for token in TECH_TOKENS:
                if token in r_low and token not in target_skills:
                    target_skills.append(token)

    if not target_skills:
        return {
            "score": 60.0,
            "matched_skills": profile_skills[:4],
            "missing_skills": [],
            "required_skills": [],
            "mandatory_match_pct": 100.0,
        }

    matched, missing = [], []
    for skill in target_skills:
        sk = _normalize_skill(skill)
        if any(sk == ps or sk in ps or ps in sk for ps in p_norm):
            matched.append(skill)
        else:
            missing.append(skill)

    match_pct = (len(matched) / len(target_skills)) * 100.0 if target_skills else 100.0
    score = round(min(100.0, max(0.0, match_pct)), 1)

    return {
        "score": score,
        "matched_skills": matched,
        "missing_skills": missing,
        "required_skills": target_skills,
        "mandatory_match_pct": match_pct,
    }


def evaluate_budget(
    hourly_rate: float,
    budget_str: Optional[str],
) -> Dict[str, Any]:
    if not budget_str or not budget_str.strip():
        return {
            "score": 50.0,
            "compatible": None,
            "note": "Budget not provided by client. Evaluated neutrally.",
            "unavailable": True,
        }

    b = budget_str.strip()
    is_hr = "hr" in b.lower() or "/h" in b.lower() or "hour" in b.lower()

    if is_hr:
        nums = re.findall(r"[\d]+(?:\.\d+)?", b.replace(",", ""))
        if not nums:
            return {"score": 50.0, "compatible": None, "note": "Could not parse hourly budget.", "unavailable": True}
        client_rate = float(nums[-1]) if len(nums) >= 2 else float(nums[0])

        if hourly_rate == 0:
            return {"score": 70.0, "compatible": None, "note": f"Freelancer rate unset. Budget: {b}."}

        if hourly_rate <= client_rate:
            diff_pct = ((client_rate - hourly_rate) / client_rate) * 100
            score = 100.0 if diff_pct >= 15 else (85.0 if diff_pct >= 0 else 75.0)
            return {
                "score": score,
                "compatible": True,
                "note": f"Freelancer rate ${hourly_rate}/hr is within client budget (${client_rate}/hr).",
                "freelancer_rate": hourly_rate,
                "client_rate_max": client_rate,
            }
        else:
            over_pct = ((hourly_rate - client_rate) / client_rate) * 100
            score = 10.0 if over_pct > 50 else (30.0 if over_pct > 25 else 50.0)
            return {
                "score": score,
                "compatible": False,
                "note": f"Freelancer rate ${hourly_rate}/hr exceeds client budget (${client_rate}/hr) by {over_pct:.0f}%.",
                "freelancer_rate": hourly_rate,
                "client_rate_max": client_rate,
                "over_budget_pct": round(over_pct, 1),
            }
    else:
        nums = re.findall(r"[\d,]+(?:\.\d+)?", b.replace(",", ""))
        if not nums:
            return {"score": 50.0, "compatible": None, "note": "Could not parse fixed budget.", "unavailable": True}
        fixed_amount = float(nums[0])
        if hourly_rate == 0:
            return {"score": 60.0, "compatible": None, "note": f"Freelancer rate unset. Fixed budget: ${fixed_amount}."}

        est_hours = max(10, min(40, fixed_amount / hourly_rate))
        estimated_cost = hourly_rate * est_hours
        if estimated_cost <= fixed_amount:
            return {
                "score": 85.0,
                "compatible": True,
                "note": f"Estimated project cost fits within fixed budget ${fixed_amount:.0f}.",
            }
        else:
            over_pct = ((estimated_cost - fixed_amount) / fixed_amount) * 100
            score = max(10.0, 60.0 - over_pct)
            return {
                "score": round(score, 1),
                "compatible": False,
                "note": f"Estimated cost may exceed fixed budget by {over_pct:.0f}%.",
                "over_budget_pct": round(over_pct, 1),
            }


def evaluate_timeline(
    deadline_str: Optional[str],
    job_description: str,
) -> Dict[str, Any]:
    if not deadline_str or not deadline_str.strip():
        desc_lower = job_description.lower()
        urgent_hints = ["urgent", "asap", "immediately", "this week", "24 hours", "48 hours", "rush"]
        is_urgent = any(h in desc_lower for h in urgent_hints)
        if is_urgent:
            return {
                "score": 50.0,
                "compatible": True,
                "note": "Job post implies urgency ('ASAP/urgent'). Review delivery timeline carefully.",
                "has_deadline": True,
                "unavailable": False,
            }
        return {
            "score": None,
            "compatible": None,
            "note": "No deadline specified. Timeline criterion omitted and its 10% weight redistributed.",
            "has_deadline": False,
            "unavailable": True,
        }

    deadline_lower = deadline_str.strip().lower()
    very_short = ["today", "tomorrow", "24 hours", "48 hours", "2 days"]
    unrealistic = any(v in deadline_lower for v in very_short)

    if unrealistic:
        return {
            "score": 35.0,
            "compatible": False,
            "note": f"Deadline '{deadline_str}' appears unrealistically short.",
            "has_deadline": True,
        }

    return {
        "score": 85.0,
        "compatible": True,
        "note": f"Timeline ({deadline_str}) appears manageable.",
        "has_deadline": True,
    }


# ---------------------------------------------------------------------------
# UNIFIED EVALUATION FUNCTION (Task 1, 2, 3, 4, 5, 6)
# ---------------------------------------------------------------------------

def evaluate_freelancer(
    job_title: str,
    job_description: str,
    freelancer: Dict[str, Any],
    portfolio_projects: Optional[List[Dict[str, Any]]] = None,
    required_skills: Optional[List[str]] = None,
    budget_or_rate: Optional[str] = None,
    deadline: Optional[str] = None,
    debug: bool = False,
) -> Dict[str, Any]:
    """
    THE SINGLE UNIFIED EVALUATION FUNCTION.
    Returns:
      - total_score (0-100)
      - recommendation ('Apply' | 'Review' | 'Skip')
      - scores for skills, portfolio, experience, budget, timeline
      - requirement breakdown (strengths, partial, gaps + matched sentence)
      - best_project & per-requirement best project
      - debug output
    """
    # ── 1. Extract Requirements & Auto-Extract Tech Skills if empty ───────────
    job_full = f"{job_title}. {job_description}"
    requirements = split_job_requirements(job_description) or split_job_requirements(job_full)
    if not requirements:
        requirements = [job_title] if job_title else ["Automation development"]

    if not required_skills:
        required_skills = extract_tech_skills(job_full)

    emb_requirements = _embed_texts(requirements)

    # ── 2. Experience Match (Bio, Summary, Work History, Skills) ──────────────
    exp_clauses = extract_experience_sentences(freelancer)
    (
        exp_score,
        exp_best_sims,
        exp_best_idx,
        exp_strengths,
        exp_partials,
        exp_gaps,
        exp_matches_info,
    ) = score_requirements_against_text(requirements, exp_clauses, emb_requirements)

    # ── 3. Portfolio Match (Evaluated Per Project on ALL Fields) ───────────────
    projs = portfolio_projects or []
    project_results = []

    for p in projs:
        p_clauses = extract_project_sentences(p)
        p_score, p_sims, p_idx, p_str, p_part, p_gap, p_matches = score_requirements_against_text(
            requirements, p_clauses, emb_requirements
        )

        project_results.append({
            "id": str(p.get("id", "")),
            "title": _clean_project_title(p.get("title", "Portfolio Project")),
            "role": p.get("role", ""),
            "score": float(p_score),
            "strengths": p_str,
            "partial": p_part,
            "gaps": p_gap,
            "project_description": p.get("project_description", "") or p.get("project_overview", ""),
            "project_overview": p.get("project_overview", ""),
            "skills": p.get("skills", []),
            "live_url": p.get("live_url", ""),
            "matches": p_matches,
            "_sims": p_sims,
            "_clauses": p_clauses,
            "_indices": p_idx,
        })

    # Deterministic case study ranking: 70% skill overlap + 30% semantic similarity
    job_lower = job_full.lower()
    req_skill_set = {_normalize_skill(s) for s in (required_skills or []) if str(s).strip()}
    for pr in project_results:
        p_skills = {_normalize_skill(s) for s in (pr.get("skills") or []) if str(s).strip()}
        p_text = f"{pr.get('title', '')} {pr.get('project_description', '')} {pr.get('project_overview', '')}".lower()
        if req_skill_set:
            hits = sum(1 for s in req_skill_set if s in p_skills or s in p_text)
            denom = max(1, min(len(req_skill_set), max(len(p_skills), 3)))
            skill_overlap_pct = min(100.0, (hits / denom) * 100.0)
        elif p_skills:
            hits = sum(1 for s in p_skills if s in job_lower)
            skill_overlap_pct = (hits / len(p_skills)) * 100.0
        else:
            skill_overlap_pct = 0.0
        semantic_pct = float(pr.get("score", 0.0))
        pr["score"] = round(0.70 * skill_overlap_pct + 0.30 * semantic_pct, 1)

    # Sort projects by score descending (tie-break deterministically by title)
    project_results.sort(key=lambda x: (x["score"], x.get("title", "")), reverse=True)
    best_project = project_results[0] if project_results else None
    portfolio_score = best_project["score"] if best_project else 0.0

    # Determine best project per requirement
    per_requirement_best_project = []
    for r_i, req in enumerate(requirements):
        best_p_for_req = None
        max_p_sim = -1.0
        best_p_clause = ""
        for pr in project_results:
            p_sim_val = float(pr["_sims"][r_i])
            if p_sim_val > max_p_sim:
                max_p_sim = p_sim_val
                best_p_for_req = pr
                best_p_clause = pr["_clauses"][pr["_indices"][r_i]] if pr["_indices"][r_i] < len(pr["_clauses"]) else ""

        per_requirement_best_project.append({
            "requirement": req,
            "best_project_title": best_p_for_req["title"] if best_p_for_req else "None",
            "similarity": round(max_p_sim, 3) if max_p_sim >= 0 else 0.0,
            "matched_clause": best_p_clause,
        })

    # ── 4. Skills, Budget & Timeline ──────────────────────────────────────────
    skills = freelancer.get("skills") or []
    skills_result = evaluate_skills(skills, required_skills or [], requirements)
    budget_result = evaluate_budget(float(freelancer.get("hourly_rate") or 0.0), budget_or_rate)
    timeline_result = evaluate_timeline(
        deadline,
        job_description,
    )

    # ── 5. Dynamic Weight Distribution (Task 6) ───────────────────────────────
    has_deadline = timeline_result.get("has_deadline", False) and timeline_result.get("score") is not None
    if has_deadline:
        weights = {
            "skills_match": BASE_WEIGHT_SKILLS,
            "portfolio_match": BASE_WEIGHT_PORTFOLIO,
            "experience_match": BASE_WEIGHT_EXPERIENCE,
            "budget_compatibility": BASE_WEIGHT_BUDGET,
            "timeline_compatibility": BASE_WEIGHT_TIMELINE,
        }
        timeline_score = timeline_result["score"]
    else:
        # Split Timeline's 10% across the other four criteria
        weights = NO_TIMELINE_WEIGHTS.copy()
        timeline_score = 0.0

    final_score = (
        skills_result["score"] * weights["skills_match"]
        + portfolio_score * weights["portfolio_match"]
        + exp_score * weights["experience_match"]
        + budget_result["score"] * weights["budget_compatibility"]
        + (timeline_score * weights["timeline_compatibility"] if has_deadline else 0.0)
    )
    final_score = round(min(100.0, max(0.0, final_score)), 1)

    # ── 6. Recommendation & Overrides ─────────────────────────────────────────
    if final_score >= BAND_APPLY:
        recommendation = "Apply"
    elif final_score >= BAND_REVIEW:
        recommendation = "Review"
    else:
        recommendation = "Skip"

    override_reasons = []
    if skills_result.get("mandatory_match_pct", 100) < 40 and recommendation != "Skip":
        recommendation = "Skip"
        override_reasons.append("Critical mandatory technical skills missing.")
    elif budget_result.get("compatible") is False and budget_result.get("over_budget_pct", 0) > 30 and recommendation == "Apply":
        recommendation = "Review"
        override_reasons.append("Rate exceeds client budget by over 30%. Negotiation needed.")
    elif has_deadline and timeline_result.get("compatible") is False and timeline_score <= 25 and recommendation != "Skip":
        recommendation = "Skip"
        override_reasons.append("Unrealistic project deadline.")

    # ── 7. Unified Requirement Classification ─────────────────────────────────
    unified_strengths = []
    unified_partials = []
    unified_gaps = []
    unified_matches_info = []

    for i, req in enumerate(requirements):
        exp_sim = float(exp_best_sims[i])
        best_p_sim = float(best_project["_sims"][i]) if best_project else 0.0
        combined_max_sim = max(exp_sim, best_p_sim)

        best_source = "Portfolio" if best_p_sim >= exp_sim else "Experience"
        best_text = (
            best_project["_clauses"][best_project["_indices"][i]]
            if best_source == "Portfolio" and best_project and best_project["_indices"][i] < len(best_project["_clauses"])
            else (exp_clauses[exp_best_idx[i]] if exp_best_idx[i] < len(exp_clauses) else "")
        )

        classification = "Strength" if combined_max_sim >= SIM_THRESHOLD_STRENGTH else (
            "Partial" if combined_max_sim >= SIM_THRESHOLD_PARTIAL else "Gap"
        )

        match_entry = {
            "requirement": req,
            "similarity": round(combined_max_sim, 3),
            "matched_sentence": best_text,
            "classification": classification,
            "source": best_source,
        }
        unified_matches_info.append(match_entry)

        if classification == "Strength":
            unified_strengths.append(req)
        elif classification == "Partial":
            unified_partials.append(req)
        else:
            unified_gaps.append(req)

    # ── 8. Explanation ────────────────────────────────────────────────────────
    score_parts = []
    if final_score >= BAND_APPLY:
        score_parts.append(f"Strong overall fit ({final_score:.0f}/100).")
    elif final_score >= BAND_REVIEW:
        score_parts.append(f"Moderate fit ({final_score:.0f}/100). Review gaps before applying.")
    else:
        score_parts.append(f"Low match score ({final_score:.0f}/100). Several critical gaps detected.")

    if not has_deadline:
        score_parts.append("Timeline weight was redistributed across skills, portfolio, experience, and budget.")

    score_parts.append(
        f"Shopping list analysis: {len(unified_strengths)} Strength(s), "
        f"{len(unified_partials)} Partial, and {len(unified_gaps)} Gap(s)."
    )
    if override_reasons:
        score_parts.extend(override_reasons)

    explanation = " ".join(score_parts)

    # ── 9. Debug Output (Task 5) ──────────────────────────────────────────────
    debug_lines = []
    debug_lines.append(f"=== EVALUATION DEBUG FOR: {freelancer.get('name')} ===")
    debug_lines.append(f"Total Score: {final_score} | Rec: {recommendation}")
    debug_lines.append(f"Scores: Skills={skills_result['score']}% | Portfolio={portfolio_score}% | Exp={exp_score}% | Budget={budget_result['score']}% | Timeline={timeline_score}%")
    debug_lines.append(f"Weights: {weights}")
    debug_lines.append("--- Requirement Matches (Best Project & Experience) ---")
    for m in unified_matches_info:
        line = f"[{m['classification']:<8}] {m['similarity']:.2f} | {m['requirement']} -> ({m['source']}) {m['matched_sentence']}"
        debug_lines.append(line)

    debug_output = "\n".join(debug_lines)
    if debug:
        print(debug_output)

    # Clean internal array keys from project dicts before returning
    clean_projects = []
    for pr in project_results:
        clean_projects.append({k: v for k, v in pr.items() if not k.startswith("_")})

    clean_best_project = {k: v for k, v in best_project.items() if not k.startswith("_")} if best_project else None

    return {
        "final_score": float(final_score),
        "total_score": float(final_score),
        "recommendation": str(recommendation),
        "explanation": str(explanation),
        "override_reasons": override_reasons,
        "criterion_scores": {
            "skills_match": float(skills_result["score"]),
            "portfolio_match": float(portfolio_score),
            "experience_match": float(exp_score),
            "budget_compatibility": float(budget_result["score"]),
            "timeline_compatibility": float(timeline_score),
        },
        "weights": {k: float(v) for k, v in weights.items()},
        "has_deadline": bool(has_deadline),
        "matched_skills": skills_result.get("matched_skills", []),
        "missing_skills": skills_result.get("missing_skills", []),
        "required_skills": skills_result.get("required_skills", []),
        "top_portfolio_projects": clean_projects[:3],
        "best_project": clean_best_project,
        "per_requirement_best_project": per_requirement_best_project,
        "experience_strengths": unified_strengths,
        "experience_partial": unified_partials,
        "experience_gaps": unified_gaps,
        "requirement_matches": unified_matches_info,
        "budget": budget_result,
        "timeline": timeline_result,
        "profile_skills": skills,
        "debug_output": debug_output,
    }


# Backward compatibility alias
def evaluate_job_suitability(
    profile: Dict[str, Any],
    portfolio_matches: List[Dict[str, Any]],
    job_title: str,
    job_description: str,
    required_skills: List[str],
    optional_skills: Optional[List[str]] = None,
    budget_str: Optional[str] = None,
    deadline_str: Optional[str] = None,
) -> Dict[str, Any]:
    return evaluate_freelancer(
        job_title=job_title,
        job_description=job_description,
        freelancer=profile,
        portfolio_projects=portfolio_matches,
        required_skills=required_skills,
        budget_or_rate=budget_str,
        deadline=deadline_str,
    )


# ── Confidence Assessment & Decision Logic ────────────────────────────────────

def assess_proposal_confidence(
    evaluation: Optional[Dict[str, Any]] = None,
    proposal_text: str = "",
    profile: Optional[Dict[str, Any]] = None,
    job_input: Optional[Dict[str, Any]] = None,
    portfolio_projects: Optional[List[Dict[str, Any]]] = None,
) -> Dict[str, Any]:
    """
    Deterministic helper combining candidate suitability signals with proposal quality checks.

    Confidence Level (High / Medium / Low):
      - High: final_score >= 75, best_project.score >= 50, no critical mandatory skill gaps,
              and budget/timeline compatible (>= 70).
      - Medium: final_score between 50-74, OR best_project.score < 50 (transferable experience only),
                OR minor budget/skill gaps.
      - Low: final_score < 50, OR multiple critical requirement gaps, OR severe budget/timeline
             incompatibility (< 40).

    Decision (Send / Send with Modifications / Do Not Send):
      - Send: Confidence is High and no critical concerns or proposal quality flags exist.
      - Send with Modifications: Confidence is Medium (or High with minor flags such as missing
        screening answers, budget slightly above max, or project fit < 50% needing honest framing).
      - Do Not Send: Confidence is Low, recommendation == 'Skip', or major disqualifiers exist
        (e.g., > 50% requirement gaps, rate far over budget, or no relevant experience).

    Returns:
      Dict with keys:
        - confidence_level: 'High' | 'Medium' | 'Low'
        - decision: 'Send' | 'Send with Modifications' | 'Do Not Send'
        - suitability_score: float
        - reasons: List[str]
        - concerns: List[str]
        - suggested_modifications: List[str]
    """
    job_input = job_input or {}
    profile_dict = profile or {}

    # If evaluation was not provided, compute it via evaluate_freelancer
    if not evaluation:
        evaluation = evaluate_freelancer(
            job_title=job_input.get("job_title", ""),
            job_description=job_input.get("job_description", ""),
            freelancer=profile_dict,
            portfolio_projects=portfolio_projects or profile_dict.get("portfolio_items", []),
            required_skills=job_input.get("required_skills", []),
            budget_or_rate=job_input.get("budget_or_rate"),
            deadline=job_input.get("deadline"),
        )

    final_score = float(evaluation.get("final_score", 0.0))
    rec = str(evaluation.get("recommendation", "Review"))
    criterion_scores = evaluation.get("criterion_scores", {})
    budget_score = float(criterion_scores.get("budget_compatibility", 100.0))
    timeline_score = float(criterion_scores.get("timeline_compatibility", 100.0))

    best_proj = evaluation.get("best_project") or {}
    best_proj_score = float(best_proj.get("score", 0.0))

    missing_skills = evaluation.get("missing_skills", [])
    matched_skills = evaluation.get("matched_skills", [])
    exp_gaps = evaluation.get("experience_gaps", [])
    override_reasons = evaluation.get("override_reasons", [])
    strengths = evaluation.get("experience_strengths", [])

    reasons: List[str] = []
    concerns: List[str] = []
    modifications: List[str] = []

    # ── 1. Gather Positive Signals (Reasons) ──────────────────────────────────
    if matched_skills:
        reasons.append(f"Strong skill alignment on: {', '.join(matched_skills[:4])}")

    if strengths:
        reasons.append(f"{len(strengths)} requirement{'s' if len(strengths) > 1 else ''} fully backed by verified evidence")

    if best_proj and best_proj_score >= 50.0:
        reasons.append(f"Highly relevant case study: '{best_proj.get('title')}' ({round(best_proj_score)}% fit)")
    elif best_proj and best_proj_score > 0:
        reasons.append(f"Closest case study: '{best_proj.get('title')}' with transferable workflow components")

    if budget_score >= 80.0:
        reasons.append("Hourly rate / pricing is fully compatible with client budget")
    elif budget_score >= 70.0:
        reasons.append("Pricing is reasonably aligned with client target range")

    if timeline_score >= 70.0 and evaluation.get("has_deadline"):
        reasons.append("Delivery timeline matches project expectations")

    if final_score >= 75.0 and not reasons:
        reasons.append(f"Overall candidate suitability score is strong ({round(final_score)}/100)")

    # ── 2. Gather Potential Risks & Gaps (Concerns) ───────────────────────────
    for or_reason in override_reasons:
        concerns.append(f"Recommendation risk: {or_reason}")

    for gap in exp_gaps:
        concerns.append(f"Requirement gap: {gap}")

    if missing_skills:
        concerns.append(f"Missing stated technical skills: {', '.join(missing_skills)}")

    if best_proj and best_proj_score < 50.0:
        concerns.append(f"Best verified project '{best_proj.get('title')}' has only {round(best_proj_score)}% direct fit (< 50%)")
    elif not best_proj:
        concerns.append("No verified portfolio projects linked to this candidate")

    if budget_score < 70.0:
        b_info = evaluation.get("budget", {})
        note = b_info.get("note") or "Rate exceeds client target budget"
        concerns.append(f"Budget concern: {note} (score: {round(budget_score)})")

    if timeline_score < 70.0 and evaluation.get("has_deadline"):
        t_info = evaluation.get("timeline", {})
        note = t_info.get("note") or "Timeline risk detected"
        concerns.append(f"Timeline concern: {note} (score: {round(timeline_score)})")

    # Proposal-level quality checks
    screening_qs = job_input.get("screening_questions") or []
    if screening_qs:
        # Check if proposal or request provided screening answers
        p_text_lower = proposal_text.lower()
        if "answer" not in p_text_lower and "q1" not in p_text_lower and "yes" not in p_text_lower and len(p_text_lower) < 200:
            concerns.append("Client posted screening questions that require clear, direct answers")

    if ".." in proposal_text:
        concerns.append("Proposal draft contains trailing double periods ('..')")

    if "  " in proposal_text:
        concerns.append("Proposal text contains accidental double spaces")

    # ── 3. Determine Confidence Level ─────────────────────────────────────────
    # Criteria:
    # High: final_score >= 75, best_project.score >= 50, no critical mandatory skill gaps,
    #       and budget/timeline compatible (>= 70).
    # Medium: final_score between 50-74, OR best_project.score < 50 (transferable experience only),
    #         OR minor budget/skill gaps.
    # Low: final_score < 50, OR multiple critical requirement gaps, OR severe budget/timeline
    #      incompatibility (< 40).
    total_reqs = len(evaluation.get("requirement_matches", []))
    gap_count = len(exp_gaps)
    critical_gap_ratio = (gap_count / total_reqs) if total_reqs > 0 else 0.0

    if (
        final_score < 50.0
        or rec == "Skip"
        or critical_gap_ratio > 0.50
        or budget_score < 40.0
        or (timeline_score < 40.0 and evaluation.get("has_deadline"))
    ):
        confidence_level = "Low"
    elif (
        final_score >= 75.0
        and best_proj_score >= 50.0
        and len(missing_skills) == 0
        and budget_score >= 70.0
        and (timeline_score >= 70.0 or not evaluation.get("has_deadline"))
    ):
        confidence_level = "High"
    else:
        confidence_level = "Medium"

    # ── 4. Determine Actionable Decision ──────────────────────────────────────
    # Send: Confidence is High and no critical concerns or proposal quality flags exist.
    # Send with Modifications: Confidence is Medium (or High with minor flags).
    # Do Not Send: Confidence is Low, recommendation == 'Skip', or major disqualifiers exist.
    if confidence_level == "Low" or rec == "Skip" or critical_gap_ratio > 0.50 or budget_score < 40.0:
        decision = "Do Not Send"
        if critical_gap_ratio > 0.50:
            modifications.append("Candidate lacks direct proof for over 50% of stated requirements. Consider matching another team member.")
        if budget_score < 40.0:
            modifications.append("Freelancer rate significantly exceeds client budget ceiling.")
    elif confidence_level == "High" and len(concerns) == 0:
        decision = "Send"
    else:
        decision = "Send with Modifications"

        # Formulate actionable modifications
        if best_proj and best_proj_score < 50.0:
            modifications.append(
                f"Reframe '{best_proj.get('title')}' honestly: cite transferable workflow components (e.g. data flow, API integrations) rather than claiming a direct 1:1 match."
            )
        if missing_skills:
            modifications.append(
                f"Address missing skill{'s' if len(missing_skills) > 1 else ''} ({', '.join(missing_skills)}) in the opening or note adjacent tools used."
            )
        if exp_gaps:
            modifications.append(
                f"Clarify execution plan for unverified requirement{'s' if len(exp_gaps) > 1 else ''}: {exp_gaps[0]}"
            )
        if budget_score < 80.0:
            modifications.append(
                "Acknowledge budget or propose a phased milestone structure to bridge rate expectations."
            )
        if screening_qs:
            modifications.append(
                "Verify that answers to all client screening questions are included with concrete numbers."
            )
        if ".." in proposal_text or "  " in proposal_text:
            modifications.append(
                "Clean up formatting artifacts (remove trailing double periods and extra spaces)."
            )

    return {
        "confidence_level": confidence_level,
        "decision": decision,
        "suitability_score": round(final_score, 1),
        "reasons": reasons,
        "concerns": concerns,
        "suggested_modifications": modifications,
    }
