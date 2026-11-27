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
from typing import Dict, Any, List, Optional
from app.config import settings
from app.models import (
    ProposalGenerateRequest,
    ProposalGenerateResponse,
    ScreeningAnswer,
    ProfileBase,
    ConfidenceAssessment,
)
from app.services.evaluation_service import assess_proposal_confidence, evaluate_freelancer

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """You are an expert, top-rated Upwork proposal writer. Write in the freelancer's first-person voice.

CRITICAL RULES:
1. INBOX PREVIEW (LINES 1-2): Name the client's exact tools and goal immediately. Never open with generic pleasantries ("Hi! Reading through your requirements...", "You're looking for someone who...", "I hope this email finds you well").
2. CASE STUDY PROOF: Rewrite the case study in first person in 2 sentences max with concrete numbers/outcomes. Do not paste raw problem/solution text or end with trailing "..".
3. IMPLEMENTATION PLAN: Provide a 3-step plan specific to THIS job (referencing the client's APIs, data flow, or tools). Omit only if format is "concise".
4. TESTIMONIAL: Quote the testimonial in full only if concise and relevant; otherwise omit. Never truncate with "...".
5. NATURAL SKILLS: Mention 2-3 skills naturally inside the solution context. Never list them as raw keywords.
6. DIAGNOSTIC QUESTION: Ask ONE smart technical question about their current setup/stack.
7. SOFT CTA: End with a low-friction invitation to a 10-minute call.
8. FORMAT SPECIFICS:
   - "concise": Under 100 words. Direct value proposition, no plan list, zero filler.
   - "problem_solution": Diagnoses their core bottleneck, outlines the fix, then a 3-step execution plan.
   - "proof_first": Opens immediately with your case-study numbers and past result, then bridges into their scope.
   - "question_led": Opens with 2 smart technical questions about their workflow, proving you understand the nuances.
   - "formal": Structured, enterprise-grade, addressing scalability, error boundaries, security, and milestones.
   - "agency": Pitch as the lead specialist backed by the agency (SiGa Systems), emphasizing continuity and delivery guarantee.
9. SCREENING QUESTIONS: Answer each question directly in 1-2 sentences with relevant proof.
"""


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

    if f == "proof_first" and top_project_metric:
        return f"On a project very similar to your {job_title}, I delivered: {top_project_metric}. I can apply the exact same architecture to get this built for you."

    if f == "concise":
        return f"I can build your {job_title} using {skills_str} cleanly and quickly — with zero ramp-up time needed."

    if f == "question_led":
        return f"For your {job_title}, are you currently using existing webhooks or starting from scratch? Getting that piece right from day one will save weeks of refactoring."

    if f == "formal":
        return f"Your requirements for {job_title} align directly with our enterprise delivery standards across {skills_str}, with full test coverage and documentation."

    if f == "agency":
        ag = agency_name or "SiGa Systems"
        return f"As lead engineer with {ag}, I can take complete ownership of your {job_title} backed by our dedicated QA and engineering team."

    # Default: problem_solution
    return f"Your post for '{job_title}' caught my attention because this exact bottleneck is something I solve regularly using {skills_str}."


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
    skills_sample = ", ".join(profile.skills[:4]) if profile.skills else "modern software development"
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

    agency_name = getattr(profile, "agency", "SiGa Systems") or "SiGa Systems"
    hook = _generate_format_hook(fmt, request.job_title, skills_sample, top_project_title, top_project_desc[:120], agency_name)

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
        body_paragraphs.append(
            f"Which specific endpoints or workflow triggers are highest priority for you? "
            f"Would you be open to a quick 10-minute chat this week to kick this off?\n\nBest,\n{profile.name}"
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

    # Compute Confidence Assessment & Decision Card
    confidence_data = None
    try:
        profile_dict = profile.model_dump() if hasattr(profile, "model_dump") else profile.dict()
        job_input_dict = {
            "job_title": request.job_title,
            "job_description": request.job_description,
            "screening_questions": request.screening_questions,
            "budget_or_rate": request.budget_or_rate,
            "deadline": request.deadline,
            "required_skills": request.required_skills,
        }
        assessment_raw = assess_proposal_confidence(
            evaluation=None,
            proposal_text=proposal_text,
            profile=profile_dict,
            job_input=job_input_dict,
            portfolio_projects=portfolio_projects,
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

    if not settings.HF_TOKEN:
        logger.info("HF_TOKEN not set; utilizing multi-format heuristic proposal engine.")
        return generate_heuristic_proposal(request, profile, matched_projects, portfolio_projects)

    try:
        from huggingface_hub import InferenceClient
        client = InferenceClient(token=settings.HF_TOKEN)

        agency_str = f"{profile.agency} ({profile.job_success_score})" if getattr(profile, "agency", None) else "SiGa Systems"
        fmt = (request.proposal_format or "problem_solution").lower()

        # Format case study proof into prompt context
        case_study_context = ""
        if matched_projects:
            case_study_context = "PROVEN CASE STUDIES TO CITE:\n"
            for p in matched_projects:
                case_study_context += (
                    f"- Project: '{p.get('title')}'\n"
                    f"  Role: {p.get('role', 'N/A')}\n"
                    f"  Description: {p.get('project_description', '')}\n"
                    f"  Skills: {', '.join(p.get('skills', []))}\n"
                    f"  Overview: {p.get('project_overview', '')}\n"
                    f"  Related Builds: {p.get('related_builds', '')}\n"
                )

        profile_context = (
            f"Freelancer Name: {profile.name}\n"
            f"Headline: {profile.title}\n"
            f"Hourly Rate: ${profile.hourly_rate}/hr\n"
            f"Location: {getattr(profile, 'location', '')}\n"
            f"Agency & JSS: {agency_str}\n"
            f"Skills: {', '.join(profile.skills)}\n"
            f"Bio: {profile.bio}\n"
            f"{case_study_context}\n"
        )

        job_context = (
            f"Job Title: {request.job_title}\n"
            f"Job Description: {request.job_description}\n"
            f"Target Proposal Format: {fmt}\n"
            f"Requested Tone: {request.tone}\n"
        )
        if request.screening_questions:
            job_context += "Screening Questions:\n" + "\n".join(
                f"{i+1}. {q}" for i, q in enumerate(request.screening_questions)
            )

        user_prompt = (
            f"{profile_context}\n\n{job_context}\n\n"
            f"Write a winning Upwork proposal in the '{fmt}' format. "
            "Follow the critical rules: punchy inbox preview hook in lines 1-2, first-person case study metrics, "
            "and natural answers to screening questions if provided. "
            "Output strictly in JSON format:\n"
            "{\n"
            '  "hook": "Opening 1-2 punchy lines for inbox preview",\n'
            '  "proposal": "Complete proposal text",\n'
            '  "screening_answers": [\n'
            '    {"question": "question text", "answer": "friendly, direct answer based on background and project metrics"}\n'
            "  ]\n"
            "}"
        )

        messages = [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_prompt}
        ]

        logger.info(f"Dispatching proposal generation request to Hugging Face: {settings.HF_GENERATION_MODEL} (Format: {fmt})")
        response = client.chat.completions.create(
            model=settings.HF_GENERATION_MODEL,
            messages=messages,
            max_tokens=900,
            temperature=0.7,
            
        )

        raw_output = response.choices[0].message.content or ""

        proposal_candidate_text = raw_output

        # Extract JSON using regular expressions
        json_match = re.search(r"\{.*\}", raw_output, re.DOTALL)
        data = {}
        if json_match:
            try:
                data = json.loads(json_match.group(0))
                if isinstance(data, dict) and data.get("proposal"):
                    proposal_candidate_text = data.get("proposal")
            except Exception as parse_err:
                logger.warning(f"Failed to parse LLM JSON response: {parse_err}")

        # Compute Confidence Assessment & Decision Card for LLM generated proposal
        confidence_data = None
        try:
            profile_dict = profile.model_dump() if hasattr(profile, "model_dump") else profile.dict()
            job_input_dict = {
                "job_title": request.job_title,
                "job_description": request.job_description,
                "screening_questions": request.screening_questions,
                "budget_or_rate": request.budget_or_rate,
                "deadline": request.deadline,
                "required_skills": request.required_skills,
            }
            assessment_raw = assess_proposal_confidence(
                evaluation=None,
                proposal_text=proposal_candidate_text,
                profile=profile_dict,
                job_input=job_input_dict,
                portfolio_projects=portfolio_projects,
            )
            confidence_data = ConfidenceAssessment(**assessment_raw)
        except Exception as conf_err:
            logger.warning(f"Failed to generate confidence assessment: {conf_err}")

        if data and isinstance(data, dict):
            answers = [
                ScreeningAnswer(
                    question=str(item.get("question", "")),
                    answer=str(item.get("answer", ""))
                )
                for item in data.get("screening_answers", [])
            ]
            return ProposalGenerateResponse(
                proposal_format=fmt,
                proposal=data.get("proposal", raw_output),
                hook=data.get("hook", ""),
                solution_summary=f"AI-synthesized custom {fmt} proposal",
                call_to_action="Friendly discovery call pitch included in proposal.",
                screening_answers=answers,
                cited_projects=matched_projects,
                model_used=settings.HF_GENERATION_MODEL,
                confidence_assessment=confidence_data,
            )

        # Fallback to plain text if JSON formatting failed
        return ProposalGenerateResponse(
            proposal_format=fmt,
            proposal=raw_output,
            hook=raw_output.split("\n")[0] if raw_output else "",
            screening_answers=[],
            cited_projects=matched_projects,
            model_used=settings.HF_GENERATION_MODEL,
            confidence_assessment=confidence_data,
        )

    except Exception as e:
        logger.error(f"Hugging Face proposal inference error: {e}. Falling back to multi-format heuristic engine.")
        return generate_heuristic_proposal(request, profile, matched_projects, portfolio_projects)
