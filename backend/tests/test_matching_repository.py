import asyncio
from uuid import uuid4

from app.repositories.matching_repository import MatchingRepository


class FakeResult:
    def scalars(self):
        return self

    def unique(self):
        return self

    def all(self):
        return []


class FakeDatabase:
    async def execute(self, statement):
        self.statement = statement
        return FakeResult()


def test_get_job_matches_eager_loads_profile_project_matches():
    async def run():
        db = FakeDatabase()
        repository = MatchingRepository(db)

        await repository.get_job_matches(job_id=uuid4())

        loader_paths = [
            option.path
            for option in db.statement._with_options
        ]
        assert any(
            any(
                getattr(path_item, "key", None)
                == "profile_project_matches"
                for path_item in loader_path
            )
            for loader_path in loader_paths
        )

    asyncio.run(run())
