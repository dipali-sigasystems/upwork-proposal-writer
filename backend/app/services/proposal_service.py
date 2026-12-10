"""
Upwork Multi-Format Proposal Copywriting & Generation Service.

Synthesizes matched freelancer credentials, granular portfolio case studies, and measurable metrics
with target Upwork job requirements into 6 distinct winning proposal formats:
1. Concise & Punchy (under 100 words)
2. Problem-Solution (bottleneck diagnosis & 3-step execution)
3. Proof-First (metrics & numerical case-study lead)
4. Question-Led (diagnostic questions about client setup)
5. Formal / Enterprise (corporate, security, and milestone governance)
6. Agency Pitch (SiGa Systems team depth, continuity guarantee, and senior oversight)
"""

import logging
import json
import re
from typing import Dict, Any, List, Optional, Tuple
from app.core.config import settings
from app.schemas.proposal import ProposalGenerateRequest, ProposalGenerateResponse, ScreeningAnswer
from app.schemas.profile import ProfileBase
from app.schemas.evaluation import ConfidenceAssessment
from app.services.evaluation_service import assess_proposal_confidence, evaluate_freelancer
from app.services.decision import assess as rule_based_assess

logger = logging.getLogger(__name__)


def _parse_budget_number(val: Optional[str]) -> Optional[float]:
    """Parse numeric dollar value from strings like '$45/hr' or '$1,500'."""
    if not val:
        return None
    m = re.search(r"[\$]?(\d[\d,]*(?:\.\d+)?)", str(val))
    if m:
        try:
            return float(m.group(1).replace(",", ""))
        except Exception:
            return None
    return None


def _extract_requirements_from_desc(desc: str) -> List[str]:
    """Extract requirement sentences from job description."""
    lines = [l.strip("-*• \t\r") for l in re.split(r"[\n\r]+|[.!?]\s+", desc or "") if l.strip("-*• \t\r")]
    return [l for l in lines if len(l.split()) >= 3][:8]


def _build_rule_based_assessment(
    request: ProposalGenerateRequest,
    profile: ProfileBase,
    proposal_text: str,
    matched_projects: Optional[List[Dict[str, Any]]] = None,
    portfolio_projects: Optional[List[Dict[str, Any]]] = None,
) -> Dict[str, Any]:
    """Single source of truth: run evaluate_freelancer() + assess_proposal_confidence()."""
    freelancer_dict = profile.model_dump() if hasattr(profile, "model_dump") else profile.dict()
    eval_res = evaluate_freelancer(
        job_title=request.job_title,
        job_description=request.job_description,
        freelancer=freelancer_dict,
        portfolio_projects=portfolio_projects or matched_projects or [],
        required_skills=request.required_skills,
        budget_or_rate=request.budget_or_rate,
        deadline=request.deadline,
        debug=False,
    )
    conf = assess_proposal_confidence(eval_res, proposal_text)
    score = round(float(eval_res.get("final_score", 0.0)), 1)
    gaps = eval_res.get("experience_gaps") or []

    # Derive decision & confidence consistently from the unified score and gap count
    if score >= 80.0 and len(gaps) == 0 and len(conf.get("concerns", [])) == 0:
        conf["decision"] = "Send"
        conf["confidence_level"] = "High"
    elif score >= 50.0:
        conf["decision"] = "Send with Modifications"
        if score >= 80.0 and len(gaps) == 0:
            conf["confidence_level"] = "High"
    else:
        conf["decision"] = "Do Not Send"
        conf["confidence_level"] = "Low"

    conf["suitability_score"] = score
    conf["fit_score"] = score
    conf["modifications"] = conf.get("suggested_modifications", [])
    return conf

