"""
Tests for follow-up message generation (heuristic / offline path).

Run from backend/ with:
    python -m pytest tests/test_followup.py -v
"""
import sys
import os

# ---------------------------------------------------------------------------
# Path setup – handled by conftest.py, but kept as safety belt
# ---------------------------------------------------------------------------
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from app.services.followup_service import generate_heuristic_followups
from app.schemas.profile import ProfileBase


from app.schemas.followup import FollowUpGenerateRequest
# ---------------------------------------------------------------------------
# Shared test fixtures – constructed to satisfy all required ProfileBase fields
# ---------------------------------------------------------------------------

def _make_profile(
    id_="test-001",
    name="Arun Sharma",
    title="AI & Python Developer",
    bio="Experienced Python developer specialising in AI and automation.",
    skills=None,
    past_proposals=None,
    portfolio_items=None,
    hourly_rate=45.0,
):
    """Helper: build a minimal but valid ProfileBase."""
    return ProfileBase(
        name=name,
        title=title,
        bio=bio,
        hourly_rate=hourly_rate,
        skills=skills or ["Python", "FastAPI", "LangChain"],
        languages=["English"],
        working_style=[],
        badges=[],
        education=[],
        certifications=[],
        work_history=[],
        employment_history=[],
        testimonials=[],
        portfolio_items=portfolio_items or [],
        past_proposals=past_proposals or [],
    )


AI_PROFILE = _make_profile(
    name="Arun Sharma",
    title="AI & Python Developer",
    bio="5 years building RAG pipelines, FastAPI services, and LangChain chatbots.",
    skills=["Python", "FastAPI", "LangChain", "RAG", "OpenAI"],
    past_proposals=["Built an AI chatbot with RAG and LangChain for a fintech client."],
    portfolio_items=[
        {
            "title": "AI Chatbot for FinTech",
            "description": "RAG-based chatbot using LangChain and FastAPI.",
            "technologies": ["Python", "LangChain", "FastAPI"],
        }
    ],
)

SCRAPING_PROFILE = _make_profile(
    name="Priya Nair",
    title="Web Scraping Specialist",
    bio="3 years of professional web scraping using Scrapy, Selenium, and Playwright.",
    skills=["Python", "Selenium", "BeautifulSoup", "Scrapy", "n8n"],
    past_proposals=["Scraped 50k+ product records for an e-commerce client using Scrapy."],
    portfolio_items=[
        {
            "title": "E-commerce Scraper",
            "description": "Scraped product data from 10 sites using Scrapy and BeautifulSoup.",
            "technologies": ["Python", "Scrapy", "BeautifulSoup"],
        }
    ],
    hourly_rate=30.0,
)


# ---------------------------------------------------------------------------
# Helper: generate both messages and return the list
# ---------------------------------------------------------------------------

def _gen(
    profile,
    job_title,
    job_description,
    original_proposal,
    client_name="",
    communication_history="",
    has_client_reply=False,
):
    req = FollowUpGenerateRequest(
        profile_id=profile.name,  # doesn't matter — service uses passed profile object
        job_title=job_title,
        job_description=job_description,
        original_proposal=original_proposal,
        client_name=client_name,
        communication_history=communication_history,
        has_client_reply=has_client_reply,
    )
    result = generate_heuristic_followups(
        req=req,
        profile=profile,
    )
    return result.messages


# ---------------------------------------------------------------------------
# 1. Structure tests
# ---------------------------------------------------------------------------

class TestFollowUpStructure:
    """The response must always contain exactly 2 messages."""

    def test_returns_exactly_two_messages(self):
        msgs = _gen(AI_PROFILE, "AI Chatbot Developer", "Build a RAG chatbot", "My proposal text")
        assert len(msgs) == 2

    def test_timing_types_present(self):
        msgs = _gen(AI_PROFILE, "AI Chatbot Developer", "Build a RAG chatbot", "My proposal text")
        types = {m.timing_type for m in msgs}
        assert "48_hour" in types
        assert "5_day" in types

    def test_all_required_fields_present(self):
        msgs = _gen(AI_PROFILE, "AI Chatbot Developer", "Build a RAG chatbot", "My proposal text")
        for msg in msgs:
            assert msg.timing_type, "timing_type must not be empty"
            assert msg.timing_label, "timing_label must not be empty"
            assert msg.subject_hint, "subject_hint must not be empty"
            assert msg.message, "message must not be empty"
            assert msg.strategy_note, "strategy_note must not be empty"


# ---------------------------------------------------------------------------
# 2. Anti-needy language tests
# ---------------------------------------------------------------------------

NEEDY_PHRASES = [
    "checking in",
    "just checking",
    "did you check",
    "just following up",
    "just wanted to follow",
    "i hope this finds you",
    "i wanted to check",
    "circling back",
    "touching base",
]


