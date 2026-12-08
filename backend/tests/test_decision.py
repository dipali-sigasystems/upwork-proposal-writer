"""
Tests for decision_service.py assess() — 3 canonical scenarios:

  1. STRONG MATCH  -> Score >=80, decision="Send", confidence="High"
  2. PARTIAL MATCH -> Score 50-79, decision="Send with Modifications", confidence="Medium"
  3. POOR MATCH    -> Score <50, decision="Do Not Send", confidence="Low"
"""
import pytest
from app.services.decision_service import assess


# ── Shared fixtures ───────────────────────────────────────────────────────────

STRONG_CASE_STUDY = {
    "skills": ["Python", "FastAPI", "LangChain", "Supabase", "React"],
    "outcome_metrics": ["saved $2.2M/year", "4x response rate", "100k records/day"],
}

PARTIAL_CASE_STUDY = {
    "skills": ["Python", "FastAPI", "PostgreSQL"],
    "outcome_metrics": [],
}

POOR_CASE_STUDY = {
    "skills": ["Photoshop", "Canva", "Illustrator"],
    "outcome_metrics": [],
}


# ═════════════════════════════════════════════════════════════════════════════
# 1. STRONG MATCH
# ═════════════════════════════════════════════════════════════════════════════

class TestStrongMatch:
    """All skills match, all requirements covered, proposal has metrics, rate within budget."""

    def _result(self):
        return assess(
            job_skills=["Python", "FastAPI", "LangChain", "Supabase"],
            job_requirements=[
                "Build a RAG pipeline with FastAPI",
                "Integrate LangChain for LLM orchestration",
                "Use Supabase pgvector for vector storage",
                "Deploy on Python-based microservices",
            ],
            case_study=STRONG_CASE_STUDY,
            proposal_text=(
                "I built an enterprise RAG system that processes 100k records/day and "
                "saved $2.2M/year in operational costs using FastAPI, LangChain, and Supabase. "
                "I can deliver the same architecture for your project within 2 weeks."
            ),
            freelancer_rate=65.0,
            client_budget=80.0,
        )

    def test_decision_is_send(self):
        r = self._result()
        assert r["decision"] == "Send", f"Got {r['decision']} (score={r['fit_score']})"

    def test_confidence_is_high(self):
        assert self._result()["confidence_level"] == "High"

    def test_fit_score_at_least_80(self):
        score = self._result()["fit_score"]
        assert score >= 80.0, f"Expected >=80, got {score}"

    def test_no_concerns(self):
        r = self._result()
        assert r["concerns"] == [], f"Unexpected concerns: {r['concerns']}"

    def test_has_reasons(self):
        assert len(self._result()["reasons"]) >= 1


# ═════════════════════════════════════════════════════════════════════════════
# 2. PARTIAL MATCH
# ═════════════════════════════════════════════════════════════════════════════

class TestPartialMatch:
    """Some skills missing, some requirements uncovered, no metrics, rate slightly over budget."""

    def _result(self):
        return assess(
            job_skills=["Python", "FastAPI", "Docker", "PostgreSQL"],
            job_requirements=[
                "Build REST APIs with FastAPI",
                "Containerise with Docker",
                "Design and query PostgreSQL schemas",
                "Write unit tests with pytest",
            ],
            case_study=PARTIAL_CASE_STUDY,
            proposal_text=(
                "I am an experienced Python and FastAPI developer who has worked with PostgreSQL. "
                "I can help build your backend solution efficiently."
            ),
            freelancer_rate=70.0,
            client_budget=60.0,
        )

    def test_decision_is_send_with_modifications(self):
        r = self._result()
        assert r["decision"] == "Send with Modifications", (
            f"Got {r['decision']} (score={r['fit_score']})"
        )

    def test_confidence_is_medium(self):
        assert self._result()["confidence_level"] == "Medium"

    def test_fit_score_between_50_and_79(self):
        score = self._result()["fit_score"]
        assert 50.0 <= score < 80.0, f"Expected 50-79, got {score}"

    def test_has_concerns(self):
        assert len(self._result()["concerns"]) >= 1

    def test_modifications_equal_concerns(self):
        r = self._result()
        assert len(r["modifications"]) == len(r["concerns"])

    def test_rate_concern_included(self):
        r = self._result()
        assert any("budget" in c.lower() or "rate" in c.lower() for c in r["concerns"])

    def test_metrics_concern_included(self):
        r = self._result()
        assert any("metric" in c.lower() or "case study" in c.lower() for c in r["concerns"])


# ═════════════════════════════════════════════════════════════════════════════
# 3. POOR MATCH
# ═════════════════════════════════════════════════════════════════════════════

class TestPoorMatch:
    """Completely wrong domain, no skill overlap, rate far over budget."""

    def _result(self):
        return assess(
            job_skills=["Python", "FastAPI", "Kubernetes", "PostgreSQL", "Redis"],
            job_requirements=[
                "Deploy microservices with Kubernetes clusters",
                "Build high-performance REST APIs using FastAPI",
                "Optimize PostgreSQL schemas with indexing",
                "Implement Redis caching layer",
                "Write CI/CD pipelines in GitHub Actions",
            ],
            case_study=POOR_CASE_STUDY,
            proposal_text=(
                "I am a graphic designer with expertise in Photoshop and Canva. "
                "I create beautiful visual content and brand identities."
            ),
            freelancer_rate=120.0,
            client_budget=50.0,
        )

    def test_decision_is_do_not_send(self):
        r = self._result()
        assert r["decision"] == "Do Not Send", f"Got {r['decision']} (score={r['fit_score']})"

    def test_confidence_is_low(self):
        assert self._result()["confidence_level"] == "Low"

    def test_fit_score_below_50(self):
        score = self._result()["fit_score"]
        assert score < 50.0, f"Expected <50, got {score}"

    def test_multiple_concerns(self):
        assert len(self._result()["concerns"]) >= 3

    def test_modifications_equal_concerns(self):
        r = self._result()
        assert len(r["modifications"]) == len(r["concerns"])

    def test_missing_skills_in_concerns(self):
        r = self._result()
        assert any("missing" in c.lower() or "skill" in c.lower() for c in r["concerns"])


# ═════════════════════════════════════════════════════════════════════════════
# Edge cases
# ═════════════════════════════════════════════════════════════════════════════

class TestEdgeCases:

    def test_unknown_budget_no_penalty(self):
        r = assess(
            job_skills=["Python"],
            job_requirements=["Build a Python script"],
            case_study={"skills": ["Python"], "outcome_metrics": ["saved 10 hours"]},
            proposal_text="I saved 10 hours for a client using Python automation.",
            freelancer_rate=200.0,
            client_budget=None,
        )
        assert not any("budget" in c.lower() for c in r["concerns"])

    def test_empty_job_skills_full_skill_score(self):
        r = assess(
            job_skills=[],
            job_requirements=["Any automation experience"],
            case_study={"skills": ["Python"], "outcome_metrics": []},
            proposal_text="Experienced automation developer.",
            freelancer_rate=50.0,
            client_budget=60.0,
        )
        assert r["fit_score"] >= 40.0

    def test_all_keys_present(self):
        r = assess(
            job_skills=["Python"],
            job_requirements=["Python scripting"],
            case_study={"skills": ["Python"], "outcome_metrics": []},
            proposal_text="Python expert.",
            freelancer_rate=None,
            client_budget=None,
        )
        for key in ("confidence_level", "decision", "fit_score", "reasons", "concerns", "modifications"):
            assert key in r