SYSTEM_PROMPT = """You are an expert Upwork proposal writer. Write as the freelancer, first person, to win a reply.
HARD RULES:
1. Obey the FORMAT SPEC and WORD LIMIT exactly.
2. Use the PRIMARY CASE STUDY as proof. Copy at least 2 of its real metrics exactly. Never invent numbers, clients or tools.
3. Use the job's own nouns (tools, data, features) in every section. If a sentence could fit a different job post, rewrite it.
4. If the job asks for something the freelancer has proof of, state it with proof. Only address a gap if one really exists.
5. If the freelancer's rate is above the client budget, acknowledge it in one sentence and offer milestone-based pricing. Never apologize or discount. If within budget, do not mention price.
6. End with ONE specific technical question about the client's setup. Never end with "let me know if you're open to a chat".
7. The first 2 lines are the inbox preview: open with the result or the client's problem. Never open by repeating the job title.
8. Banned phrases: caught my attention, this exact bottleneck, reliable scalable, fragile patch, I specialize in, I'm excited, perfect fit, rest assured, I solve regularly, third-party integrations, zero ramp-up.
9. Plain text only. No emojis, markdown or bold.
10. Return only the proposal text. If screening questions exist, add an "Answers" section: one answer per question, max 40 words, one metric each."""

FORMAT_SPECS: Dict[str, Dict[str, Any]] = {
    "concise": {
        "max_words": 100,
        "spec": "No greeting. Line 1: result + metric. Line 2: what you build first. One-line budget note. End with a question.",
    },
    "problem_solution": {
        "max_words": 150,
        "spec": "Line 1: the client's core problem. Then the solution using the case study with metrics. Then 3 numbered steps using the job's own nouns. Budget note. End with a question.",
    },
    "proof_first": {
        "max_words": 120,
        "spec": "Open with the 2 strongest metrics. Connect to the job. One plan line. Budget note. End with a question.",
    },
    "question_led": {
        "max_words": 120,
        "spec": "Open with 2 sharp technical questions about their setup. Then 2 lines of proof with metrics. Budget note.",
    },
    "formal": {
        "max_words": 220,
        "spec": "Sections: Understanding, Approach, Security & Testing, Milestones. Professional tone. Include metrics and budget note.",
    },
    "enterprise": {
        "max_words": 220,
        "spec": "Sections: Understanding, Approach, Security & Testing, Milestones. Professional tone. Include metrics and budget note.",
    },
    "agency": {
        "max_words": 150,
        "spec": "Lead-engineer tone backed by the SiGa engineering team. Mention the zero-downtime guarantee once. Include metrics and budget note.",
    },
}

BANNED_PHRASES = [
    "caught my attention",
    "this exact bottleneck",
    "reliable, scalable",
    "reliable scalable",
    "fragile patch",
    "i specialize in",
    "i'm excited",
    "perfect fit",
    "rest assured",
    "i solve regularly",
    "third-party integrations",
    "zero ramp-up",
]


def _rank_projects_by_skill_overlap(
    projects: Optional[List[Dict[str, Any]]],
    job_title: str,
    job_description: str,
    required_skills: Optional[List[str]] = None,
) -> List[Dict[str, Any]]:
    """Rank portfolio projects by direct skill/keyword overlap with the job."""
    if not projects:
        return []
    job_text = f"{job_title} {job_description} {' '.join(required_skills or [])}".lower()
    job_tokens = set(re.findall(r"[a-z0-9\.\+#]{2,}", job_text))

    def _score(proj: Dict[str, Any]) -> Tuple[int, int]:
        proj_skills = {str(s).strip().lower() for s in (proj.get("skills") or []) if str(s).strip()}
        skill_hits = sum(1 for s in proj_skills if s in job_text)
        proj_text = f"{proj.get('title', '')} {proj.get('project_description', '')} {proj.get('project_overview', '')}".lower()
        proj_tokens = set(re.findall(r"[a-z0-9\.\+#]{3,}", proj_text))
        token_hits = len(job_tokens & proj_tokens)
        return (skill_hits, token_hits)

    return sorted(projects, key=_score, reverse=True)


def _extract_short_metrics(projects: Optional[List[Dict[str, Any]]]) -> List[str]:
    """Extract short metric tokens (e.g. '2M+', '320ms', '96%', '4x') from case studies."""
    if not projects:
        return []
    text = " ".join(
        f"{p.get('project_description', '')} {p.get('project_overview', '')} {p.get('measurable_outcome', '')}"
        for p in projects
    )
    matches = re.findall(r"\$?\d+(?:[.,]\d+)?[kKmMbB]?\+?%?(?:ms|s|x)?", text)
    seen: List[str] = []
    for m in matches:
        # Keep meaningful metrics (numbers with units/symbols or >= 2 chars)
        if any(c in m for c in ("%", "$", "+", "x", "m", "M", "k", "K", "s")) and m not in seen:
            seen.append(m)
    return seen[:6]


