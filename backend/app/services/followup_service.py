"""
followup_service.py — Automated Upwork Follow-up Message Generation

Generates personalized, non-needy Upwork follow-up sequences:
1. 48-Hour Follow-Up:
   - Sent 2 days post-proposal (or after a recent exchange).
   - Briefly reminds the client of the submitted proposal, adds fresh job-relevant
     value without repeating the original proposal, or responds directly if the
     client has already replied.
2. 5-Day Follow-Up:
   - Sent 5–7 days post-proposal.
   - Explicitly conditioned on the original proposal, 48-hour follow-up, and
     communication history so wording and angle remain distinct.
   - Highlights verified portfolio/skills proof and offers a low-friction close.
"""

from __future__ import annotations
import logging
import json
import re
from typing import Dict, Any, List, Optional, Tuple

from app.core.config import settings
from app.schemas.followup import (
    FollowUpGenerateRequest,
    FollowUpGenerateResponse,
    FollowUpMessage
)
from app.schemas.profile import ProfileBase
logger = logging.getLogger(__name__)

NEEDY_PHRASES = (
    "checking in",
    "just checking",
    "did you check",
    "just following up",
    "just wanted to follow",
    "i hope this finds you",
    "i wanted to check",
    "circling back",
    "touching base",
    "i haven't heard from you",
)


def _clean_text(text: str) -> str:
    """Normalize whitespace and eliminate accidental double periods."""
    if not text:
        return ""
    lines = [re.sub(r" {2,}", " ", line).strip() for line in text.strip().splitlines()]
    cleaned = "\n".join(lines)
    cleaned = re.sub(r"\.{2,}", ".", cleaned)
    cleaned = re.sub(r"\n{3,}", "\n\n", cleaned)
    return cleaned.strip()


def _clean_job_title(title: str) -> str:
    """Strip common posting prefixes from job title."""
    return re.sub(
        r"^(looking\s+for|need\s+(a\s+|an\s+)?|seeking\s+(a\s+|an\s+)?|wanted:\s*|hiring\s+(a\s+|an\s+)?|we\s+need\s+(a\s+|an\s+)?)",
        "",
        (title or "").strip(),
        flags=re.IGNORECASE,
    ).strip().rstrip(",;:") or "your project"


def _detect_client_reply(req: FollowUpGenerateRequest) -> bool:
    """Determine if a prior client reply exists from explicit flag or communication log."""
    if getattr(req, "has_client_reply", False):
        return True
    history = (getattr(req, "communication_history", "") or "").lower()
    if not history.strip():
        return False
    reply_markers = ("client:", "client replied", "they replied", "replied:", "response:", "client asked")
    return any(marker in history for marker in reply_markers)


def _extract_communication_focus(history: str, job_title: str, skills: List[str]) -> str:
    """
    Extract a grounded focus phrase from client communication history without inventing facts.
    Returns an empty string when no clear topic is present.
    """
    if not history or not history.strip():
        return ""

    # Look for explicit mentions of skills or common workflow topics present in history
    history_lower = history.lower()
    matched_terms = [s for s in skills if s and s.lower() in history_lower]
    if matched_terms:
        return f"your notes on {', '.join(matched_terms[:2])}"

    # Extract key domain words that appear in the history text
    domain_terms = [
        "timeline", "budget", "scope", "api", "integration", "architecture",
        "deployment", "webhook", "database", "scraping", "rag", "workflow", "demo",
    ]
    found_domain = [t for t in domain_terms if t in history_lower]
    if found_domain:
        return f"your thoughts on {' and '.join(found_domain[:2])}"

    return "your recent message"


