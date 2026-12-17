"""
Tests for Proposal Strategy Recommendations (strategy_service + /api/proposal/strategy).
"""

import numpy as np
import pytest
from fastapi import HTTPException
from app.schemas.profile import ProfileResponse
from app.schemas.proposal import ProposalStrategyRequest

AI_FREELANCER = {
    "id": "prof-ai-1",
    "name": "Arun Sharma",
    "title": "AI & Python Automation Engineer",
    "hourly_rate": 45.0,
    "bio": "5 years building FastAPI microservices, RAG chatbots, and LangChain pipelines.",
    "skills": ["Python", "FastAPI", "LangChain", "RAG", "n8n"],
    "agency": "SiGa Systems",
    "work_history": [],
    "experience_summary": "Delivered production RAG and automation systems.",
}

PORTFOLIO = [
    {
        "id": "proj-1",
        "title": "FinTech RAG Chatbot",
        "project_description": "Built a Python FastAPI RAG chatbot with LangChain that cut support tickets by 45%.",
        "skills": ["Python", "FastAPI", "LangChain", "RAG"],
    }
]


def test_strategy_returns_highlights_strengths_projects_and_approach(monkeypatch):
    import app.services.strategy_service as ss
    import app.services.evaluation_service as es
    import app.services.llm_client as lc

    monkeypatch.setattr(lc.settings, "GROQ_API_KEY", "", raising=False)
    monkeypatch.setattr(es, "_embed_texts", lambda texts: np.full((len(texts), 384), 0.1))

    req = ProposalStrategyRequest(
        profile_id="prof-ai-1",
        job_title="Python AI Chatbot Developer",
        job_description="We need an AI engineer to build a RAG chatbot using Python, FastAPI, and LangChain.",
        required_skills=["Python", "FastAPI", "LangChain"],
    )
    res = ss.generate_proposal_strategy(req, AI_FREELANCER, PORTFOLIO)

    assert res.freelancer_name == "Arun Sharma"
    assert res.recommended_format in {
        "concise", "problem_solution", "proof_first", "question_led", "formal", "agency"
    }
    assert len(res.key_highlights) >= 1
    assert len(res.freelancer_strengths) >= 1
    assert len(res.relevant_portfolio_projects) == 1
    assert res.relevant_portfolio_projects[0]["title"] == "FinTech RAG Chatbot"
    assert len(res.recommended_approach) >= 3


def test_concise_format_recommended_for_urgent_short_job(monkeypatch):
    import app.services.strategy_service as ss
    import app.services.evaluation_service as es
    import app.services.llm_client as lc

    monkeypatch.setattr(lc.settings, "GROQ_API_KEY", "", raising=False)
    monkeypatch.setattr(es, "_embed_texts", lambda texts: np.full((len(texts), 384), 0.1))

    req = ProposalStrategyRequest(
        profile_id="prof-ai-1",
        job_title="Urgent Python API fix",
        job_description="Need an ASAP fix for a FastAPI webhook endpoint today.",
        required_skills=["Python", "FastAPI"],
    )
    res = ss.generate_proposal_strategy(req, AI_FREELANCER, [])
    assert res.recommended_format == "concise"


def test_strategy_router_handler_404_and_200(monkeypatch):
    from backend.app.api.v1.endpoints.proposal import generate_strategy
    import app.services.supabase_service as supa
    import app.services.strategy_service as ss
    import app.services.evaluation_service as es
    import app.services.llm_client as lc

    monkeypatch.setattr(lc.settings, "GROQ_API_KEY", "", raising=False)
    monkeypatch.setattr(es, "_embed_texts", lambda texts: np.full((len(texts), 384), 0.1))
    monkeypatch.setattr(supa, "get_profile_by_id", lambda pid: None)

    req = ProposalStrategyRequest(
        profile_id="missing-id",
        job_title="Python Developer",
        job_description="Build a Python FastAPI service with clean REST endpoints.",
    )
    with pytest.raises(HTTPException) as exc:
        generate_strategy(req)
    assert exc.value.status_code == 404

    fake_profile = ProfileResponse(
        id="prof-ai-1",
        name=AI_FREELANCER["name"],
        title=AI_FREELANCER["title"],
        bio=AI_FREELANCER["bio"],
        hourly_rate=AI_FREELANCER["hourly_rate"],
        skills=AI_FREELANCER["skills"],
        languages=["English"],
        working_style=[],
        badges=[],
        education=[],
        certifications=[],
        work_history=[],
        employment_history=[],
        testimonials=[],
        portfolio_items=[],
        past_proposals=[],
    )
    monkeypatch.setattr(supa, "get_profile_by_id", lambda pid: fake_profile)
    monkeypatch.setattr(supa, "list_portfolio_projects", lambda profile_id: PORTFOLIO)

    resp = generate_strategy(req)
    assert resp.freelancer_name == "Arun Sharma"
    assert len(resp.recommended_approach) >= 3
