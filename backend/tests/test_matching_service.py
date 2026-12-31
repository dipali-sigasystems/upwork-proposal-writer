import asyncio
from types import SimpleNamespace
from uuid import uuid4

import pytest

from app.services import matching_service as matching_service_module
from app.services.matching_service import MatchingService


class FakeResult:
    def __init__(self, rows):
        self.rows = rows

    def scalars(self):
        return self

    def unique(self):
        return self

    def all(self):
        return self.rows


class FakeDatabase:
    async def execute(self, statement):
        return FakeResult([self.profile])


@pytest.mark.parametrize(
    "projects",
    [
        [],
        [SimpleNamespace(id=uuid4(), title="Portfolio project")],
    ],
)
def test_match_profiles_evaluates_only_the_profile_projects(
    monkeypatch,
    projects,
):
    async def run():
        job = SimpleNamespace(
            id=uuid4(),
            embedding=[1.0, 0.0],
        )
        profile = SimpleNamespace(
            id=uuid4(),
            embedding=[1.0, 0.0],
            projects=projects,
        )
        db = FakeDatabase()
        db.profile = profile
        service = MatchingService(db)
        evaluated_projects = []

        async def get_job(job_id):
            return job

        def evaluate_freelancer(*, job, profile, projects):
            evaluated_projects.extend(projects)
            return {"suitability_score": 80}

        async def save_matches(*, job_id, matches):
            return []

        monkeypatch.setattr(service, "_get_job", get_job)
        monkeypatch.setattr(
            matching_service_module,
            "evaluate_freelancer",
            evaluate_freelancer,
        )
        monkeypatch.setattr(
            service.repository,
            "replace_profile_matches",
            save_matches,
        )

        matches = await service.match_profiles(
            job_id=job.id,
            top_k=1,
        )

        assert len(matches) == 1
        assert evaluated_projects == projects

    asyncio.run(run())
