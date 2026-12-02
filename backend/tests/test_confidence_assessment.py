"""
Tests for assess_proposal_confidence() in evaluation_service.py.
"""
import pytest
from unittest.mock import patch

from app.services.evaluation_service import assess_proposal_confidence


def _base_eval(**overrides) -> dict:
    base = {
        "final_score": 80.0,
        "recommendation": "Proceed",
        "criterion_scores": {
            "budget_compatibility": 90.0,
            "timeline_compatibility": 90.0,
        },
        "best_project": {"title": "RAG Pipeline", "score": 70.0},
        "matched_skills": ["Python", "FastAPI", "LangChain"],
        "missing_skills": [],
        "experience_gaps": [],
        "experience_strengths": ["Built production RAG systems"],
        "override_reasons": [],
        "requirement_matches": [
            {"requirement": "Python", "score": 0.9},
            {"requirement": "FastAPI", "score": 0.85},
        ],
        "has_deadline": False,
        "budget": {},
        "timeline": {},
    }
    base.update(overrides)
    return base


def _base_job(**overrides) -> dict:
    base = {
        "job_title": "AI Developer",
        "job_description": "Build a RAG pipeline with FastAPI.",
        "required_skills": ["Python", "FastAPI"],
        "budget_or_rate": None,
        "deadline": None,
        "screening_questions": [],
    }
    base.update(overrides)
    return base


class TestDecisionSend:
    def test_send_with_perfect_scores(self):
        evaluation = _base_eval(
            final_score=90.0,
            best_project={"title": "Enterprise RAG", "score": 85.0},
            matched_skills=["Python", "FastAPI"],
            missing_skills=[],
            experience_gaps=[],
            experience_strengths=["Built 10 RAG systems"],
            criterion_scores={"budget_compatibility": 95.0, "timeline_compatibility": 95.0},
            override_reasons=[],
        )
        result = assess_proposal_confidence(
            evaluation=evaluation,
            proposal_text="A clean, well-written proposal with no issues.",
            job_input=_base_job(),
        )
        assert result["decision"] == "Send"
        assert result["confidence_level"] == "High"
        assert result["suitability_score"] == 90.0

    def test_send_boundary_score_75(self):
        evaluation = _base_eval(
            final_score=75.0,
            best_project={"title": "LangChain App", "score": 50.0},
            missing_skills=[],
            experience_gaps=[],
            criterion_scores={"budget_compatibility": 70.0, "timeline_compatibility": 70.0},
        )
        result = assess_proposal_confidence(
            evaluation=evaluation,
            proposal_text="Good proposal text here.",
            job_input=_base_job(),
        )
        assert result["confidence_level"] == "High"
        assert result["decision"] == "Send"


class TestDecisionSendWithModifications:
    def test_medium_confidence_mid_score(self):
        evaluation = _base_eval(
            final_score=60.0,
            best_project={"title": "Make.com Pipeline", "score": 45.0},
            missing_skills=[],
            experience_gaps=[],
            criterion_scores={"budget_compatibility": 80.0, "timeline_compatibility": 80.0},
        )
        result = assess_proposal_confidence(
            evaluation=evaluation,
            proposal_text="Decent proposal.",
            job_input=_base_job(),
        )
        assert result["confidence_level"] == "Medium"
        assert result["decision"] == "Send with Modifications"


class TestDecisionDoNotSend:
    def test_do_not_send_low_final_score(self):
        evaluation = _base_eval(
            final_score=40.0,
            best_project={"title": "Weak Match", "score": 20.0},
            criterion_scores={"budget_compatibility": 90.0, "timeline_compatibility": 90.0},
        )
        result = assess_proposal_confidence(
            evaluation=evaluation,
            proposal_text="Some proposal.",
            job_input=_base_job(),
        )
        assert result["confidence_level"] == "Low"
        assert result["decision"] == "Do Not Send"
