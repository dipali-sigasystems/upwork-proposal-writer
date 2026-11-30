"""
Supabase PostgreSQL & Vector Storage Service.

Manages profile records and vector similarity matching using Supabase with pgvector.
Maintains a file-backed in-memory fallback for offline development and testing.
The file cache is shared across all uvicorn worker processes so data persists
even when Supabase is not yet configured.
"""

import logging
import uuid
import json
import os
from typing import List, Dict, Any, Optional
from datetime import datetime
from app.database import get_supabase
from app.models import ProfileCreate, ProfileUpdate, ProfileResponse
from app.services.embedding_service import calculate_cosine_similarity

logger = logging.getLogger(__name__)

# ── File-backed local cache (shared across all uvicorn worker processes) ──────
_CACHE_FILE = os.path.join(os.path.dirname(__file__), "..", "..", "local_profiles_cache.json")
_CACHE_FILE = os.path.normpath(_CACHE_FILE)

_PORTFOLIO_CACHE_FILE = os.path.join(os.path.dirname(__file__), "..", "..", "local_portfolio_cache.json")
_PORTFOLIO_CACHE_FILE = os.path.normpath(_PORTFOLIO_CACHE_FILE)

_local_profiles_cache: Dict[str, Dict[str, Any]] = {}
_local_portfolio_cache: Dict[str, Dict[str, Any]] = {}
_supabase_connected: bool = False


def is_supabase_live() -> bool:
    """Returns True if the last Supabase remote call succeeded without auth/connection error."""
    return _supabase_connected


def _load_cache_from_disk() -> None:
    """Load profiles from JSON file into the in-memory dict on startup."""
    global _local_profiles_cache
    try:
        if os.path.exists(_CACHE_FILE):
            with open(_CACHE_FILE, "r", encoding="utf-8") as f:
                _local_profiles_cache = json.load(f)
            logger.info(f"Local cache loaded: {len(_local_profiles_cache)} profiles from {_CACHE_FILE}")
    except Exception as e:
        logger.warning(f"Could not load local cache from disk: {e}")
        _local_profiles_cache = {}


def _save_cache_to_disk() -> None:
    """Persist the in-memory cache to disk so all workers can read it."""
    try:
        with open(_CACHE_FILE, "w", encoding="utf-8") as f:
            json.dump(_local_profiles_cache, f, default=str, indent=2)
    except Exception as e:
        logger.warning(f"Could not save local cache to disk: {e}")


def _load_portfolio_cache_from_disk() -> None:
    """Load portfolio projects from JSON file into in-memory dict on startup."""
    global _local_portfolio_cache
    try:
        if os.path.exists(_PORTFOLIO_CACHE_FILE):
            with open(_PORTFOLIO_CACHE_FILE, "r", encoding="utf-8") as f:
                _local_portfolio_cache = json.load(f)
            logger.info(f"Local portfolio cache loaded: {len(_local_portfolio_cache)} projects from {_PORTFOLIO_CACHE_FILE}")
    except Exception as e:
        logger.warning(f"Could not load local portfolio cache from disk: {e}")
        _local_portfolio_cache = {}


def _save_portfolio_cache_to_disk() -> None:
    """Persist the in-memory portfolio cache to disk."""
    try:
        with open(_PORTFOLIO_CACHE_FILE, "w", encoding="utf-8") as f:
            json.dump(_local_portfolio_cache, f, default=str, indent=2)
    except Exception as e:
        logger.warning(f"Could not save local portfolio cache to disk: {e}")


# Load on module import (each worker loads the shared files on startup)
_load_cache_from_disk()
_load_portfolio_cache_from_disk()


def _parse_vector(raw_vector: Any) -> Optional[List[float]]:
    """
    Safely converts vector formats (PostgreSQL string, JSON string, or list) into a list of floats.

    Args:
        raw_vector (Any): Raw vector data from Supabase or memory.

    Returns:
        Optional[List[float]]: Parsed list of floats or None if invalid.
    """
    if raw_vector is None:
        return None
    if isinstance(raw_vector, list):
        return [float(x) for x in raw_vector]
    if isinstance(raw_vector, str):
        cleaned = raw_vector.strip()
        try:
            parsed = json.loads(cleaned)
            if isinstance(parsed, list):
                return [float(x) for x in parsed]
        except Exception:
            pass
        # Handle string like '[0.123, -0.456, ...]'
        if cleaned.startswith("[") and cleaned.endswith("]"):
            elements = cleaned[1:-1].split(",")
            return [float(x.strip()) for x in elements if x.strip()]
    return None


