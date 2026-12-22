
from app.services.evaluation import evaluate_freelancer


profile = {
    "id": "test-profile-001",
    "title": "Python FastAPI Backend Developer",
    "overview": (
        "Experienced backend developer specializing in "
        "Python, FastAPI, PostgreSQL, REST APIs and database design."
    ),
    "hourly_rate": 25,
    "skills": [
        "Python",
        "FastAPI",
        "PostgreSQL",
        "SQLAlchemy",
        "REST API",
        "Docker",
    ],
}

job = {
    "id": "test-job-001",
    "title": "Python Backend Developer",
    "description": (
        "We need a Python developer with FastAPI experience. "
        "The developer should build REST APIs, work with "
        "PostgreSQL and SQLAlchemy, and understand Docker."
    ),
    "required_skills": [
        "Python",
        "FastAPI",
        "PostgreSQL",
        "SQLAlchemy",
        "Docker",
    ],
    "budget": "$20-$40 per hour",
    "deadline": "30 days",
}

projects = [
    {
        "id": "project-001",
        "title": "Backend API Development",
        "role": "Backend Developer",
        "project_description": (
            "Built REST APIs using Python FastAPI, PostgreSQL "
            "and SQLAlchemy. Used Docker for deployment."
        ),
        "skills": [
            "Python",
            "FastAPI",
            "PostgreSQL",
            "SQLAlchemy",
            "Docker",
        ],
    }
]


if __name__ == "__main__":
    result = evaluate_freelancer(
        profile=profile,
        job=job,
        projects=projects,
    )

    print("\n========== EVALUATION RESULT ==========")

    print("Suitability:", result["suitability_score"])
    print("Recommendation:", result["recommendation"])

    print("\nComponent Scores:")
    for name, score in result["component_scores"].items():
        print(f"{name}: {score}")

    print("\nBest Project:")
    print(result["best_project"])

    print("\nExperience:")
    print(result["experience_evaluation"])

    print("\nBudget:")
    print(result["budget_evaluation"])

    print("\nTimeline:")
    print(result["timeline_evaluation"])


    from app.services.evaluation import assess_evaluation_confidence

confidence = assess_evaluation_confidence(result)

print("\n========== PROPOSAL CONFIDENCE ==========")
print(confidence)

print("\n========== PROPOSAL CONFIDENCE ==========")
print(confidence)
