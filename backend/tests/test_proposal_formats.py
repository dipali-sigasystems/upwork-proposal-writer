"""
test_proposal_formats.py — Tests for Day 5: Multiple Proposal Formats & Testing

Validates:
1. All 6 proposal formats generate cleanly:
   - Concise (< 100 words)
   - Problem-Solution (bottleneck diagnosis & 3-step execution plan)
   - Proof-First (measurable metrics lead)
   - Question-Led (diagnostic technical questions)
   - Formal (enterprise milestones, governance, security)
   - Agency Pitch (agency bench backing & delivery guarantee)
2. Cross-domain testing across 3 different job types:
   - AI Automation / Chatbots
   - Data Engineering & Web Scraping
   - Full-Stack React / Next.js
3. Proposal quality, relevance, and formatting:
   - No double periods ('..')
   - No double spaces
   - Non-empty opening hook
   - Screening answers generated when questions provided
   - Proposal assessment & decision card attached
"""

import pytest
from app.schemas.profile import ProfileBase 
from app.schemas.proposal import ProposalGenerateRequest
from app.services.proposal_service import generate_heuristic_proposal


# ── Test Profiles ─────────────────────────────────────────────────────────────

AI_PROFILE = ProfileBase(
    name="Pooja K.",
    title="AI Automation Engineer | n8n & Make",
    hourly_rate=15.0,
    bio="I build scalable AI agents, workflow automation, and custom API solutions using n8n and Make.",
    skills=["n8n", "Make.com", "Python", "FastAPI", "OpenAI"],
    agency="SiGa Systems",
    job_success_score="100% Job Success",
    portfolio_items=[
        {
            "title": "B2B Lead Enrichment Pipeline",
            "description": "Automated webhook pipeline integrating n8n and OpenAI, processing 12,000 monthly leads.",
            "tech_stack": ["n8n", "Python", "OpenAI"],
        }
    ],
)

DATA_PROFILE = ProfileBase(
    name="Marcus Vance",
    title="Python Data Engineer & Web Scraping Specialist",
    hourly_rate=55.0,
    bio="Expert in Python data pipelines, automated web scraping (Playwright, Scrapy), and PostgreSQL.",
    skills=["Python", "Playwright", "Scrapy", "PostgreSQL", "Docker", "ETL Pipelines"],
    agency="SiGa Systems",
    portfolio_items=[
        {
            "title": "Real-time Job Board Ingestion Pipeline",
            "description": "Automated pipeline aggregating 100k+ job listings daily into PostgreSQL with automated deduping.",
            "tech_stack": ["Python", "Playwright", "PostgreSQL", "Docker"],
        }
    ],
)

FRONTEND_PROFILE = ProfileBase(
    name="Elena Rostova",
    title="Full-Stack React & Next.js Frontend Architect",
    hourly_rate=65.0,
    bio="Frontend architect crafting responsive web applications with React, Next.js, and Tailwind CSS.",
    skills=["React", "Next.js", "TypeScript", "Tailwind CSS", "REST APIs"],
    agency="SiGa Systems",
    portfolio_items=[
        {
            "title": "SaaS AI Command Center",
            "description": "Re-architected client workspace using Next.js 14 and Tailwind, reducing load times from 4.2s to 0.6s.",
            "tech_stack": ["React", "Next.js", "Tailwind CSS", "TypeScript"],
        }
    ],
)


# ═════════════════════════════════════════════════════════════════════════════
# 1. TEST ALL 6 PROPOSAL FORMATS
# ═════════════════════════════════════════════════════════════════════════════