class TestAntiNeedyLanguage:
    """Follow-ups must not use weak, needy, or desperate phrases."""

    def test_48h_no_needy_phrases(self):
        msgs = _gen(AI_PROFILE, "AI Chatbot Developer", "Build a RAG chatbot using LangChain", "My proposal")
        msg_48 = next(m for m in msgs if m.timing_type == "48_hour")
        text_lower = msg_48.message.lower()
        for phrase in NEEDY_PHRASES:
            assert phrase not in text_lower, f"Needy phrase found in 48h message: '{phrase}'"

    def test_5day_no_needy_phrases(self):
        msgs = _gen(AI_PROFILE, "AI Chatbot Developer", "Build a RAG chatbot using LangChain", "My proposal")
        msg_5d = next(m for m in msgs if m.timing_type == "5_day")
        text_lower = msg_5d.message.lower()
        for phrase in NEEDY_PHRASES:
            assert phrase not in text_lower, f"Needy phrase found in 5-day message: '{phrase}'"

    def test_scraping_job_no_needy_phrases(self):
        msgs = _gen(SCRAPING_PROFILE, "Web Scraping Expert", "Scrape product data from e-commerce sites", "My proposal")
        for msg in msgs:
            text_lower = msg.message.lower()
            for phrase in NEEDY_PHRASES:
                assert phrase not in text_lower, f"Needy phrase '{phrase}' found in {msg.timing_type} message"


# ---------------------------------------------------------------------------
# 3. Length tests
# ---------------------------------------------------------------------------

class TestMessageLength:
    """Messages should be concise — no more than 120 words each."""

    def _word_count(self, text: str) -> int:
        return len(text.split())

    def test_48h_message_max_120_words(self):
        msgs = _gen(AI_PROFILE, "AI Chatbot Developer", "Build a RAG chatbot using LangChain", "My proposal text here")
        msg_48 = next(m for m in msgs if m.timing_type == "48_hour")
        wc = self._word_count(msg_48.message)
        assert wc <= 120, f"48h message too long: {wc} words (max 120)"

    def test_5day_message_max_120_words(self):
        msgs = _gen(AI_PROFILE, "AI Chatbot Developer", "Build a RAG chatbot using LangChain", "My proposal text here")
        msg_5d = next(m for m in msgs if m.timing_type == "5_day")
        wc = self._word_count(msg_5d.message)
        assert wc <= 120, f"5-day message too long: {wc} words (max 120)"

    def test_messages_not_empty(self):
        msgs = _gen(AI_PROFILE, "AI Chatbot Developer", "Build a RAG chatbot", "My proposal")
        for msg in msgs:
            assert len(msg.message.strip()) > 20, f"{msg.timing_type} message is too short or empty"


# ---------------------------------------------------------------------------
# 4. Job relevance tests
# ---------------------------------------------------------------------------

class TestJobRelevance:
    """Messages should reference the job title or relevant stack keywords."""

    def test_ai_job_references_relevant_tech(self):
        msgs = _gen(
            AI_PROFILE,
            "AI Chatbot Developer",
            "Build a RAG chatbot using Python and LangChain",
            "I am experienced in Python and LangChain.",
        )
        combined = " ".join(m.message.lower() for m in msgs)
        relevant_keywords = ["python", "langchain", "rag", "chatbot", "ai", "fastapi"]
        found = any(kw in combined for kw in relevant_keywords)
        assert found, f"No relevant keywords found in follow-up messages. Combined: {combined[:200]}"

    def test_scraping_job_references_relevant_tech(self):
        msgs = _gen(
            SCRAPING_PROFILE,
            "Web Scraping Expert",
            "Scrape product data from 10 e-commerce websites using Python",
            "I specialize in Scrapy and BeautifulSoup.",
        )
        combined = " ".join(m.message.lower() for m in msgs)
        relevant_keywords = ["python", "scrapy", "scraping", "beautifulsoup", "selenium", "data"]
        found = any(kw in combined for kw in relevant_keywords)
        assert found, f"No scraping keywords found in follow-up messages. Combined: {combined[:200]}"


# ---------------------------------------------------------------------------
# 5. Client name personalization tests
# ---------------------------------------------------------------------------

class TestClientNamePersonalization:
    """When client_name is supplied, it should appear in at least one message."""

    def test_client_name_used_when_provided(self):
        msgs = _gen(
            AI_PROFILE,
            "AI Chatbot Developer",
            "Build a RAG chatbot",
            "My proposal here.",
            client_name="David",
        )
        combined = " ".join(m.message for m in msgs)
        assert "David" in combined, "Client name 'David' not found in any follow-up message"

    def test_no_client_name_uses_generic_greeting(self):
        msgs = _gen(
            AI_PROFILE,
            "AI Chatbot Developer",
            "Build a RAG chatbot",
            "My proposal here.",
            client_name="",
        )
        # Should still produce valid messages without crashing
        assert len(msgs) == 2
        for msg in msgs:
            assert len(msg.message.strip()) > 10