def create_profile(profile_in: ProfileCreate, embedding: List[float]) -> ProfileResponse:
    """
    Creates a new freelancer profile and stores its metadata and embedding in Supabase.
    Deduplicates candidates by name: if a profile with the same name already exists,
    updates that record instead of adding a duplicate row.

    Args:
        profile_in (ProfileCreate): Validated profile input data.
        embedding (List[float]): 384-dimensional vector embedding.

    Returns:
        ProfileResponse: Persisted profile object with generated ID and timestamps.
    """
    _load_cache_from_disk()

    # Deduplication guard: check if candidate with this name already exists
    target_name = profile_in.name.strip().lower()
    for pid, pdata in _local_profiles_cache.items():
        if pdata.get("name", "").strip().lower() == target_name:
            # Update the existing profile record with latest attributes and embedding
            update_data = ProfileUpdate(**profile_in.dict())
            updated = update_profile(pid, update_data, embedding)
            if updated:
                return updated

    profile_id = str(uuid.uuid4())
    now_iso = datetime.utcnow().isoformat()

    record: Dict[str, Any] = {
        "id": profile_id,
        "name": profile_in.name,
        "title": profile_in.title,
        "hourly_rate": profile_in.hourly_rate,
        "bio": profile_in.bio,
        "skills": profile_in.skills,
        "experience_summary": profile_in.experience_summary,
        "portfolio_items": profile_in.portfolio_items or [],
        "past_proposals": profile_in.past_proposals or [],
        "location": profile_in.location or "",
        "agency": profile_in.agency or "",
        "job_success_score": profile_in.job_success_score or "",
        "total_earnings": profile_in.total_earnings or "",
        "total_jobs": profile_in.total_jobs or 0,
        "total_hours": profile_in.total_hours or "",
        "availability": profile_in.availability or "",
        "response_time": profile_in.response_time or "",
        "languages": profile_in.languages or [],
        "working_style": profile_in.working_style or [],
        "badges": profile_in.badges or [],
        "education": profile_in.education or [],
        "certifications": profile_in.certifications or [],
        "work_history": profile_in.work_history or [],
        "employment_history": profile_in.employment_history or [],
        "testimonials": profile_in.testimonials or [],
        "embedding": embedding,
        "created_at": now_iso,
        "updated_at": now_iso,
    }

    supabase = get_supabase()
    if supabase is not None:
        try:
            # Columns that exist in the Supabase schema
            # Exclude fields like 'employment_history', 'availability_status', 'specialized_role' if not present in schema
            supabase_safe_record = {
                k: v for k, v in record.items()
                if k not in ["employment_history", "availability_status", "specialized_role"]
            }
            res = supabase.table("profiles").insert(supabase_safe_record).execute()
            if res.data and len(res.data) > 0:
                saved = res.data[0]
                # Merge back full attributes into local cache
                merged = {**record, **saved}
                _local_profiles_cache[profile_id] = merged
                _save_cache_to_disk()
                return ProfileResponse(**{k: v for k, v in merged.items() if k != "embedding"})
        except Exception as e:
            logger.warning(f"Supabase insert failed ({e}). Storing in local cache.")

    # Local file-backed fallback
    _local_profiles_cache[profile_id] = record
    _save_cache_to_disk()
    return ProfileResponse(**{k: v for k, v in record.items() if k != "embedding"})


def list_profiles() -> List[ProfileResponse]:
    """
    Retrieves all registered freelancer profiles, ensuring no duplicate candidates by name.

    Returns:
        List[ProfileResponse]: Deduplicated collection of profile objects.
    """
    global _supabase_connected
    supabase = get_supabase()
    if supabase is not None:
        try:
            res = supabase.table("profiles").select("*").order("created_at", desc=True).execute()
            if res.data is not None:
                _supabase_connected = True
                seen_names = set()
                unique_remote = []
                for item in res.data:
                    n_key = item.get("name", "").strip().lower()
                    if n_key and n_key not in seen_names:
                        seen_names.add(n_key)
                        unique_remote.append(ProfileResponse(**{k: v for k, v in item.items() if k != "embedding"}))
                return unique_remote
        except Exception as e:
            _supabase_connected = False
            logger.warning(f"Supabase profile listing failed ({e}). Falling back to local cache.")

    # Reload from disk so all worker processes see the latest data
    _load_cache_from_disk()
    seen_names = set()
    unique_local = []
    # Sort newest first
    for item in sorted(_local_profiles_cache.values(), key=lambda x: x.get("updated_at", x.get("created_at", "")), reverse=True):
        n_key = item.get("name", "").strip().lower()
        if n_key and n_key not in seen_names:
            seen_names.add(n_key)
            unique_local.append(ProfileResponse(**{k: v for k, v in item.items() if k != "embedding"}))

    return unique_local