class TestSixProposalFormats:
    FORMATS = [
        "concise",
        "problem_solution",
        "proof_first",
        "question_led",
        "formal",
        "agency",
    ]

    @pytest.mark.parametrize("fmt", FORMATS)
    def test_format_generates_successfully(self, fmt):
        req = ProposalGenerateRequest(
            profile_id="test-id",
            job_title="Build n8n and OpenAI Lead Automation",
            job_description="Looking for an automation specialist to build an n8n webhook workflow with OpenAI.",
            proposal_format=fmt,
            budget_or_rate="$30/hr",
        )
        res = generate_heuristic_proposal(req, AI_PROFILE)

        assert res.proposal is not None
        assert len(res.proposal.strip()) > 50
        assert res.proposal_format == fmt
        assert res.hook is not None and len(res.hook) > 10

    def test_concise_format_length(self):
        """Concise format should be punchy and under 120 words."""
        req = ProposalGenerateRequest(
            profile_id="test-id",
            job_title="n8n Automation",
            job_description="Need quick n8n integration with HubSpot.",
            proposal_format="concise",
        )
        res = generate_heuristic_proposal(req, AI_PROFILE)
        word_count = len(res.proposal.split())
        assert word_count <= 120, f"Expected concise format <= 120 words, got {word_count}"

    def test_problem_solution_contains_execution_plan(self):
        """Problem-solution format must include structured numbered steps."""
        req = ProposalGenerateRequest(
            profile_id="test-id",
            job_title="HubSpot Integration Workflow",
            job_description="Automate contact sync between forms and HubSpot CRM.",
            proposal_format="problem_solution",
        )
        res = generate_heuristic_proposal(req, AI_PROFILE)
        assert "1." in res.proposal
        assert "2." in res.proposal
        assert "3." in res.proposal

    def test_proof_first_contains_metric_lead(self):
        """Proof-first format must prioritize past delivered outcomes and roadmaps."""
        req = ProposalGenerateRequest(
            profile_id="test-id",
            job_title="Web Scraper Pipeline",
            job_description="Scrape e-commerce pricing data daily.",
            proposal_format="proof_first",
        )
        res = generate_heuristic_proposal(req, DATA_PROFILE)
        assert ("outcome" in res.proposal.lower() or "deliver" in res.proposal.lower() or "100k" in res.proposal)
        assert "1." in res.proposal  # roadmap

    def test_question_led_contains_diagnostic_questions(self):
        """Question-led format must ask diagnostic technical questions."""
        req = ProposalGenerateRequest(
            profile_id="test-id",
            job_title="Next.js Dashboard Refactor",
            job_description="Refactor slow Next.js admin portal to Tailwind.",
            proposal_format="question_led",
        )
        res = generate_heuristic_proposal(req, FRONTEND_PROFILE)
        assert "?" in res.proposal

    def test_formal_contains_milestones_and_governance(self):
        """Formal format covers enterprise governance and phased delivery."""
        req = ProposalGenerateRequest(
            profile_id="test-id",
            job_title="Enterprise Analytics Portal",
            job_description="High-security corporate analytics interface.",
            proposal_format="formal",
        )
        res = generate_heuristic_proposal(req, FRONTEND_PROFILE)
        assert ("milestone" in res.proposal.lower() or "phase" in res.proposal.lower() or "security" in res.proposal.lower())

    def test_agency_pitch_mentions_team_backing(self):
        """Agency format must emphasize team depth and delivery guarantee."""
        req = ProposalGenerateRequest(
            profile_id="test-id",
            job_title="High-Volume Webhook Router",
            job_description="Mission-critical webhook engine with zero downtime.",
            proposal_format="agency",
        )
        res = generate_heuristic_proposal(req, AI_PROFILE)
        assert ("siga systems" in res.proposal.lower() or "agency" in res.proposal.lower() or "bench" in res.proposal.lower())


# ═════════════════════════════════════════════════════════════════════════════
# 2. CROSS-DOMAIN TESTING ACROSS DIFFERENT JOB TYPES
# ═════════════════════════════════════════════════════════════════════════════