def _pick_distinct_project(
    matched_projects: Optional[List[Dict[str, Any]]],
    profile: ProfileBase,
    original_proposal: str,
) -> Tuple[Optional[str], str, str]:
    """
    Select a verified portfolio project for the 5-day follow-up.
    Prefers a project NOT already named in original_proposal to avoid repetition.
    Returns (title, metric, live_url) — title is None if no real portfolio exists.
    """
    candidates: List[Dict[str, Any]] = []
    if matched_projects:
        candidates.extend(matched_projects)
    if profile.portfolio_items:
        for item in profile.portfolio_items:
            candidates.append(
                {
                    "title": item.get("title", ""),
                    "project_description": item.get("description", ""),
                    "live_url": item.get("link", "") or item.get("live_url", ""),
                }
            )

    if not candidates:
        return None, "", ""

    proposal_lower = (original_proposal or "").lower()
    chosen = candidates[0]
    for cand in candidates:
        title = (cand.get("title") or "").strip()
        if title and title.lower() not in proposal_lower:
            chosen = cand
            break

    title = (chosen.get("title") or "").strip()
    if not title:
        return None, "", ""

    desc = (chosen.get("project_description") or chosen.get("project_overview") or "").strip()
    live_url = (chosen.get("live_url") or "").strip()
    if "example" in live_url.lower():
        live_url = ""

    metric = ""
    m = re.search(
        r"(\$[\d,\.]+[kmb]?|\d+x|\d+%\b|\d+[\+,]?\s*(hours|records|leads|clients|users|tickets))",
        desc,
        flags=re.IGNORECASE,
    )
    if m:
        metric = m.group(0)

    return title, metric, live_url


def _relevant_skills_for_job(job_title: str, job_desc: str, skills: List[str]) -> List[str]:
    """Rank freelancer skills by direct presence in the job title and description."""
    if not skills:
        return []
    job_text = f"{job_title} {job_desc}".lower()
    matched = [s for s in skills if s.lower() in job_text]
    others = [s for s in skills if s not in matched]
    return (matched + others)[:3]


def _generate_technical_tip(
    job_title: str,
    job_desc: str,
    skills: List[str],
    original_proposal: str = "",
) -> str:
    """
    Derive an actionable, job-relevant architectural tip for the 48-hour follow-up,
    avoiding points already explicitly covered in original_proposal.
    """
    text = f"{job_title} {job_desc}".lower()
    prop_lower = (original_proposal or "").lower()

    candidates: List[Tuple[Tuple[str, ...], str, str]] = [
        (
            ("n8n", "make.com", "zapier", "webhook", "automation"),
            "exponential backoff",
            "configuring exponential backoff with dead-letter alerts on webhook routers prevents dropped payloads during API rate limits",
        ),
        (
            ("scrape", "scraping", "playwright", "scrapy", "crawler"),
            "fingerprint rotation",
            "isolating headless browser workers with request throttling and proxy rotation helps avoid anti-bot blocks at scale",
        ),
        (
            ("rag", "vector", "embedding", "llm", "langchain", "pgvector", "chatbot"),
            "hybrid",
            "combining hybrid keyword search with vector reranking improves retrieval precision while keeping response latency low",
        ),
        (
            ("fastapi", "django", "flask", "backend", "api"),
            "async worker",
            "offloading long-running operations to async background queues keeps API endpoints responsive under concurrent traffic",
        ),
        (
            ("react", "next.js", "frontend", "tailwind", "vue"),
            "bundle",
            "splitting heavy client routes and debouncing state-driven queries keeps interactive dashboards fast",
        ),
    ]

    for triggers, dedup_cue, tip in candidates:
        if any(k in text for k in triggers) and dedup_cue not in prop_lower:
            return tip

    # Fallback tip grounded in the freelancer's relevant skill
    rel_skills = _relevant_skills_for_job(job_title, job_desc, skills)
    top_skill = rel_skills[0] if rel_skills else "clean API boundaries"
    if "retry" not in prop_lower and "error handling" not in prop_lower:
        return f"building clear error boundaries and structured logging around {top_skill} saves debugging time as usage grows"
    return f"structuring modular interfaces around {top_skill} keeps future integrations straightforward to extend"