def validate_proposal(text: str, max_words: int, metrics: List[str]) -> List[str]:
    """Validate generated proposal against word limit, case-study metrics, banned phrases, and closing question."""
    low = (text or "").lower()
    body = (text or "").split("Answers")[0]
    words = len(body.split())
    errors: List[str] = []
    if words > max_words:
        errors.append(f"Over {max_words} words ({words}). Cut it.")
    if len(metrics) >= 2 and sum(m.lower() in low for m in metrics) < 2:
        errors.append(f"Include at least 2 exact metrics ({', '.join(metrics[:4])}).")
    if any(b in low for b in BANNED_PHRASES):
        errors.append("Remove banned phrases.")
    if "example.com" in low or "[" in (text or ""):
        errors.append("Remove placeholder links or brackets ('example.com', '[').")
    if "?" not in body[-250:]:
        errors.append("End with one technical question.")
    return errors


def _clean_job_title(title: str) -> str:
    """
    Strip common job-post filler prefixes so they don't appear awkwardly in hook sentences.
    e.g. "Looking for n8n specialist" → "n8n specialist"
    """
    import re as _re
    return _re.sub(
        r"^(looking\s+for|need\s+(a\s+|an\s+)?|seeking\s+(a\s+|an\s+)?|wanted:\s*|hiring\s+(a\s+|an\s+)?|we\s+need\s+(a\s+|an\s+)?)",
        "",
        title.strip(),
        flags=_re.IGNORECASE,
    ).strip().rstrip(",;:")


def _generate_format_hook(
    format_type: str,
    job_title: str,
    skills_str: str,
    top_project_title: str,
    top_project_metric: str,
    agency_name: str
) -> str:
    """Generates an inbox-preview opening hook (first 2 lines) tailored to the proposal format."""
    f = (format_type or "problem_solution").lower()
    # Clean filler prefixes so hooks don't read "I can build your Looking for ..."
    job_title = _clean_job_title(job_title)

    if f == "proof_first" and top_project_metric:
        return f"On a project very similar to your {job_title}, I delivered: {top_project_metric}. I can apply the exact same architecture to get this built for you."

    if f == "concise":
        if top_project_metric:
            return f"On {top_project_title}, I delivered {top_project_metric} using {skills_str}."
        return f"I can ship the {skills_str} workflow for your scope cleanly."

    if f == "question_led":
        return f"For your {job_title}, are you currently using existing webhooks or starting from scratch? Getting that piece right from day one will save weeks of refactoring."

    if f == "formal":
        return f"Your requirements for {job_title} align directly with our enterprise delivery standards across {skills_str}, with full test coverage and documentation."

    if f == "agency":
        ag = agency_name or "SiGa Systems"
        return f"As lead engineer with {ag}, I can take complete ownership of your {job_title} backed by our dedicated QA and engineering team."

    # Default: problem_solution
    return f"For your {job_title} scope, the core challenge is keeping {skills_str} reliable in production."