class TestCrossDomainJobTypes:

    def test_ai_automation_job(self):
        """Job Type 1: AI & Workflow Automation"""
        req = ProposalGenerateRequest(
            profile_id="test-ai",
            job_title="Build AI Voice Receptionist & n8n Router",
            job_description="Need an experienced developer to set up Vapi voice agent connecting to n8n webhook.",
            proposal_format="problem_solution",
            budget_or_rate="$40/hr",
        )
        res = generate_heuristic_proposal(req, AI_PROFILE)
        assert "Pooja K." in res.proposal
        assert res.hook != ""
        assert res.confidence_assessment is not None
        assert res.confidence_assessment.decision in ["Send", "Send with Modifications", "Do Not Send"]

    def test_data_engineering_job(self):
        """Job Type 2: Data Engineering & Web Scraping"""
        req = ProposalGenerateRequest(
            profile_id="test-data",
            job_title="Build Playwright Scraper for Real Estate Listings",
            job_description="Need automated Playwright script to scrape property listings into PostgreSQL daily.",
            proposal_format="proof_first",
            budget_or_rate="$60/hr",
        )
        res = generate_heuristic_proposal(req, DATA_PROFILE)
        assert "Marcus Vance" in res.proposal
        assert "Playwright" in res.proposal or "Python" in res.proposal
        assert res.confidence_assessment is not None

    def test_frontend_web_job(self):
        """Job Type 3: Full-Stack React & Next.js"""
        req = ProposalGenerateRequest(
            profile_id="test-frontend",
            job_title="Modern Next.js 14 Dashboard Development",
            job_description="Looking for senior frontend architect to build responsive dashboard with Tailwind CSS.",
            proposal_format="concise",
            budget_or_rate="$70/hr",
        )
        res = generate_heuristic_proposal(req, FRONTEND_PROFILE)
        assert "Elena Rostova" in res.proposal
        assert "React" in res.proposal or "Next.js" in res.proposal
        assert res.confidence_assessment is not None


# ═════════════════════════════════════════════════════════════════════════════
# 3. PROPOSAL QUALITY, RELEVANCE, AND FORMATTING VALIDATION
# ═════════════════════════════════════════════════════════════════════════════

class TestProposalQualityAndFormatting:

    def test_no_trailing_double_periods(self):
        """Proposals must not contain trailing double periods ('..')."""
        req = ProposalGenerateRequest(
            profile_id="test-id",
            job_title="API Automation Workflow",
            job_description="Connect Airtable with Slack and Google Sheets.",
            proposal_format="problem_solution",
        )
        res = generate_heuristic_proposal(req, AI_PROFILE)
        assert ".." not in res.proposal, "Proposal contains trailing double periods ('..')"

    def test_no_double_spaces(self):
        """Proposals must have clean typography without double spaces."""
        req = ProposalGenerateRequest(
            profile_id="test-id",
            job_title="FastAPI Microservice",
            job_description="Build FastAPI endpoints for payment webhooks.",
            proposal_format="concise",
        )
        res = generate_heuristic_proposal(req, AI_PROFILE)
        assert "  " not in res.proposal, "Proposal contains accidental double spaces"

    def test_opening_hook_cleanliness(self):
        """Opening hook must strip 'Looking for' and not read awkwardly."""
        req = ProposalGenerateRequest(
            profile_id="test-id",
            job_title="Looking for n8n Automation Specialist",
            job_description="Automate lead routing.",
            proposal_format="problem_solution",
        )
        res = generate_heuristic_proposal(req, AI_PROFILE)
        assert "build your Looking for" not in res.hook
        assert "post for 'Looking for" not in res.hook

    def test_screening_answers_generation(self):
        """When screening questions are provided, direct answers must be populated."""
        req = ProposalGenerateRequest(
            profile_id="test-id",
            job_title="Python Scraper",
            job_description="Scrape listings.",
            screening_questions=[
                "Do you have experience with Playwright?",
                "Can you share links to previous scraping projects?",
            ],
            proposal_format="problem_solution",
        )
        res = generate_heuristic_proposal(req, DATA_PROFILE)
        assert len(res.screening_answers) == 2
        assert res.screening_answers[0].question == "Do you have experience with Playwright?"
        assert len(res.screening_answers[0].answer) > 10
        assert "Playwright" in res.screening_answers[0].answer or "Python" in res.screening_answers[0].answer