def _build_heuristic_48h(
    req: FollowUpGenerateRequest,
    profile: ProfileBase,
    clean_title: str,
    greeting: str,
    has_reply: bool,
    comm_focus: str,
) -> FollowUpMessage:
    """Generate the 48-hour follow-up message with reply and proposal-dedup guardrails."""
    skills = _relevant_skills_for_job(req.job_title, req.job_description, profile.skills or [])
    skill_phrase = ", ".join(skills[:2]) if skills else "the core stack"
    tech_tip = _generate_technical_tip(
        req.job_title,
        req.job_description,
        profile.skills or [],
        req.original_proposal or "",
    )

    if has_reply:
        focus_ref = comm_focus or "your recent message"
        message = (
            f"{greeting} thanks again for {focus_ref} about {clean_title}.\n\n"
            f"One quick tip for your {skill_phrase} setup: {tech_tip}.\n\n"
            f"Want me to send a short step-by-step plan or answer any questions?\n\n"
            f"Best,\n{profile.name}"
        )
        strategy_note = (
            "Client reply detected: skips cold proposal reminder, builds directly on their last message, "
            "and offers a constructive next step."
        )
        talking_points = [
            "Acknowledges existing client reply without repeating the full proposal",
            "Adds a simple tip tailored to job requirements",
            "Invites next-step alignment without pressure",
        ]
    else:
        message = (
            f"{greeting} quick tip for your {skill_phrase} setup: {tech_tip}.\n\n"
            f"Happy to answer any quick questions if you are still reviewing proposals.\n\n"
            f"Best,\n{profile.name}"
        )
        strategy_note = (
            "Sent 48 hours post-proposal. Briefly reminds the client of your application, adds fresh "
            "stack-specific value without repeating the proposal, and invites conversation."
        )
        talking_points = [
            "Brief reminder of the submitted proposal without duplicating it",
            "Fresh architectural insight tailored to the job requirements",
            "Shows genuine interest in discussing the project",
        ]

    return FollowUpMessage(
        timing_type="48_hour",
        timing_label="48-Hour Value-Add Follow-Up",
        subject_hint=f"Quick thought on your {clean_title} setup",
        message=_clean_text(message),
        strategy_note=strategy_note,
        key_talking_points=talking_points,
    )


def _build_heuristic_5d(
    req: FollowUpGenerateRequest,
    profile: ProfileBase,
    clean_title: str,
    greeting: str,
    has_reply: bool,
    comm_focus: str,
    msg_48h: FollowUpMessage,
    project_info: Tuple[Optional[str], str, str],
) -> FollowUpMessage:
    """
    Generate the 5-day follow-up message using distinct phrasing and angle from
    the original proposal and the 48-hour message.
    """
    proj_title, proj_metric, proj_url = project_info
    skills = _relevant_skills_for_job(req.job_title, req.job_description, profile.skills or [])
    skill_summary = ", ".join(skills[:3]) if skills else "this stack"

    if proj_title:
        metric_clause = f" ({proj_metric})" if proj_metric else ""
        link_clause = f" — {proj_url}" if proj_url else ""
        proof_sentence = (
            f"I recently built '{proj_title}'{metric_clause}{link_clause} using {skill_summary}."
        )
    else:
        proof_sentence = (
            f"I have hands-on experience with {skill_summary} for projects like this."
        )

    proof_inline = (
        proof_sentence
        if proof_sentence.startswith("I ")
        else proof_sentence[0].lower() + proof_sentence[1:]
    )

    if has_reply:
        focus_ref = comm_focus or "our earlier chat"
        message = (
            f"{greeting} hope your week is going well. Following on from {focus_ref} about '{clean_title}', "
            f"{proof_inline}\n\n"
            f"Happy to jump on a quick 10-minute call whenever you have time. No rush at all.\n\n"
            f"Best,\n{profile.name}"
        )
        strategy_note = (
            "5-day reply-aware continuation: respects their timeline, reinforces proof without "
            "repeating the 48-hour message, and offers a low-friction call."
        )
    else:
        message = (
            f"{greeting} hope your week is going well. If you are still hiring for '{clean_title}', "
            f"{proof_inline}\n\n"
            f"Let me know if you want to chat for 10 minutes. No pressure!\n\n"
            f"Best regards,\n{profile.name}"
        )
        strategy_note = (
            "Sent 5 days post-proposal. Uses completely different wording from the 48-hour note, "
            "highlights verified portfolio/skill proof, and offers a zero-pressure close."
        )

    return FollowUpMessage(
        timing_type="5_day",
        timing_label="5-Day Case Study Proof & Soft Close",
        subject_hint=f"Relevant background for {clean_title}",
        message=_clean_text(message),
        strategy_note=strategy_note,
        key_talking_points=[
            "Distinct wording and angle from the 48-hour follow-up",
            "Grounded portfolio or skill proof aligned to job needs",
            "Friendly, zero-pressure invitation to connect",
        ],
    )


