from uuid import uuid4

from app.models.enums import MatchType
from app.schemas.matching import MatchingResponse


def test_matching_response_accepts_structured_requirement_evidence():
    matched = {
        "requirement": "Build a Python backend",
        "similarity": 0.68,
        "matched_experience": "Python Backend Developer",
    }
    response = MatchingResponse(
        id=uuid4(),
        job_id=uuid4(),
        match_type=MatchType.PROFILE,
        profile_id=uuid4(),
        project_id=None,
        score=88.5,
        rank=1,
        score_breakdown={},
        explanation=None,
        matched_requirements=[matched],
        missing_requirements=[],
        feedback=None,
    )

    assert response.matched_requirements == [matched]