# ---------------------------------------------------------------------------
# 6. Offline / no-API fallback test
# ---------------------------------------------------------------------------

class TestOfflineFallback:
    """generate_heuristic_followups must work with zero LLM tokens set."""

    def test_generates_without_api_tokens(self, monkeypatch):
        import app.services.followup_service as fs
        # Patch settings object so HF_TOKEN appears empty
        monkeypatch.setattr(fs.settings, "HF_TOKEN", "", raising=False)

        req = FollowUpGenerateRequest(
            profile_id="x",
            job_title="Python Automation Developer",
            job_description="Automate workflows with n8n and Python",
            original_proposal="My proposal.",
            client_name="",
        )
        result = generate_heuristic_followups(req=req, profile=AI_PROFILE)
        assert len(result.messages) == 2
        for msg in result.messages:
            assert msg.message.strip()


# ---------------------------------------------------------------------------
# 7. Response metadata / labels
# ---------------------------------------------------------------------------

class TestResponseMetadata:
    """timing_label and subject_hint must be human-readable strings."""

    def test_timing_labels_human_readable(self):
        msgs = _gen(AI_PROFILE, "AI Developer", "Build an AI tool", "My proposal")
        for msg in msgs:
            assert msg.timing_label != msg.timing_type, "timing_label should differ from timing_type"
            assert len(msg.timing_label) > 3

    def test_subject_hints_not_empty(self):
        msgs = _gen(AI_PROFILE, "AI Developer", "Build an AI tool", "My proposal")
        for msg in msgs:
            assert len(msg.subject_hint.strip()) > 5, "subject_hint is too short or empty"

    def test_strategy_notes_not_empty(self):
        msgs = _gen(AI_PROFILE, "AI Developer", "Build an AI tool", "My proposal")
        for msg in msgs:
            assert len(msg.strategy_note.strip()) > 10, "strategy_note is too short or empty"


# ---------------------------------------------------------------------------
# 8. Edge cases
# ---------------------------------------------------------------------------

class TestEdgeCases:
    """The service must handle edge-case inputs gracefully."""

    def test_minimal_job_description(self):
        msgs = _gen(AI_PROFILE, "Developer", "Need help with a project", "Here is my proposal.")
        assert len(msgs) == 2

    def test_long_job_description(self):
        long_desc = "We need an AI developer. " * 50
        msgs = _gen(AI_PROFILE, "AI Developer", long_desc, "My detailed proposal.")
        assert len(msgs) == 2

    def test_special_chars_in_job_title(self):
        msgs = _gen(
            AI_PROFILE,
            "AI & ML Developer (Python/FastAPI)",
            "Build a FastAPI ML service",
            "My proposal.",
        )
        assert len(msgs) == 2
        for msg in msgs:
            assert msg.message.strip()


# ---------------------------------------------------------------------------
# 9. Communication history & client reply adaptation
# ---------------------------------------------------------------------------

class TestCommunicationHistoryAndReplies:
    """Follow-ups must adjust gracefully when client communication exists."""

    def test_reply_flag_adjusts_both_messages(self):
        cold_msgs = _gen(
            AI_PROFILE,
            "AI Chatbot Developer",
            "Build a RAG chatbot using Python and LangChain",
            "My original proposal about RAG pipelines.",
            client_name="Sarah",
            has_client_reply=False,
        )
        reply_msgs = _gen(
            AI_PROFILE,
            "AI Chatbot Developer",
            "Build a RAG chatbot using Python and LangChain",
            "My original proposal about RAG pipelines.",
            client_name="Sarah",
            communication_history="Client: Thanks Arun, can you share timeline and API approach?",
            has_client_reply=True,
        )

        cold_48 = next(m for m in cold_msgs if m.timing_type == "48_hour")
        reply_48 = next(m for m in reply_msgs if m.timing_type == "48_hour")
        reply_5d = next(m for m in reply_msgs if m.timing_type == "5_day")

        assert cold_48.message != reply_48.message
        assert "thanks again" in reply_48.message.lower()
        assert "timeline" in reply_48.message.lower() or "api" in reply_48.message.lower()
        assert "client reply" in reply_48.strategy_note.lower()
        assert "following on from" in reply_5d.message.lower() or "earlier" in reply_5d.message.lower()

    def test_auto_detects_client_reply_from_history(self):
        msgs = _gen(
            AI_PROFILE,
            "AI Chatbot Developer",
            "Build a RAG chatbot with FastAPI",
            "Submitted proposal.",
            communication_history="Client replied: Looks good, checking budget internally.",
            has_client_reply=False,
        )
        msg_48 = next(m for m in msgs if m.timing_type == "48_hour")
        assert "thanks again" in msg_48.message.lower()