def generate_heuristic_followups(
    req: FollowUpGenerateRequest,
    profile: ProfileBase,
    matched_projects: Optional[List[Dict[str, Any]]] = None,
) -> FollowUpGenerateResponse:
    """
    100% offline heuristic generator for 48-hour and 5-day Upwork follow-ups.
    Runs separate 48-hour and 5-day generators so the 5-day message adapts to
    both the 48-hour message and prior client communication.
    """
    clean_title = _clean_job_title(req.job_title)
    greeting = f"Hi {req.client_name.strip()}," if req.client_name and req.client_name.strip() else "Hi,"
    has_reply = _detect_client_reply(req)
    skills = profile.skills or []
    comm_focus = _extract_communication_focus(req.communication_history or "", clean_title, skills)
    project_info = _pick_distinct_project(matched_projects, profile, req.original_proposal or "")

    msg_48h = _build_heuristic_48h(
        req=req,
        profile=profile,
        clean_title=clean_title,
        greeting=greeting,
        has_reply=has_reply,
        comm_focus=comm_focus,
    )
    msg_5d = _build_heuristic_5d(
        req=req,
        profile=profile,
        clean_title=clean_title,
        greeting=greeting,
        has_reply=has_reply,
        comm_focus=comm_focus,
        msg_48h=msg_48h,
        project_info=project_info,
    )

    return FollowUpGenerateResponse(
        job_title=req.job_title,
        freelancer_name=profile.name,
        messages=[msg_48h, msg_5d],
    )


def _passes_quality_guardrails(text: str, other_text: str = "") -> bool:
    """Validate that an LLM-generated message is concise, non-needy, and not a duplicate."""
    if not text or len(text.strip()) < 25:
        return False
    words = text.split()
    if len(words) > 120:
        return False
    lower = text.lower()
    if any(phrase in lower for phrase in NEEDY_PHRASES):
        return False
    if other_text:
        w1 = set(re.findall(r"[a-z0-9]{4,}", lower))
        w2 = set(re.findall(r"[a-z0-9]{4,}", other_text.lower()))
        if w1 and w2:
            overlap = len(w1 & w2) / max(len(w1), len(w2))
            if overlap > 0.72:
                return False
    return True


def _call_llm_followup(client: Any, system_prompt: str, user_prompt: str) -> str:
    """Call Hugging Face chat completion with text_generation fallback."""
    try:
        resp = client.chat.completions.create(
            model=settings.HF_GENERATION_MODEL,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            max_tokens=260,
            temperature=0.65,
        )
        return (resp.choices[0].message.content or "").strip()
    except Exception:
        combined = f"{system_prompt}\n\n{user_prompt}"
        return (
            client.text_generation(
                combined,
                model=settings.HF_GENERATION_MODEL,
                max_new_tokens=260,
                temperature=0.65,
            )
            or ""
        ).strip()