def get_profile_by_id(profile_id: str) -> Optional[ProfileResponse]:
    """
    Retrieves a single profile by its unique identifier.

    Args:
        profile_id (str): UUID of the profile.

    Returns:
        Optional[ProfileResponse]: Found profile or None if non-existent.
    """
    supabase = get_supabase()
    if supabase is not None:
        try:
            res = supabase.table("profiles").select("*").eq("id", profile_id).single().execute()
            if res.data:
                return ProfileResponse(**{k: v for k, v in res.data.items() if k != "embedding"})
        except Exception as e:
            logger.warning(f"Supabase fetch by ID failed for {profile_id}: {e}")

    # Reload from disk — another worker process may have written this profile
    _load_cache_from_disk()
    if profile_id in _local_profiles_cache:
        return ProfileResponse(**{k: v for k, v in _local_profiles_cache[profile_id].items() if k != "embedding"})
    return None


def update_profile(
    profile_id: str,
    profile_update: ProfileUpdate,
    embedding: Optional[List[float]] = None
) -> Optional[ProfileResponse]:
    """
    Updates profile fields and optionally recalculates the embedding vector.

    Args:
        profile_id (str): Target profile UUID.
        profile_update (ProfileUpdate): Partial fields to update.
        embedding (Optional[List[float]]): New embedding vector if bio/skills changed.

    Returns:
        Optional[ProfileResponse]: Updated profile object.
    """
    update_data = {k: v for k, v in profile_update.dict(exclude_unset=True).items()}
    if embedding is not None:
        update_data["embedding"] = embedding
    update_data["updated_at"] = datetime.utcnow().isoformat()

    supabase = get_supabase()
    if supabase is not None:
        try:
            supabase_safe_update = {
                k: v for k, v in update_data.items()
                if k not in ["employment_history", "availability_status", "specialized_role"]
            }
            res = supabase.table("profiles").update(supabase_safe_update).eq("id", profile_id).execute()
            if res.data and len(res.data) > 0:
                updated = res.data[0]
                merged = {**_local_profiles_cache.get(profile_id, {}), **update_data, **updated}
                _local_profiles_cache[profile_id] = merged
                _save_cache_to_disk()
                return ProfileResponse(**{k: v for k, v in merged.items() if k != "embedding"})
        except Exception as e:
            logger.warning(f"Supabase update failed for {profile_id}: {e}")

    _load_cache_from_disk()
    if profile_id in _local_profiles_cache:
        _local_profiles_cache[profile_id].update(update_data)
        _save_cache_to_disk()
        return ProfileResponse(**{k: v for k, v in _local_profiles_cache[profile_id].items() if k != "embedding"})
    return None


def delete_profile(profile_id: str) -> bool:
    """
    Deletes a profile by ID from Supabase and the local cache.

    Args:
        profile_id (str): Profile UUID.

    Returns:
        bool: True if deletion succeeded, False otherwise.
    """
    deleted = False
    supabase = get_supabase()
    if supabase is not None:
        try:
            supabase.table("profiles").delete().eq("id", profile_id).execute()
            deleted = True
        except Exception as e:
            logger.warning(f"Supabase delete failed for {profile_id}: {e}")

    _load_cache_from_disk()
    if profile_id in _local_profiles_cache:
        del _local_profiles_cache[profile_id]
        _save_cache_to_disk()
        deleted = True

    return deleted