def generate_heuristic_proposal(
    request: ProposalGenerateRequest,
    profile: ProfileBase,
    matched_projects: Optional[List[Dict[str, Any]]] = None,
    portfolio_projects: Optional[List[Dict[str, Any]]] = None,
) -> ProposalGenerateResponse:
    """
    Creates a tailored Upwork proposal according to one of the 6 distinct proposal formats.
    Works offline with zero external dependencies.
    """
    matched_projects = matched_projects or []
    job_text_lower = f"{request.job_title} {request.job_description} {' '.join(request.required_skills or [])}".lower()
    job_matched_skills = [s for s in (profile.skills or []) if s.lower() in job_text_lower]
    selected_skills = job_matched_skills[:5] if job_matched_skills else (profile.skills or [])[:4]
    skills_sample = ", ".join(selected_skills) if selected_skills else "modern software development"
    fmt = (request.proposal_format or "problem_solution").lower()
    tone = request.tone or "confident"

    # Top case-study details
    top_project_title = ""
    top_project_metric = ""
    top_project_desc = ""
    top_project_skills = ""
    top_project_achievements = []
    top_project_links = []

    if matched_projects and len(matched_projects) > 0:
        top_p = matched_projects[0]
        top_project_title = top_p.get("title", "a similar project")
        top_project_desc = top_p.get("project_description") or top_p.get("project_overview") or ""
        skills_list = top_p.get("skills") or []
        if skills_list:
            top_project_skills = ", ".join(skills_list[:3])
        if top_p.get("live_url"):
            top_project_links.append(f"Link: {top_p['live_url']}")
    elif profile.portfolio_items and len(profile.portfolio_items) > 0:
        top_project = profile.portfolio_items[0]
        top_project_title = top_project.get("title", "a similar project")
        top_project_desc = top_project.get("description", "")
    elif getattr(profile, "employment_history", None) and len(profile.employment_history) > 0:
        emp = profile.employment_history[0]
        comp = emp.get("company", "COURTSAPP")
        role = emp.get("role") or emp.get("title", "Lead AI Engineer")
        top_project_title = f"{role} at {comp}"
        bullets = emp.get("bullets", [])
        top_project_desc = bullets[0] if bullets else emp.get("description", "")

    # Extract short metrics & budget/rate note
    case_metrics = _extract_short_metrics(matched_projects or portfolio_projects)
    if case_metrics and not top_project_metric:
        top_project_metric = ", ".join(case_metrics[:3])

    budget_num = _parse_budget_number(request.budget_or_rate)
    rate_note = ""
    if budget_num and profile.hourly_rate and profile.hourly_rate > budget_num:
        rate_note = (
            f"My standard rate is ${profile.hourly_rate:g}/hr, above your ${budget_num:g}/hr target, "
            f"so I can structure delivery around fixed-price milestones."
        )

    agency_name = getattr(profile, "agency", "SiGa Systems") or "SiGa Systems"
    hook = _generate_format_hook(fmt, request.job_title, skills_sample, top_project_title, top_project_metric or top_project_desc[:120], agency_name)

    if top_project_desc:
        top_project_desc = top_project_desc.strip().rstrip(".")

    # Build format-specific body
    body_paragraphs: List[str] = [hook]

    # Proof paragraph incorporating skills and achievements
    proof_text = ""
    achievements_str = f" (Key achievements: {', '.join(top_project_achievements)})" if top_project_achievements else ""
    skills_cite = f" using {top_project_skills}" if top_project_skills else ""
    if top_project_title and top_project_metric:
        proof_text = f"Recently, on '{top_project_title}', I engineered {top_project_desc}{skills_cite} — delivering {top_project_metric}{achievements_str}."
    elif top_project_desc:
        proof_text = f"On a recent build ('{top_project_title}'), I engineered a comparable setup{skills_cite}: {top_project_desc}{achievements_str}."

    if fmt == "concise":
        # Short & Punchy (<100 words)
        if proof_text:
            body_paragraphs.append(proof_text)
        if rate_note:
            body_paragraphs.append(rate_note)
        body_paragraphs.append(
            f"Which specific endpoints or data pipelines are highest priority for phase one?\n\nBest,\n{profile.name}"
        )

    elif fmt == "proof_first":
        # Proof-First format
        body_paragraphs.append(
            f"In my work as a {profile.title}, I prioritize measurable business outcomes over theoretical features. "
            f"{proof_text} I will bring that same tested approach to your {request.job_title}."
        )
        body_paragraphs.append(
            "Here is my direct execution roadmap for your scope:\n"
            "1. Audit & Map: Review your current stack, edge cases, and API limits.\n"
            "2. Build & Verify: Develop modular, clean workflows with automated error alerting.\n"
            "3. Production Hand-off: End-to-end stress testing, video walkthrough, and clear docs."
        )
        body_paragraphs.append(
            f"What is your target go-live date? Would you be open to a 10-minute call this week to align on details?\n\nBest regards,\n{profile.name}"
        )

    elif fmt == "question_led":
        # Question-Led format
        body_paragraphs.append(
            f"Before diving into code, I like to ensure architecture decisions prevent downstream bottlenecks. "
            f"For your setup, how are you currently handling error retries and webhook rate limits? "
            f"Also, do you have staging credentials ready for testing?"
        )
        if proof_text:
            body_paragraphs.append(
                f"For context, {proof_text} Having solved these exact pitfalls before, I can save your team significant trial and error."
            )
        body_paragraphs.append(
            "My planned approach:\n"
            "1. Architectural Alignment: Finalize data models and integration contracts.\n"
            "2. Rapid Prototype: Build the core workflow and test with live sample payloads.\n"
            "3. Hardening & Launch: Add logging, retries, and deliver a clean handoff."
        )
        body_paragraphs.append(
            f"Happy to brainstorm solutions on a quick 10-minute chat if you're open to it!\n\nBest,\n{profile.name}"
        )

    elif fmt == "formal":
        # Formal / Enterprise format
        body_paragraphs.append(
            f"As an established specialist in {skills_sample}, I bring a structured, quality-first approach to software delivery. "
            f"I ensure every deliverable includes clear documentation, modular architecture, and proper security/token management."
        )
        if proof_text:
            body_paragraphs.append(f"Relevant Track Record: {proof_text}")
        body_paragraphs.append(
            "Structured Delivery Milestones:\n"
            "• Phase 1 (Discovery & Architecture): Requirements matrix, API schema validation, and risk assessment.\n"
            "• Phase 2 (Implementation & Integration): Phased sprint development with weekly check-ins.\n"
            "• Phase 3 (UAT & Knowledge Transfer): Thorough testing across edge cases, runbooks, and smooth transition."
        )
        body_paragraphs.append(
            f"I welcome the opportunity to discuss technical specifications on a brief introductory call.\n\nSincerely,\n{profile.name}"
        )

    elif fmt == "agency":
        # Agency Pitch format
        body_paragraphs.append(
            f"When you work with {agency_name}, you get dedicated lead execution from myself ({profile.title}) "
            f"backed by our full agency bench of senior developers and QA specialists. "
            f"This guarantees zero downtime, thorough code reviews, and delivery continuity throughout your project."
        )
        if proof_text:
            body_paragraphs.append(f"Recent Agency Delivery: {proof_text}")
        body_paragraphs.append(
            "Our Delivery Guarantee:\n"
            "1. Single Point of Contact: Direct technical communication with zero middleman friction.\n"
            "2. Production-Grade Standards: Peer-reviewed code, automated test runs, and clear git version control.\n"
            "3. Warranty Support: Post-launch warranty and rapid turnaround for adjustments."
        )
        body_paragraphs.append(
            f"Would you be open to a 10-minute discovery call this week to review your roadmap and deliverables?\n\nBest regards,\n{profile.name} | {agency_name}"
        )

    else:
        # Default: Problem-Solution format
        body_paragraphs.append(
            f"To solve this effectively, the focus needs to be on building a reliable, scalable flow rather than a fragile patch. "
            f"As a {profile.title}, I specialize in {skills_sample} and know where third-party integrations usually break."
        )
        if proof_text:
            body_paragraphs.append(f"Proven Experience: {proof_text}")
        body_paragraphs.append(
            "How I will tackle this:\n"
            "1. Deep Diagnostic: Review existing integrations, data payloads, and edge cases.\n"
            "2. Robust Build: Implement clean, modular logic with error handling and fallback alerts.\n"
            "3. End-to-End Testing: Validate with live test data, provide video documentation, and deliver."
        )
        body_paragraphs.append(
            f"Do you have a preferred timeframe for getting this completed? Let me know if you are open to a quick 10-minute chat!\n\nBest,\n{profile.name}"
        )

    proposal_text = "\n\n".join([p for p in body_paragraphs if p.strip()])
    # Sanitize typography artifacts
    proposal_text = re.sub(r"\.{2,}", ".", proposal_text)
    proposal_text = re.sub(r"[ \t]{2,}", " ", proposal_text)

    # Screening answers
    screening_answers: List[ScreeningAnswer] = []
    if request.screening_questions:
        for q in request.screening_questions:
            q_clean = q.strip()
            if not q_clean:
                continue
            q_lower = q_clean.lower()
            if any(w in q_lower for w in ["link", "portfolio", "sample", "github", "url", "proof", "example"]):
                proof_cite = f" On '{top_project_title}', we achieved: {top_project_metric}." if top_project_metric else ""
                links_cite = f" ({' | '.join(top_project_links)})" if top_project_links else ""
                ans = f"Yes! I have delivered several production systems in this domain.{proof_cite}{links_cite} I'm happy to share live walkthroughs and architecture diagrams during our call."
            elif any(w in q_lower for w in ["experience", "previously", "built", "worked with", "have you"]):
                metric_cite = f" (e.g. {top_project_metric})" if top_project_metric else ""
                ach_cite = f" with verified results including {top_project_achievements[0]}" if top_project_achievements else ""
                ans = f"Yes, absolutely. As a {profile.title}, I regularly build solutions with {skills_sample}{metric_cite}{ach_cite}. I can hit the ground running without ramp-up delay."
            else:
                ans = f"Yes, definitely. With hands-on experience across {skills_sample}, I prioritize clean error boundaries, reliability, and clear communication throughout."
            screening_answers.append(ScreeningAnswer(question=q_clean, answer=ans))

    # Compute Proposal Assessment & Decision Card (decision.py rule-based)
    confidence_data = None
    assessment_raw = {}
    try:
        assessment_raw = _build_rule_based_assessment(
            request=request,
            profile=profile,
            proposal_text=proposal_text,
            matched_projects=matched_projects,
        )
        confidence_data = ConfidenceAssessment(**assessment_raw)
    except Exception as conf_err:
        logger.warning(f"Failed to generate confidence assessment: {conf_err}")

    return ProposalGenerateResponse(
        proposal_format=fmt,
        proposal=proposal_text,
        hook=hook,
        solution_summary=f"Custom {fmt.replace('_', ' ').title()} strategy tailored to job requirements.",
        call_to_action="Would you be open to a quick 10-minute chat this week?",
        screening_answers=screening_answers,
        cited_projects=matched_projects,
        model_used="Heuristic Copywriting Engine (Multi-Format)",
        confidence_assessment=confidence_data,
        assessment=assessment_raw,
    )