# ---------------------------------------------------------------------------
# 10. Non-repetition & typography guardrails
# ---------------------------------------------------------------------------

class TestNonRepetitionAndGuardrails:
    """48h and 5d must differ in wording and avoid repeating original_proposal."""

    def test_48h_and_5d_not_repetitive(self):
        import re
        msgs = _gen(
            AI_PROFILE,
            "AI Chatbot Developer",
            "Build a RAG chatbot using Python and LangChain",
            "I built AI Chatbot for FinTech with hybrid keyword search and FastAPI.",
        )
        m48 = next(m for m in msgs if m.timing_type == "48_hour").message
        m5d = next(m for m in msgs if m.timing_type == "5_day").message

        w48 = set(re.findall(r"[a-z0-9]{4,}", m48.lower()))
        w5d = set(re.findall(r"[a-z0-9]{4,}", m5d.lower()))
        overlap = len(w48 & w5d) / max(len(w48), len(w5d))
        assert overlap < 0.5, f"48h and 5d messages share too much overlap ({overlap:.2f})"
        assert m48.splitlines()[0] != m5d.splitlines()[0]

    def test_does_not_repeat_full_original_proposal(self):
        long_proposal = (
            "Hi! I built AI Chatbot for FinTech using hybrid keyword search and vector reranking. "
            "My 3-step execution plan covers ingestion, chunking, and evaluation benchmarks."
        )
        msgs = _gen(
            AI_PROFILE,
            "AI Chatbot Developer",
            "Build a RAG chatbot using Python and LangChain",
            long_proposal,
        )
        for msg in msgs:
            assert long_proposal not in msg.message
            assert ".." not in msg.message
            assert "  " not in msg.message


# ---------------------------------------------------------------------------
# 11. Router / Endpoint Handler & Schema Validation Tests
# ---------------------------------------------------------------------------

class TestFollowUpApiEndpoint:
    """Validate router handler, schema validation (422 equivalent), and 404 handling."""

    def test_followup_endpoint_success_with_communication_history(self, monkeypatch):
        from backend.app.api.v1.endpoints.proposal import generate_followup
        from app.schemas.profile import ProfileResponse
        import app.services.supabase_service as ss
        import app.services.embedding_service as es
        import app.services.followup_service as fs

        monkeypatch.setattr(fs.settings, "HF_TOKEN", "", raising=False)
        monkeypatch.setattr(es, "generate_embedding", lambda text: [0.0] * 384)
        fake_profile = ProfileResponse(
            id="prof-123",
            name=AI_PROFILE.name,
            title=AI_PROFILE.title,
            bio=AI_PROFILE.bio,
            hourly_rate=AI_PROFILE.hourly_rate,
            skills=AI_PROFILE.skills,
            languages=["English"],
            working_style=[],
            badges=[],
            education=[],
            certifications=[],
            work_history=[],
            employment_history=[],
            testimonials=[],
            portfolio_items=AI_PROFILE.portfolio_items,
            past_proposals=AI_PROFILE.past_proposals,
        )
        monkeypatch.setattr(ss, "get_profile_by_id", lambda pid: fake_profile if pid == "prof-123" else None)
        monkeypatch.setattr(ss, "search_matching_portfolio", lambda **kwargs: [])

        req = FollowUpGenerateRequest(
            profile_id="prof-123",
            job_title="AI RAG Chatbot Engineer",
            job_description="Need a Python FastAPI engineer to build a RAG pipeline.",
            original_proposal="I can build your FastAPI RAG pipeline cleanly.",
            client_name="Alex",
            communication_history="Client: Interested in seeing a timeline.",
            has_client_reply=True,
        )
        resp = generate_followup(req)
        assert resp.freelancer_name == "Arun Sharma"
        assert len(resp.messages) == 2
        assert {m.timing_type for m in resp.messages} == {"48_hour", "5_day"}
        assert "Alex" in resp.messages[0].message

    def test_followup_endpoint_missing_profile_returns_404(self, monkeypatch):
        import pytest
        from fastapi import HTTPException
        from backend.app.api.v1.endpoints.proposal import generate_followup
        import app.services.supabase_service as ss

        monkeypatch.setattr(ss, "get_profile_by_id", lambda pid: None)
        req = FollowUpGenerateRequest(
            profile_id="does-not-exist",
            job_title="AI Developer",
            job_description="Need an AI developer for a Python FastAPI service.",
        )
        with pytest.raises(HTTPException) as exc_info:
            generate_followup(req)
        assert exc_info.value.status_code == 404

    def test_followup_endpoint_invalid_input_raises_validation_error(self):
        import pytest
        from pydantic import ValidationError

        with pytest.raises(ValidationError):
            FollowUpGenerateRequest(
                profile_id="   ",
                job_title="AI",
                job_description="Too short",
            )