def search_matching_profiles(
    query_embedding: List[float],
    match_count: int = 5,
    match_threshold: float = 0.0
) -> List[Dict[str, Any]]:
    """
    Performs nearest-neighbor vector similarity matching.
    Attempts Supabase stored procedure `match_profiles` first,
    falling back to Python in-memory cosine similarity calculation.

    Args:
        query_embedding (List[float]): Dense query vector.
        match_count (int): Maximum number of top candidates to return.
        match_threshold (float): Minimum similarity threshold (0.0 to 1.0).

    Returns:
        List[Dict[str, Any]]: Sorted candidate dictionaries with 'similarity' key.
    """
    global _supabase_connected
    supabase = get_supabase()
    if supabase is not None:
        try:
            rpc_res = supabase.rpc("match_profiles", {
                "query_embedding": query_embedding,
                "match_threshold": match_threshold,
                "match_count": match_count
            }).execute()
            if rpc_res.data:
                _supabase_connected = True
                return rpc_res.data
        except Exception as rpc_err:
            logger.info(f"Supabase RPC match_profiles not available ({rpc_err}); calculating client-side.")
            try:
                # Query profiles and compute similarity client-side
                res = supabase.table("profiles").select("*").execute()
                if res.data:
                    _supabase_connected = True
                    scored = []
                    for row in res.data:
                        emb = _parse_vector(row.get("embedding"))
                        if emb:
                            sim = calculate_cosine_similarity(query_embedding, emb)
                            scored.append({**row, "similarity": sim})
                    scored.sort(key=lambda x: x["similarity"], reverse=True)
                    return scored[:match_count]
            except Exception as query_err:
                _supabase_connected = False
                logger.error(f"Supabase client-side search failed: {query_err}")

    # Local file-backed vector search fallback — reload so all workers see fresh data
    _load_cache_from_disk()
    scored = []
    for item in _local_profiles_cache.values():
        emb = _parse_vector(item.get("embedding"))
        if emb:
            sim = calculate_cosine_similarity(query_embedding, emb)
            scored.append({**item, "similarity": sim})

    scored.sort(key=lambda x: x["similarity"], reverse=True)
    return scored[:match_count]


# ── Granular Portfolio Projects & Case-Studies ───────────────────────────────

def create_portfolio_project(project_data: Dict[str, Any], embedding: List[float]) -> Dict[str, Any]:
    """
    Creates a new portfolio project record with 384d vector embedding in Supabase
    and persists to local disk cache for offline resilience.
    """
    global _supabase_connected
    _load_portfolio_cache_from_disk()

    project_id = str(uuid.uuid4())
    now_iso = datetime.utcnow().isoformat()
    record = {
        "id": project_id,
        "profile_id": project_data["profile_id"],
        "title": project_data["title"],
        "role": project_data.get("role", ""),
        "project_description": project_data.get("project_description", ""),
        "skills": project_data.get("skills", []),
        "project_overview": project_data.get("project_overview", ""),
        "related_builds": project_data.get("related_builds", ""),
        "live_url": project_data.get("live_url", ""),
        "embedding": embedding,
        "created_at": now_iso,
        "updated_at": now_iso
    }

    # Always persist to local cache first
    _local_portfolio_cache[project_id] = record
    _save_portfolio_cache_to_disk()

    supabase = get_supabase()
    if supabase is not None:
        try:
            res = supabase.table("portfolio_projects").insert(record).execute()
            if res.data:
                _supabase_connected = True
                return {k: v for k, v in res.data[0].items() if k != "embedding"}
        except Exception as e:
            logger.warning(f"Supabase portfolio insert failed (using local cache): {e}")

    return {k: v for k, v in record.items() if k != "embedding"}


def get_portfolio_project_by_id(project_id: str) -> Optional[Dict[str, Any]]:
    """
    Fetches a single portfolio project by ID, checking Supabase first then local cache.
    """
    global _supabase_connected
    _load_portfolio_cache_from_disk()

    supabase = get_supabase()
    if supabase is not None:
        try:
            res = supabase.table("portfolio_projects").select("*").eq("id", project_id).execute()
            if res.data and len(res.data) > 0:
                _supabase_connected = True
                return {k: v for k, v in res.data[0].items() if k != "embedding"}
        except Exception as e:
            logger.warning(f"Supabase fetch portfolio project {project_id} failed: {e}")

    if project_id in _local_portfolio_cache:
        return {k: v for k, v in _local_portfolio_cache[project_id].items() if k != "embedding"}
    return None


def update_portfolio_project(
    project_id: str,
    update_data: Dict[str, Any],
    new_embedding: Optional[List[float]] = None
) -> Optional[Dict[str, Any]]:
    """
    Updates an existing portfolio project in Supabase and the local cache.
    """
    global _supabase_connected
    _load_portfolio_cache_from_disk()

    existing = _local_portfolio_cache.get(project_id, {})
    now_iso = datetime.utcnow().isoformat()

    # Merge updates
    updated_record = {**existing, **{k: v for k, v in update_data.items() if v is not None}}
    updated_record["id"] = project_id
    updated_record["updated_at"] = now_iso
    if new_embedding is not None:
        updated_record["embedding"] = new_embedding

    allowed_keys = {
        "id", "profile_id", "title", "role", "project_description",
        "skills", "project_overview", "related_builds", "live_url",
        "embedding", "created_at", "updated_at"
    }
    updated_record = {k: v for k, v in updated_record.items() if k in allowed_keys}

    _local_portfolio_cache[project_id] = updated_record
    _save_portfolio_cache_to_disk()

    supabase = get_supabase()
    if supabase is not None:
        try:
            res = supabase.table("portfolio_projects").update(updated_record).eq("id", project_id).execute()
            if res.data and len(res.data) > 0:
                _supabase_connected = True
                return {k: v for k, v in res.data[0].items() if k != "embedding"}
        except Exception as e:
            logger.warning(f"Supabase portfolio update failed (updated in local cache): {e}")

    return {k: v for k, v in updated_record.items() if k != "embedding"}


