"""
Tests for unified scoring, bullet-only requirement parsing, project fit, and alias normalization.
"""

import numpy as np
from app.services.evaluation_service import (
    evaluate_freelancer,
    split_job_requirements,
    extract_tech_skills,
    _clean_project_title,
)


def test_card_and_report_scores_are_identical_and_deterministic(monkeypatch):
    import app.services.evaluation_service as es
    monkeypatch.setattr(es, "_embed_texts", lambda texts: np.full((len(texts), 384), 0.2))

    freelancer = {
        "id": "alex-1",
        "name": "Alex Chen",
        "title": "Senior AI Agent & Full-Stack Python Engineer",
        "hourly_rate": 75.0,
        "bio": "Built RAG pipelines, FastAPI backends, React.js frontends, OpenAI integrations, and Supabase pgvector.",
        "skills": ["Python", "FastAPI", "React", "OpenAI", "Supabase", "pgvector", "RAG"],
        "work_history": [],
    }
    projects = [
        {
            "id": "p-rag",
            "title": "Enterprise Knowledge RAG Engine with Supabase pgvector Copy title",
            "project_description": "Indexed 2M+ docs with 320ms latency and 96% accuracy using FastAPI, React, OpenAI, Supabase pgvector.",
            "skills": ["Python", "FastAPI", "React", "OpenAI", "Supabase", "pgvector", "RAG"],
        }
    ]
    job_title = "Full-Stack Developer Needed for AI-Powered SaaS Application"
    job_desc = (
        "We are building an AI SaaS product.\n"
        "Responsibilities:\n"
        "- Build backend APIs with FastAPI and Supabase pgvector\n"
        "- Implement authentication and user management\n"
        "- Integrate OpenAI embeddings and React frontend\n"
    )

    r1 = evaluate_freelancer(job_title, job_desc, freelancer, projects, deadline="4 weeks")
    r2 = evaluate_freelancer(job_title, job_desc, freelancer, projects, deadline="4 weeks")

    assert r1["final_score"] == r2["final_score"]
    assert round(r1["final_score"]) == round(r2["final_score"])
    assert r1["best_project"]["title"] == "Enterprise Knowledge RAG Engine with Supabase pgvector"
    assert r1["best_project"]["score"] >= 70.0


def test_split_job_requirements_keeps_bullets_intact():
    desc = (
        "Intro sentence about our company.\n"
        "Responsibilities:\n"
        "- Implement authentication and user management\n"
        "- Build FastAPI endpoints and PostgreSQL schemas\n"
    )
    reqs = split_job_requirements(desc)
    assert reqs == [
        "Implement authentication and user management",
        "Build FastAPI endpoints and PostgreSQL schemas",
    ]


def test_clean_project_title_and_extract_tech_skills():
    assert _clean_project_title("RAG Engine Copy title") == "RAG Engine"
    skills = extract_tech_skills("Need FastAPI, React.js, OpenAI, and Supabase pgvector.")
    assert "FastAPI" in skills
    assert "React" in skills
    assert "OpenAI" in skills
    assert "Supabase" in skills
    assert "pgvector" in skills