def generate_upwork_proposal(
    request: ProposalGenerateRequest,
    profile: ProfileBase,
    portfolio_projects: Optional[List[Dict[str, Any]]] = None,
) -> ProposalGenerateResponse:
    """
    Generates a natural Upwork proposal using the Hugging Face Free Inference API,
    with matching case study proof injected, falling back to the multi-format heuristic engine.
    """
    # 1. Retrieve top matching portfolio case studies with verified metrics
    matched_projects = []
    try:
        from app.services import supabase_service, embedding_service
        job_text = embedding_service.build_job_text(request.job_title, request.job_description)
        query_vector = embedding_service.generate_embedding(job_text)
        matched_projects = supabase_service.search_matching_portfolio(
            query_embedding=query_vector,
            target_profile_id=request.profile_id,
            match_count=2
        )
    except Exception as e:
        logger.warning(f"Failed to query matching portfolio for proposal: {e}")

    # Rank available projects by direct skill/keyword overlap with the job
    ranked_pool = _rank_projects_by_skill_overlap(
        portfolio_projects or matched_projects,
        request.job_title,
        request.job_description,
        request.required_skills,
    )
    if ranked_pool:
        matched_projects = ranked_pool[:1]

    try:
        from app.services.llm_client import chat_complete

        fmt = (request.proposal_format or "problem_solution").lower()
        fmt_cfg = FORMAT_SPECS.get(fmt, FORMAT_SPECS["problem_solution"])
        max_words = fmt_cfg["max_words"]
        case_metrics = _extract_short_metrics(matched_projects or portfolio_projects)

        primary = matched_projects[0] if matched_projects else {}
        budget_num = _parse_budget_number(request.budget_or_rate)
        if budget_num and profile.hourly_rate and profile.hourly_rate > budget_num:
            rate_note = f"Freelancer rate ${profile.hourly_rate:g}/hr is above client budget ${budget_num:g}/hr: offer milestone-based pricing."
        elif budget_num:
            rate_note = "Rate is within budget: do not mention price."
        else:
            rate_note = "No budget specified: do not mention price."

        tech_skills = [
            s for s in (profile.skills or [])
            if s.lower() in f"{request.job_title} {request.job_description} {' '.join(request.required_skills or [])}".lower()
        ] or (profile.skills or [])[:5]

        # Compute unified gaps so the LLM prompt addresses real gaps (if any)
        gap_note = "None"
        try:
            eval_for_gaps = evaluate_freelancer(
                job_title=request.job_title,
                job_description=request.job_description,
                freelancer=profile.model_dump() if hasattr(profile, "model_dump") else profile.dict(),
                portfolio_projects=portfolio_projects or matched_projects or [],
                required_skills=request.required_skills,
                budget_or_rate=request.budget_or_rate,
                deadline=request.deadline,
                debug=False,
            )
            gaps = eval_for_gaps.get("experience_gaps") or []
            if gaps:
                gap_note = "; ".join(gaps[:2])
        except Exception:
            pass

        questions_str = "\n".join(f"{i+1}. {q}" for i, q in enumerate(request.screening_questions)) if request.screening_questions else "none"
        user_prompt = (
            f"FORMAT: {fmt}\n"
            f"FORMAT SPEC: {fmt_cfg['spec']}\n"
            f"WORD LIMIT: {max_words}\n\n"
            f"FREELANCER: {profile.name}, {profile.title}, ${profile.hourly_rate:g}/hr\n\n"
            f"JOB TITLE: {_clean_job_title(request.job_title)}\n"
            f"JOB DESCRIPTION: {request.job_description}\n"
            f"CLIENT BUDGET: {request.budget_or_rate or 'Not specified'}\n"
            f"SCREENING QUESTIONS: {questions_str}\n\n"
            f"PRIMARY CASE STUDY:\n"
            f"Name: {primary.get('title', 'None')}\n"
            f"Problem: {primary.get('problem_statement') or primary.get('project_overview', '')}\n"
            f"Solution: {primary.get('project_description', '')}\n"
            f"Metrics (use exactly): {', '.join(case_metrics) if case_metrics else 'None (use real deliverables, do not invent numbers)'}\n\n"
            f"TECH SKILLS TO MENTION: {', '.join(tech_skills)}\n"
            f"GAP TO ADDRESS: {gap_note}\n"
            f"RATE NOTE: {rate_note}\n\n"
            "Write the proposal now."
        )

        used_model = settings.GEMINI_MODEL

        def _invoke_llm(prompt_text: str) -> str:
            nonlocal used_model
            msgs = [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": prompt_text},
            ]
            raw, model_name, err = chat_complete(msgs, max_tokens=900, temperature=0.4)
            if not raw:
                raise RuntimeError(err or "Groq call returned empty response.")
            if model_name:
                used_model = model_name
            return raw

        proposal_candidate_text = _invoke_llm(user_prompt)

        errors = validate_proposal(proposal_candidate_text, max_words, case_metrics)
        if errors:
            logger.info(f"Retrying proposal generation to fix validation issues: {errors}")
            retry_prompt = (
                user_prompt
                + "\n\nFIX THESE ISSUES:\n- "
                + "\n- ".join(errors)
                + f"\n\nPrevious draft:\n{proposal_candidate_text}"
            )
            proposal_candidate_text = _invoke_llm(retry_prompt)

        # Split optional Answers section if screening questions were provided
        main_body = proposal_candidate_text
        answers: List[ScreeningAnswer] = []
        if request.screening_questions and "Answers" in proposal_candidate_text:
            parts = proposal_candidate_text.split("Answers", 1)
            main_body = parts[0].strip()
            ans_lines = [l.strip("-•* \t") for l in parts[1].strip().splitlines() if l.strip()]
            for i, q in enumerate(request.screening_questions):
                ans_text = ans_lines[i] if i < len(ans_lines) else ""
                if ans_text:
                    answers.append(ScreeningAnswer(question=q, answer=ans_text))

        confidence_data = None
        assessment_raw = {}
        try:
            assessment_raw = _build_rule_based_assessment(
                request=request,
                profile=profile,
                proposal_text=main_body,
                matched_projects=matched_projects,
            )
            confidence_data = ConfidenceAssessment(**assessment_raw)
        except Exception as conf_err:
            logger.warning(f"Failed to generate confidence assessment: {conf_err}")

        return ProposalGenerateResponse(
            proposal_format=fmt,
            proposal=main_body,
            hook="\n".join(main_body.splitlines()[:2]).strip(),
            solution_summary=f"AI-synthesized custom {fmt} proposal",
            call_to_action="Technical closing question included in proposal.",
            screening_answers=answers,
            cited_projects=matched_projects,
            model_used=used_model,
            confidence_assessment=confidence_data,
            assessment=assessment_raw,
            ai_fallback=False,
            ai_error=None,
        )

    except Exception as e:
        logger.error(f"Groq proposal generation failed: {e}")
        fallback = generate_heuristic_proposal(request, profile, matched_projects, portfolio_projects)
        fallback.ai_fallback = True
        fallback.ai_error = str(e)
        return fallback