def list_portfolio_projects(profile_id: Optional[str] = None) -> List[Dict[str, Any]]:
    """
    Lists all portfolio case studies, optionally filtered by freelancer profile_id.
    Falls back to local cache if Supabase is offline or empty.
    """
    global _supabase_connected
    _load_portfolio_cache_from_disk()

    supabase = get_supabase()
    if supabase is not None:
        try:
            query = supabase.table("portfolio_projects").select("*").order("created_at", desc=True)
            if profile_id:
                query = query.eq("profile_id", profile_id)
            res = query.execute()
            if res.data is not None and len(res.data) > 0:
                _supabase_connected = True
                return [{k: v for k, v in row.items() if k != "embedding"} for row in res.data]
        except Exception as e:
            logger.warning(f"Supabase list portfolio projects failed (using local cache): {e}")

    # Fallback to local cache
    results = []
    for item in _local_portfolio_cache.values():
        if not profile_id or item.get("profile_id") == profile_id:
            results.append({k: v for k, v in item.items() if k != "embedding"})

    results.sort(key=lambda x: x.get("created_at", ""), reverse=True)
    return results


def delete_portfolio_project(project_id: str) -> bool:
    """
    Deletes a portfolio project by ID from both Supabase and local cache.
    """
    global _supabase_connected
    _load_portfolio_cache_from_disk()

    deleted = False
    if project_id in _local_portfolio_cache:
        del _local_portfolio_cache[project_id]
        _save_portfolio_cache_to_disk()
        deleted = True

    supabase = get_supabase()
    if supabase is not None:
        try:
            supabase.table("portfolio_projects").delete().eq("id", project_id).execute()
            _supabase_connected = True
            deleted = True
        except Exception as e:
            logger.error(f"Failed to delete portfolio project {project_id} from Supabase: {e}")

    return deleted


def search_matching_portfolio(
    query_embedding: List[float],
    target_profile_id: Optional[str] = None,
    match_count: int = 3
) -> List[Dict[str, Any]]:
    """
    Performs vector similarity search on portfolio case studies using Supabase pgvector.
    Falls back to local cache cosine similarity calculation.
    """
    global _supabase_connected
    _load_portfolio_cache_from_disk()

    supabase = get_supabase()
    if supabase is not None:
        try:
            rpc_res = supabase.rpc("match_portfolio_projects", {
                "query_embedding": query_embedding,
                "target_profile_id": target_profile_id,
                "match_count": match_count
            }).execute()
            if rpc_res.data:
                _supabase_connected = True
                return rpc_res.data
        except Exception as rpc_err:
            logger.info(f"Supabase RPC match_portfolio_projects failed ({rpc_err}); calculating client-side.")
            try:
                query = supabase.table("portfolio_projects").select("*")
                if target_profile_id:
                    query = query.eq("profile_id", target_profile_id)
                res = query.execute()
                if res.data:
                    _supabase_connected = True
                    scored = []
                    for row in res.data:
                        emb = _parse_vector(row.get("embedding"))
                        if emb:
                            sim = calculate_cosine_similarity(query_embedding, emb)
                            scored.append({**row, "similarity": sim})
                    scored.sort(key=lambda x: x["similarity"], reverse=True)
                    return [{k: v for k, v in item.items() if k != "embedding"} for item in scored[:match_count]]
            except Exception as e:
                logger.error(f"Client-side portfolio matching failed: {e}")

    # Fallback to local cache search
    scored_local = []
    for item in _local_portfolio_cache.values():
        if target_profile_id and item.get("profile_id") != target_profile_id:
            continue
        emb = _parse_vector(item.get("embedding"))
        if emb:
            sim = calculate_cosine_similarity(query_embedding, emb)
            scored_local.append({**item, "similarity": round(float(sim), 4)})

    scored_local.sort(key=lambda x: x.get("similarity", 0), reverse=True)
    return [{k: v for k, v in row.items() if k != "embedding"} for row in scored_local[:match_count]]