def generate_followup_messages(
    req: FollowUpGenerateRequest,
    profile: ProfileBase,
    matched_projects: Optional[List[Dict[str, Any]]] = None,
) -> FollowUpGenerateResponse:
    """
    Orchestrates 48-hour and 5-day follow-up generation using Groq,
    with placeholder/link rejection + 1 auto-retry and explicit fallback flagging.
    """
    matched_projects = matched_projects or []
    if not matched_projects:
        try:
            from app.services import supabase_service, embedding_service
            job_text = embedding_service.build_job_text(req.job_title, req.job_description)
            query_vector = embedding_service.generate_embedding(job_text)
            matched_projects = supabase_service.search_matching_portfolio(
                query_embedding=query_vector,
                target_profile_id=req.profile_id,
                match_count=3,
            )
        except Exception as e:
            logger.warning(f"Could not retrieve matched portfolio for follow-up: {e}")

    heuristic_resp = generate_heuristic_followups(req, profile, matched_projects)
    heuristic_48h, heuristic_5d = heuristic_resp.messages[0], heuristic_resp.messages[1]

    try:
        from app.services.llm_client import chat_complete

        clean_title = _clean_job_title(req.job_title)
        has_reply = _detect_client_reply(req)
        proj_title, proj_metric, proj_url = _pick_distinct_project(
            matched_projects, profile, req.original_proposal or ""
        )
        skills = _relevant_skills_for_job(req.job_title, req.job_description, profile.skills or [])

        system_prompt = """You write Upwork follow-ups as the freelancer, first person, plain text, using simple everyday words and short sentences.
RULES:
1. Two messages. 48h: one technical tip using the job's own nouns, do not repeat the proposal, max 70 words. 5d: a different case study with its real outcome metric, then a soft close, max 70 words.
2. Never say "just checking in", "did you review", "I'd love to discuss", "learn more about your priorities".
3. Use only links, metrics and project names provided. Never invent links or placeholders. If no link is given, omit it.
4. If CLIENT NAME is empty, start with "Hi there,".
5. If a client reply is given, respond to it directly in both messages.
6. The 5d message must not reuse wording from the 48h message or the proposal.
7. End each with a low-pressure line.
8. Return JSON: {"followup_48h": "...", "followup_5d": "..."}"""

        case_study_line = (
            f"Case Study: '{proj_title}'"
            + (f" (Metric: {proj_metric})" if proj_metric else "")
            + (f" (Link: {proj_url})" if proj_url else " (No link provided)")
            if proj_title
            else "Case Study: None provided (rely only on verified skills; do not invent a project)."
        )

        user_prompt = (
            f"FREELANCER: {profile.name} (Skills: {', '.join(skills) or 'N/A'})\n"
            f"CLIENT NAME: {req.client_name.strip()}\n"
            f"JOB TITLE: {clean_title}\n"
            f"JOB DESCRIPTION: {req.job_description[:700]}\n"
            f"ORIGINAL PROPOSAL: {(req.original_proposal or 'Not provided')[:700]}\n"
            f"CLIENT REPLY / HISTORY: {(req.communication_history or 'None')[:500]}\n"
            f"HAS CLIENT REPLY: {'Yes' if has_reply else 'No'}\n"
            f"{case_study_line}\n"
        )

        def _has_forbidden_placeholders(t: str) -> bool:
            low = (t or "").lower()
            return "example.com" in low or "github.com/example" in low or "[" in (t or "")

        def _parse_pair(raw_text: str) -> Tuple[str, str]:
            m = re.search(r"\{[\s\S]*\}", raw_text or "")
            if not m:
                return "", ""
            data = json.loads(m.group(0))
            return _clean_text(data.get("followup_48h", "")), _clean_text(data.get("followup_5d", ""))

        raw, _, err = chat_complete(
            [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            max_tokens=450,
            temperature=0.4,
        )
        if not raw:
            raise RuntimeError(err or "Groq follow-up call failed.")

        f48, f5d = _parse_pair(raw)
        if _has_forbidden_placeholders(f48) or _has_forbidden_placeholders(f5d) or not f48 or not f5d:
            retry_prompt = (
                user_prompt
                + "\nFIX: Remove any 'example.com', 'github.com/example', or '[' placeholders and return valid JSON with both followup_48h and followup_5d."
            )
            raw_retry, _, err_retry = chat_complete(
                [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": retry_prompt},
                ],
                max_tokens=450,
                temperature=0.4,
            )
            if raw_retry:
                f48_r, f5d_r = _parse_pair(raw_retry)
                if f48_r and f5d_r and not _has_forbidden_placeholders(f48_r) and not _has_forbidden_placeholders(f5d_r):
                    f48, f5d = f48_r, f5d_r

        if not f48 or not f5d:
            raise RuntimeError("Groq follow-up output failed validation.")

        return FollowUpGenerateResponse(
            job_title=req.job_title,
            freelancer_name=profile.name,
            messages=[
                FollowUpMessage(
                    timing_type="48_hour",
                    timing_label=heuristic_48h.timing_label,
                    subject_hint=heuristic_48h.subject_hint,
                    message=f48,
                    strategy_note=heuristic_48h.strategy_note,
                    key_talking_points=heuristic_48h.key_talking_points,
                ),
                FollowUpMessage(
                    timing_type="5_day",
                    timing_label=heuristic_5d.timing_label,
                    subject_hint=heuristic_5d.subject_hint,
                    message=f5d,
                    strategy_note=heuristic_5d.strategy_note,
                    key_talking_points=heuristic_5d.key_talking_points,
                ),
            ],
            ai_fallback=False,
            ai_error=None,
        )

    except Exception as e:
        logger.error(f"Groq follow-up generation failed: {e}")
        heuristic_resp.ai_fallback = True
        heuristic_resp.ai_error = str(e)
        return heuristic_resp
