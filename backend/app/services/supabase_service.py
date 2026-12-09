
"""
PostgreSQL Profile and Portfolio Storage Service.

Manages freelancer profiles and portfolio projects using SQLAlchemy
and native PostgreSQL with pgvector similarity search.
"""

import logging
from datetime import datetime, timezone
from typing import List, Dict, Any, Optional

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.database import engine, SessionLocal
from app.models.profile import Profile
from app.models.portfolio_project import PortfolioProject
from app.schemas.models import (
    ProfileCreate,
    ProfileUpdate,
    ProfileResponse,
)
from app.services.embedding_service import calculate_cosine_similarity

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------
# Database helpers
# ---------------------------------------------------------------------

def is_database_live() -> bool:
    """Check whether PostgreSQL is reachable."""
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
        return True
    except Exception:
        logger.exception("PostgreSQL connection check failed.")
        return False


def _profile_to_response(profile: Profile) -> ProfileResponse:
    """Convert a SQLAlchemy profile into the existing API response schema."""
    data = {
        column.name: getattr(profile, column.name)
        for column in Profile.__table__.columns
        if column.name != "embedding"
    }
    data["id"] = str(profile.id)
    return ProfileResponse.model_validate(data)


def _profile_to_dict(profile: Profile) -> Dict[str, Any]:
    """Convert a profile into a dictionary for matching results."""
    data = {
        column.name: getattr(profile, column.name)
        for column in Profile.__table__.columns
    }
    data["id"] = str(profile.id)
    return data


def _portfolio_to_dict(
    project: PortfolioProject,
    include_embedding: bool = False,
) -> Dict[str, Any]:
    """Convert a portfolio project into a dictionary."""
    data = {
        column.name: getattr(project, column.name)
        for column in PortfolioProject.__table__.columns
        if include_embedding or column.name != "embedding"
    }

    data["id"] = str(project.id)
    data["profile_id"] = str(project.profile_id)

    return data


def _parse_vector(raw_vector: Any) -> Optional[List[float]]:
    """Convert supported vector formats into a list of floats."""
    if raw_vector is None:
        return None

    if isinstance(raw_vector, list):
        return [float(value) for value in raw_vector]

    if isinstance(raw_vector, str):
        import json

        try:
            parsed = json.loads(raw_vector)
            if isinstance(parsed, list):
                return [float(value) for value in parsed]
        except (ValueError, TypeError):
            return None

    return None


# ---------------------------------------------------------------------
# Profile operations
# ---------------------------------------------------------------------

def create_profile(
    profile_in: ProfileCreate,
    embedding: List[float],
) -> ProfileResponse:
    """
    Create a profile or update an existing profile with the same name.
    """

    db: Session = SessionLocal()

    try:
        target_name = profile_in.name.strip()

        existing = (
            db.query(Profile)
            .filter(Profile.name.ilike(target_name))
            .first()
        )

        profile_data = profile_in.model_dump()

        if existing:
            for key, value in profile_data.items():
                if hasattr(Profile, key):
                    setattr(existing, key, value)

            existing.embedding = embedding
            existing.updated_at = datetime.now(timezone.utc)

            db.commit()
            db.refresh(existing)

            return _profile_to_response(existing)

        new_profile = Profile(
            **profile_data,
            embedding=embedding,
        )

        db.add(new_profile)
        db.commit()
        db.refresh(new_profile)

        return _profile_to_response(new_profile)

    except Exception:
        db.rollback()
        logger.exception("Failed to create profile in PostgreSQL.")
        raise

    finally:
        db.close()


def list_profiles() -> List[ProfileResponse]:
    """Retrieve all profiles, newest first, without duplicate names."""

    db: Session = SessionLocal()

    try:
        profiles = (
            db.query(Profile)
            .order_by(Profile.created_at.desc())
            .all()
        )

        seen_names = set()
        results = []

        for profile in profiles:
            name_key = (profile.name or "").strip().lower()

            if name_key and name_key not in seen_names:
                seen_names.add(name_key)
                results.append(_profile_to_response(profile))

        return results

    finally:
        db.close()


def get_profile_by_id(
    profile_id: str,
) -> Optional[ProfileResponse]:
    """Retrieve a profile using its UUID."""

    db: Session = SessionLocal()

    try:
        profile = db.get(Profile, profile_id)

        if not profile:
            return None

        return _profile_to_response(profile)

    finally:
        db.close()


def update_profile(
    profile_id: str,
    profile_update: ProfileUpdate,
    embedding: Optional[List[float]] = None,
) -> Optional[ProfileResponse]:
    """Update profile fields and optionally update its embedding."""

    db: Session = SessionLocal()

    try:
        profile = db.get(Profile, profile_id)

        if not profile:
            return None

        update_data = profile_update.model_dump(exclude_unset=True)

        for key, value in update_data.items():
            if hasattr(Profile, key):
                setattr(profile, key, value)

        if embedding is not None:
            profile.embedding = embedding

        profile.updated_at = datetime.now(timezone.utc)

        db.commit()
        db.refresh(profile)

        return _profile_to_response(profile)

    except Exception:
        db.rollback()
        logger.exception("Failed to update profile %s.", profile_id)
        raise

    finally:
        db.close()


def delete_profile(profile_id: str) -> bool:
    """Delete a profile by UUID."""

    db: Session = SessionLocal()

    try:
        profile = db.get(Profile, profile_id)

        if not profile:
            return False

        db.delete(profile)
        db.commit()

        return True

    except Exception:
        db.rollback()
        logger.exception("Failed to delete profile %s.", profile_id)
        raise

    finally:
        db.close()


