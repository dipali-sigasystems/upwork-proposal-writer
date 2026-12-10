"""
Seed high-impact portfolio case studies with measurable metrics into Supabase pgvector.
"""
from app.services import supabase_service, embedding_service
from app.schemas.portfolio import PortfolioProjectCreate

profiles = supabase_service.list_profiles()
print(f"Found {len(profiles)} profiles in Supabase.")

profile_map = {p.name: p.id for p in profiles}

sample_projects = [
    # ── Pooja K. (AI Automation & n8n / Make) ──────────────────────────────
    {
        "freelancer": "Pooja K.",
        "title": "B2B Lead Enrichment & Automated Outreach Pipeline",
        "client_industry": "SaaS / Lead Generation",
        "problem_statement": "The sales development team was manually copying prospect data from LinkedIn and Webhooks into HubSpot, taking 20+ hours each week with frequent duplicate entries.",
        "solution_delivered": "Architected an automated multi-step n8n webhook pipeline integrating OpenAI for data normalization, Clearbit for company enrichment, and HubSpot API with token-bucket rate limiting.",
        "tech_stack": ["n8n", "Make.com", "Python", "OpenAI", "HubSpot API", "PostgreSQL"],
        "measurable_outcome": "Saved 20 hours/week, eliminated manual data entry, processed 12,000+ monthly leads with zero dropped records.",
        "live_url": "https://github.com/example/n8n-lead-enrichment"
    },
    {
        "freelancer": "Pooja K.",
        "title": "Property Management Invoice & Email Automation System",
        "client_industry": "Real Estate / Property Management",
        "problem_statement": "Property manager received over 150 tenant maintenance requests and contractor invoices per week via email, leading to delays and missed tenant updates.",
        "solution_delivered": "Built a Make.com + Python workflow using optical character recognition (OCR) and GPT-4 to parse incoming contractor invoice attachments, auto-classify urgency, and trigger instant tenant notifications.",
        "tech_stack": ["Make.com", "Python", "FastAPI", "OpenAI", "SendGrid"],
        "measurable_outcome": "Cut maintenance response times by 75% and automated invoice parsing for 600+ monthly tenant tickets.",
        "live_url": "https://github.com/example/property-automation"
    },

    # ── Alex Chen (Senior AI & Full-Stack Python / FastAPI / pgvector) ──────
    {
        "freelancer": "Alex Chen",
        "title": "Enterprise Knowledge RAG Engine with Supabase pgvector",
        "client_industry": "LegalTech / AI Knowledge Base",
        "problem_statement": "Law firm with over 2 million legal documents needed sub-second semantic retrieval and accurate document synthesis without hallucination.",
        "solution_delivered": "Designed end-to-end vector search application utilizing Supabase pgvector, FastAPI, LangChain, and React with hybrid keyword and cosine distance reranking.",
        "tech_stack": ["FastAPI", "Python", "Supabase", "pgvector", "LangChain", "React"],
        "measurable_outcome": "Indexed 2M+ docs with 320ms average query latency and 96% factual retrieval accuracy.",
        "live_url": "https://github.com/example/enterprise-rag"
    },
    {
        "freelancer": "Alex Chen",
        "title": "Autonomous Upwork Lead Qualifier & CRM Matcher",
        "client_industry": "Agency Operations",
        "problem_statement": "Agency spent 3 hours daily manually scanning job boards to find bids matching ideal client profiles.",
        "solution_delivered": "Engineered automated scraper and LLM semantic matcher to score incoming leads against agency ICP in real-time.",
        "tech_stack": ["Python", "FastAPI", "React", "Tailwind CSS", "PostgreSQL"],
        "measurable_outcome": "Increased client response rate by 4x and decreased lead review time by 80%.",
        "live_url": "https://github.com/example/lead-qualifier"
    },

    # ── Elena Rostova (React & Next.js Frontend) ───────────────────────────
    {
        "freelancer": "Elena Rostova",
        "title": "SaaS AI Command Center & Real-time Analytics Dashboard",
        "client_industry": "FinTech / SaaS",
        "problem_statement": "Legacy dashboard had 4-second render times, poor mobile responsiveness, and high user churn during trial onboarding.",
        "solution_delivered": "Re-architected client workspace using Next.js 14, Tailwind CSS, Zustand state management, and optimized Chart.js visualizations.",
        "tech_stack": ["React", "Next.js", "Tailwind CSS", "TypeScript", "Chart.js"],
        "measurable_outcome": "Reduced initial page load time from 4.2s to 0.6s and improved trial-to-paid conversion by 35%.",
        "live_url": "https://github.com/example/analytics-dashboard"
    },

    # ── Marcus Vance (Data Engineering & Scraping) ─────────────────────────
    {
        "freelancer": "Marcus Vance",
        "title": "Real-time Multi-Platform Scraping & ETL Pipeline",
        "client_industry": "E-Commerce / Market Intelligence",
        "problem_statement": "Needed to monitor price fluctuations across 15 competitor e-commerce platforms with strict anti-bot Cloudflare Turnstile protections.",
        "solution_delivered": "Built distributed Playwright + Scrapy pipeline on Docker cluster with automated proxy rotation and PostgreSQL timeseries storage.",
        "tech_stack": ["Python", "Playwright", "Scrapy", "PostgreSQL", "Docker"],
        "measurable_outcome": "Aggregating 500k+ daily price changes with 99.4% scraping success rate.",
        "live_url": "https://github.com/example/scraper-pipeline"
    }
]

# Check existing
existing = supabase_service.list_portfolio_projects()
existing_titles = {p.get("title") for p in existing}

for proj in sample_projects:
    title = proj["title"]
    if title in existing_titles:
        print(f"Skipping already seeded: {title}")
        continue

    fname = proj["freelancer"]
    pid = profile_map.get(fname)
    if not pid:
        # Fallback to first available profile
        pid = profiles[0].id if profiles else None

    if not pid:
        print(f"No profile ID found for {fname}")
        continue

    text_to_embed = embedding_service.build_project_text(
        title=proj["title"],
        problem_statement=proj["problem_statement"],
        solution_delivered=proj["solution_delivered"],
        measurable_outcome=proj["measurable_outcome"],
        tech_stack=proj["tech_stack"],
        client_industry=proj["client_industry"]
    )
    embedding = embedding_service.generate_embedding(text_to_embed)

    created = supabase_service.create_portfolio_project({
        "profile_id": pid,
        "title": proj["title"],
        "client_industry": proj["client_industry"],
        "problem_statement": proj["problem_statement"],
        "solution_delivered": proj["solution_delivered"],
        "tech_stack": proj["tech_stack"],
        "measurable_outcome": proj["measurable_outcome"],
        "live_url": proj["live_url"]
    }, embedding)

    print(f"  ✓ Seeded case study for {fname}: '{title}' ({proj['measurable_outcome']})")

print("Seeding complete!")

