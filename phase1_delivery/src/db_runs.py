import os
from typing import Optional, Dict, Any, List
from supabase import create_client, Client
from dotenv import load_dotenv
from datetime import datetime, timezone

env_path = os.path.join(os.path.dirname(__file__), '..', 'config', '.env')
load_dotenv(env_path)

class Database:
    _instance: Optional[Client] = None
    
    @classmethod
    def get_client(cls) -> Client:
        if cls._instance is None:
            url = os.getenv("SUPABASE_URL")
            key = os.getenv("SUPABASE_KEY")
            
            if not url or not key:
                raise ValueError("SUPABASE_URL and SUPABASE_KEY must be set in environment")
            
            cls._instance = create_client(url, key)
        
        return cls._instance
    
    @classmethod
    def close(cls):
        cls._instance = None

def get_db() -> Client:
    return Database.get_client()

def create_run(user_id: str, niche: str, max_channels: int = 50) -> Optional[Dict[str, Any]]:
    db = get_db()
    data = {
        "user_id": user_id,
        "niche": niche,
        "max_channels": max_channels,
        "status": "pending",
        "total_channels_found": 0,
        "total_channels_scraped": 0,
        "total_contacts": 0,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    try:
        result = db.table("runs").insert(data).execute()
        return result.data[0] if result.data else None
    except Exception as e:

        return None

def update_run(run_id: str, updates: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    db = get_db()
    try:
        result = db.table("runs").update(updates).eq("id", run_id).execute()
        return result.data[0] if result.data else None
    except Exception as e:

        return None

def get_run_by_id(run_id: str) -> Optional[Dict[str, Any]]:
    db = get_db()
    try:
        result = db.table("runs").select("*").eq("id", run_id).execute()
        return result.data[0] if result.data else None
    except Exception as e:
        return None

def get_runs_by_user(user_id: str, limit: int = 50) -> List[Dict[str, Any]]:
    db = get_db()
    try:
        result = db.table("runs").select("*").eq("user_id", user_id).order("created_at", desc=True).limit(limit).execute()
        return result.data if result.data else []
    except Exception as e:
        print(f"Error getting user runs: {e}")
        return []

def get_all_runs(limit: int = 100, offset: int = 0) -> List[Dict[str, Any]]:
    db = get_db()
    try:
        result = db.table("runs").select("*").range(offset, offset + limit - 1).order("created_at", desc=True).execute()
        return result.data if result.data else []
    except Exception as e:
        print(f"Error getting all runs: {e}")
        return []

def create_run_channel(run_id: str, channel_data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    db = get_db()
    data = _build_channel_row(run_id, channel_data)
    try:
        result = db.table("run_channels").insert(data).execute()
        return result.data[0] if result.data else None
    except Exception as e:
        return None


def create_run_channels_batch(run_id: str, channels: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Insert all channels in a single DB call."""
    if not channels:
        return []
    db = get_db()
    rows = [_build_channel_row(run_id, ch) for ch in channels]
    try:
        result = db.table("run_channels").insert(rows).execute()
        return result.data if result.data else []
    except Exception as e:
        return []


def _build_channel_row(run_id: str, channel_data: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "run_id": run_id,
        "channel_id": channel_data.get("channel_id"),
        "channel_title": channel_data.get("channel_title"),
        "subscriber_count": channel_data.get("subscriber_count"),
        "view_count": channel_data.get("view_count"),
        "video_count": channel_data.get("video_count"),
        "website_url": channel_data.get("website_url"),
        "custom_url": channel_data.get("custom_url"),
        "thumbnail_url": channel_data.get("thumbnail_url"),
        "channel_description": channel_data.get("channel_description"),
        "published_at": channel_data.get("published_at"),
        "youtube_email": channel_data.get("youtube_email"),
        "youtube_first_name": channel_data.get("youtube_first_name"),
        "discovered_at": datetime.now(timezone.utc).isoformat(),
    }

def get_run_channels(run_id: str, limit: int = 500) -> List[Dict[str, Any]]:
    db = get_db()
    try:
        result = db.table("run_channels").select("*").eq("run_id", run_id).order("discovered_at", desc=True).limit(limit).execute()
        return result.data if result.data else []
    except Exception as e:
        return []

def create_run_scrape(run_id: str, channel_id: str, scrape_data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    db = get_db()
    data = {
        "run_id": run_id,
        "channel_id": channel_id,
        "website_url": scrape_data.get("website_url"),
        "owner_first_name": scrape_data.get("owner_first_name"),
        "owner_last_name": scrape_data.get("owner_last_name"),
        "owner_email": scrape_data.get("owner_email"),
        "owner_phone": scrape_data.get("owner_phone"),
        "scraped_text": scrape_data.get("scraped_text"),
        "scrape_status": scrape_data.get("scrape_status", "success"),
        "scrape_error": scrape_data.get("scrape_error"),
        "scrape_source": scrape_data.get("scrape_source", "website_scrape"),
        "business_name": scrape_data.get("business_name"),
        "scraped_at": datetime.now(timezone.utc).isoformat(),
    }
    try:
        result = db.table("run_scrapes").insert(data).execute()
        return result.data[0] if result.data else None
    except Exception as e:

        return None

def get_run_scrapes(run_id: str, limit: int = 500) -> List[Dict[str, Any]]:
    db = get_db()
    try:
        result = db.table("run_scrapes").select("*").eq("run_id", run_id).order("scraped_at", desc=True).limit(limit).execute()
        return result.data if result.data else []
    except Exception as e:
        return []

def get_run_scrapes_with_contact(run_id: str) -> List[Dict[str, Any]]:
    db = get_db()
    try:
        result = db.table("run_scrapes").select("*").eq("run_id", run_id).neq("owner_email", None).order("scraped_at", desc=True).execute()
        return result.data if result.data else []
    except Exception as e:

        return []