# ---------------------------------------------------------------------
# Profile vector similarity search
# ---------------------------------------------------------------------

def search_matching_profiles(
    query_embedding: List[float],
    match_count: int = 5,
    match_threshold: float = 0.0,
) -> List[Dict[str, Any]]:
    """
    Search profiles using PostgreSQL pgvector cosine distance.

    Similarity = 1 - cosine distance.
    """

    db: Session = SessionLocal()

    try:
        distance = Profile.embedding.cosine_distance(query_embedding)
        similarity = (1 - distance).label("similarity")

        results = (
            db.query(Profile, similarity)
            .filter(Profile.embedding.isnot(None))
            .filter((1 - distance) >= match_threshold)
            .order_by(distance)
            .limit(match_count)
            .all()
        )

        matched_profiles = []

        for profile, score in results:
            profile_data = _profile_to_dict(profile)
            profile_data["similarity"] = float(score)
            matched_profiles.append(profile_data)

        return matched_profiles

    finally:
        db.close()


# ---------------------------------------------------------------------
# Portfolio project operations
# ---------------------------------------------------------------------

def create_portfolio_project(
    project_data: Dict[str, Any],
    embedding: List[float],
) -> Dict[str, Any]:
    """Create a portfolio project in PostgreSQL."""

    db: Session = SessionLocal()

    try:
        profile_id = project_data["profile_id"]

        allowed_fields = {
            "profile_id",
            "title",
            "role",
            "project_description",
            "skills",
            "project_overview",
            "related_builds",
            "client_industry",
            "problem_statement",
            "solution_delivered",
            "tech_stack",
            "measurable_outcome",
            "live_url",
        }

        data = {
            key: value
            for key, value in project_data.items()
            if key in allowed_fields
        }

        data["embedding"] = embedding

        project = PortfolioProject(**data)

        db.add(project)
        db.commit()
        db.refresh(project)

        return _portfolio_to_dict(project)

    except Exception:
        db.rollback()
        logger.exception("Failed to create portfolio project.")
        raise

    finally:
        db.close()


def get_portfolio_project_by_id(
    project_id: str,
) -> Optional[Dict[str, Any]]:
    """Retrieve one portfolio project by UUID."""

    db: Session = SessionLocal()

    try:
        project = db.get(PortfolioProject, project_id)

        if not project:
            return None

        return _portfolio_to_dict(project)

    finally:
        db.close()


def update_portfolio_project(
    project_id: str,
    update_data: Dict[str, Any],
    new_embedding: Optional[List[float]] = None,
) -> Optional[Dict[str, Any]]:
    """Update an existing portfolio project."""

    db: Session = SessionLocal()

    try:
        project = db.get(PortfolioProject, project_id)

        if not project:
            return None

        allowed_fields = {
            "title",
            "role",
            "project_description",
            "skills",
            "project_overview",
            "related_builds",
            "client_industry",
            "problem_statement",
            "solution_delivered",
            "tech_stack",
            "measurable_outcome",
            "live_url",
        }

        for key, value in update_data.items():
            if key in allowed_fields and value is not None:
                setattr(project, key, value)

        if new_embedding is not None:
            project.embedding = new_embedding

        project.updated_at = datetime.now(timezone.utc)

        db.commit()
        db.refresh(project)

        return _portfolio_to_dict(project)

    except Exception:
        db.rollback()
        logger.exception(
            "Failed to update portfolio project %s.",
            project_id,
        )
        raise

    finally:
        db.close()


def list_portfolio_projects(
    profile_id: Optional[str] = None,
) -> List[Dict[str, Any]]:
    """List portfolio projects, optionally filtered by profile UUID."""

    db: Session = SessionLocal()

    try:
        query = db.query(PortfolioProject)

        if profile_id:
            query = query.filter(
                PortfolioProject.profile_id == profile_id
            )

        projects = (
            query
            .order_by(PortfolioProject.created_at.desc())
            .all()
        )

        return [
            _portfolio_to_dict(project)
            for project in projects
        ]

    finally:
        db.close()


def delete_portfolio_project(project_id: str) -> bool:
    """Delete a portfolio project by UUID."""

    db: Session = SessionLocal()

    try:
        project = db.get(PortfolioProject, project_id)

        if not project:
            return False

        db.delete(project)
        db.commit()

        return True

    except Exception:
        db.rollback()
        logger.exception(
            "Failed to delete portfolio project %s.",
            project_id,
        )
        raise

    finally:
        db.close()


# ---------------------------------------------------------------------
# Portfolio vector similarity search
# ---------------------------------------------------------------------

def search_matching_portfolio(
    query_embedding: List[float],
    target_profile_id: Optional[str] = None,
    match_count: int = 3,
) -> List[Dict[str, Any]]:
    """
    Search portfolio projects using PostgreSQL pgvector cosine distance.
    """

    db: Session = SessionLocal()

    try:
        distance = PortfolioProject.embedding.cosine_distance(
            query_embedding
        )

        query = (
            db.query(PortfolioProject, distance.label("similarity"))
            .filter(PortfolioProject.embedding.isnot(None))
        )

        if target_profile_id:
            query = query.filter(
                PortfolioProject.profile_id == target_profile_id
            )

        results = (
            query
            .order_by(distance)
            .limit(match_count)
            .all()
        )

        matched_projects = []

        for project, distance_score in results:
            project_data = _portfolio_to_dict(project)
            project_data["similarity"] = round(
                float(1 - distance_score), 4
            )
            matched_projects.append(project_data)

        return matched_projects

    finally:
        db.close()
