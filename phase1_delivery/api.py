import os
import sys
from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from typing import List, Dict, Any, Optional
from dotenv import load_dotenv
from datetime import datetime
import logging
from pydantic import BaseModel

sys.path.append(os.path.join(os.path.dirname(__file__), 'src'))
from src.db_runs import get_db
from src.pipeline import Phase1Pipeline
from src.instantly_client import InstantlyClient

import warnings
warnings.filterwarnings("ignore", category=FutureWarning, module="google")

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# ── Silence noisy third-party loggers ──
for _noisy in ("httpx", "httpcore", "googleapiclient", "googleapiclient.discovery_cache",
               "google.auth", "urllib3", "openai", "hpack", "uvicorn.access"):
    logging.getLogger(_noisy).setLevel(logging.WARNING)

load_dotenv(os.path.join(os.path.dirname(__file__), 'config', '.env'))

app = FastAPI(
    title="YouTuber Discovery API",
    description="Simple API for YouTuber contact discovery"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

discovery_runs = {}

class DiscoveryRequest(BaseModel):
    query: str
    max_results: int = 100
    use_expansion: bool = False
    campaign_id: Optional[str] = None  # Optional Instantly campaign ID

class PushToInstantlyRequest(BaseModel):
    campaign_id: Optional[str] = None

@app.get("/api/stats")
async def get_stats():
    try:
        db = get_db()
        
        channels_result = db.table("run_channels").select("id", count="exact").execute()
        total_youtubers = channels_result.count if channels_result.count else 0
        
        scrapes_result = db.table("run_scrapes").select("id", count="exact").neq("owner_email", None).execute()
        total_contacts = scrapes_result.count if scrapes_result.count else 0
        
        youtube_result = db.table("run_scrapes").select("id", count="exact").eq("scrape_source", "youtube_description").neq("owner_email", None).execute()
        youtube_count = youtube_result.count if youtube_result.count else 0
        
        website_result = db.table("run_scrapes").select("id", count="exact").eq("scrape_source", "website_scrape").neq("owner_email", None).execute()
        website_count = website_result.count if website_result.count else 0
        
        return {
            "total_youtubers": total_youtubers,
            "total_contacts": total_contacts,
            "youtube_emails": youtube_count,
            "website_emails": website_count,
            "success_rate": round((total_contacts / total_youtubers * 100), 1) if total_youtubers > 0 else 0
        }
    except Exception as e:
        logger.error(f"Stats error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/youtubers")
async def get_youtubers(limit: int = 10000, offset: int = 0):
    try:
        db = get_db()
        
        channels = db.table("run_channels")\
            .select("*")\
            .order("discovered_at", desc=True)\
            .range(offset, offset + limit - 1)\
            .execute()
        
        if not channels.data:
            return []
        
        seen_channels = {}
        for ch in channels.data:
            channel_id = ch['channel_id']
            if channel_id not in seen_channels:
                seen_channels[channel_id] = ch
        
        unique_channels = list(seen_channels.values())
        channel_ids = [ch['channel_id'] for ch in unique_channels]
        
        scrapes = db.table("run_scrapes")\
            .select("*")\
            .in_("channel_id", channel_ids)\
            .execute()
        
        scrapes_map = {}
        if scrapes.data:
            for scrape in scrapes.data:
                if scrape['channel_id'] not in scrapes_map:
                    scrapes_map[scrape['channel_id']] = scrape
        
        result = []
        for channel in unique_channels:
            scrape = scrapes_map.get(channel['channel_id'], {})
            
            result.append({
                "channel_id": channel['channel_id'],
                "channel_title": channel['channel_title'],
                "channel_url": channel['custom_url'] or f"https://youtube.com/channel/{channel['channel_id']}",
                "subscribers": channel.get('subscriber_count', 0),
                "website_url": channel.get('website_url'),
                "youtube_email": channel.get('youtube_email'),
                "scraped_email": scrape.get('owner_email'),
                "first_name": scrape.get('owner_first_name') or channel.get('youtube_first_name'),
                "phone": scrape.get('owner_phone'),
                "business_name": scrape.get('business_name'),
                "email_source": scrape.get('email_source'),
                "discovered_at": channel.get('discovered_at'),
                "has_contact": bool(channel.get('youtube_email') or scrape.get('owner_email'))
            })
        
        return result
        
    except Exception as e:
        logger.error(f"Get youtubers error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/export/csv")
async def export_csv():
    try:
        from fastapi.responses import StreamingResponse
        import io
        import csv
        
        db = get_db()
        
        scrapes = db.table("run_scrapes")\
            .select("*, run_channels!inner(channel_title, custom_url, channel_id, subscriber_count)")\
            .neq("owner_email", None)\
            .execute()
        
        if not scrapes.data:
            raise HTTPException(status_code=404, detail="No contacts found")
        
        output = io.StringIO()
        writer = csv.DictWriter(output, fieldnames=[
            'Channel Title', 'Email', 'First Name', 'Phone', 
            'Business Name', 'Channel URL', 'Website', 'Subscribers', 'Source'
        ])
        writer.writeheader()
        
        for scrape in scrapes.data:
            channel = scrape.get('run_channels', {})
            writer.writerow({
                'Channel Title': channel.get('channel_title', ''),
                'Email': scrape.get('owner_email', ''),
                'First Name': scrape.get('owner_first_name', ''),
                'Phone': scrape.get('owner_phone', ''),
                'Business Name': scrape.get('business_name', ''),
                'Channel URL': channel.get('custom_url') or f"https://youtube.com/channel/{channel.get('channel_id', '')}",
                'Website': scrape.get('website_url', ''),
                'Subscribers': channel.get('subscriber_count', 0),
                'Source': scrape.get('scrape_source', 'unknown')
            })
        
        output.seek(0)
        
        return StreamingResponse(
            iter([output.getvalue()]),
            media_type='text/csv',
            headers={
                'Content-Disposition': f'attachment; filename=youtubers_contacts_{datetime.now().strftime("%Y%m%d_%H%M%S")}.csv'
            }
        )
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Export error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

async def run_discovery_task(run_id: str, query: str, max_results: int, use_expansion: bool = False, campaign_id: Optional[str] = None):
    try:
        config = {
            'youtube_api_key': os.getenv('YOUTUBE_API_KEY'),
            'sambanova_api_key': os.getenv('SAMBANOVA_API_KEY'),
            'llm_model': os.getenv('LLM_MODEL', 'Meta-Llama-3.1-8B-Instruct'),
            'llm_base_url': 'https://api.sambanova.ai/v1',
            'llm_temperature': 0.2,
            'scraper_url': os.getenv('MR_SCRAPPY_URL'),
            'scraper_key': os.getenv('MR_SCRAPPY_API_KEY'),
            'supabase_url': os.getenv('SUPABASE_URL'),
            'supabase_key': os.getenv('SUPABASE_KEY'),
            'campaign_name': 'Dashboard_Run',
            'instantly_api_key': os.getenv('INSTANTLY_API_KEY'),
            'instantly_campaign_id': campaign_id or os.getenv('INSTANTLY_CAMPAIGN_ID')
        }
        
        # Ensure entry exists as dict before updating
        if run_id not in discovery_runs or not isinstance(discovery_runs[run_id], dict):
            discovery_runs[run_id] = {
                'run_id': run_id,
                'query': query,
                'max_results': max_results,
                'use_expansion': use_expansion,
                'status': 'queued',
                'message': 'Starting...',
                'started_at': datetime.now().isoformat(),
                'channels_found': 0,
                'contacts_found': 0
            }
        
        discovery_runs[run_id]['status'] = 'running'
        discovery_runs[run_id]['message'] = 'Processing channels...'
        discovery_runs[run_id]['use_expansion'] = use_expansion
        
        total_requested = min(max_results, 200)
        
        pipeline = Phase1Pipeline(config)
        pipeline.run_id = run_id
        pipeline.db_run_id = run_id
        
        try:
            db = get_db()
            db.table("runs").insert({
                "id": run_id,
                "niche": query,
                "max_channels": total_requested,
                "status": "running",
                "started_at": datetime.now().isoformat()
            }).execute()
        except Exception as e:
            logger.error(f"Error creating run record: {e}")
        
        result = await pipeline.run(query, total_requested, use_expansion)
        
        discovery_runs[run_id]['channels_found'] = result['stats']['discovered']
        discovery_runs[run_id]['contacts_found'] = result['stats']['exported']
        
        discovery_runs[run_id]['status'] = 'completed'
        discovery_runs[run_id]['message'] = f'Completed! Found {discovery_runs[run_id]["contacts_found"]} contacts from {discovery_runs[run_id]["channels_found"]} channels'
        discovery_runs[run_id]['completed_at'] = datetime.now().isoformat()
        
    except Exception as e:
        logger.error(f"Discovery error: {str(e)}")
        discovery_runs[run_id]['status'] = 'failed'
        discovery_runs[run_id]['message'] = f'Error: {str(e)}'

@app.post("/api/discovery/start")
async def start_discovery(request: DiscoveryRequest, background_tasks: BackgroundTasks):
    try:
        run_id = f"run_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        
        discovery_runs[run_id] = {
            'run_id': run_id,
            'query': request.query,
            'max_results': request.max_results,
            'use_expansion': request.use_expansion,
            'status': 'queued',
            'message': 'Starting discovery...',
            'started_at': datetime.now().isoformat(),
            'channels_found': 0,
            'contacts_found': 0
        }, request.campaign_id
        
        background_tasks.add_task(run_discovery_task, run_id, request.query, request.max_results, request.use_expansion)
        
        return {
            'success': True,
            'run_id': run_id,
            'message': 'Discovery started'
        }
    except Exception as e:
        logger.error(f"Start discovery error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/discovery/status/{run_id}")
async def get_discovery_status(run_id: str):
    if run_id not in discovery_runs:
        raise HTTPException(status_code=404, detail="Run not found")
    
    return discovery_runs[run_id]

@app.get("/api/discovery/active")
async def get_active_runs():
    # Filter out corrupted entries and only return valid dicts
    active = {k: v for k, v in discovery_runs.items() 
              if isinstance(v, dict) and v.get('status') in ['queued', 'running']}
    return list(active.values())

@app.get("/api/instantly/campaigns")
async def get_instantly_campaigns():
    """Get list of Instantly.ai campaigns"""
    try:
        api_key = os.getenv('INSTANTLY_API_KEY')
        if not api_key:
            return {
                'success': False,
                'error': 'Instantly API key not configured',
                'campaigns': []
            }
        
        instantly = InstantlyClient(api_key)
        campaigns = instantly.get_campaigns()
        
        if campaigns is None:
            return {
                'success': False,
                'error': 'Failed to fetch campaigns',
                'campaigns': []
            }
        
        # Format for dropdown
        formatted = [
            {
                'id': c.get('id'),
                'name': c.get('name'),
                'status': c.get('status', 'active')
            }
            for c in campaigns
        ]
        
        return {
            'success': True,
            'campaigns': formatted
        }
    except Exception as e:
        logger.error(f"Instantly campaigns error: {str(e)}")
        return {
            'success': False,
            'error': str(e),
            'campaigns': []
        }

@app.post("/api/instantly/push")
async def push_leads_to_instantly(request: PushToInstantlyRequest):
    """Push all DB contacts (with emails) to an Instantly.ai campaign"""
    try:
        api_key = os.getenv('INSTANTLY_API_KEY')
        if not api_key:
            raise HTTPException(status_code=400, detail='Instantly API key not configured')

        campaign_id = request.campaign_id or os.getenv('INSTANTLY_CAMPAIGN_ID')
        if not campaign_id:
            raise HTTPException(status_code=400, detail='No campaign ID provided and INSTANTLY_CAMPAIGN_ID not set in .env')

        db = get_db()

        # Pull all channels + scrape data that have an email
        channels = db.table("run_channels").select("*").execute()
        scrapes = db.table("run_scrapes").select("*").neq("owner_email", None).execute()

        # Build a map of channel_id -> scrape
        scrapes_map = {}
        if scrapes.data:
            for s in scrapes.data:
                scrapes_map[s['channel_id']] = s

        # Build a map of channel_id -> channel (for youtube_email leads)
        channels_map = {}
        if channels.data:
            for ch in channels.data:
                cid = ch['channel_id']
                if cid not in channels_map:
                    channels_map[cid] = ch

        # Deduplicate leads by email
        seen_emails = set()
        leads = []

        # 1) Leads from scrapes (website scrape emails)
        for s in (scrapes.data or []):
            email = s.get('owner_email')
            if not email or email.lower() in seen_emails:
                continue
            seen_emails.add(email.lower())
            ch = channels_map.get(s['channel_id'], {})
            leads.append({
                'email': email,
                'first_name': s.get('owner_first_name') or ch.get('youtube_first_name') or '',
                'last_name': s.get('owner_last_name', ''),
                'company_name': s.get('business_name') or ch.get('channel_title', ''),
                'phone': s.get('owner_phone', ''),
                'website': ch.get('website_url') or s.get('website_url', ''),
                'channel_url': ch.get('custom_url') or f"https://youtube.com/channel/{ch.get('channel_id', '')}",
                'subscriber_count': ch.get('subscriber_count', 0),
            })

        # 2) Leads from YouTube description emails (not already captured by scrapes)
        for cid, ch in channels_map.items():
            yt_email = ch.get('youtube_email')
            if not yt_email or yt_email.lower() in seen_emails:
                continue
            seen_emails.add(yt_email.lower())
            leads.append({
                'email': yt_email,
                'first_name': ch.get('youtube_first_name', ''),
                'last_name': '',
                'company_name': ch.get('channel_title', ''),
                'phone': '',
                'website': ch.get('website_url', ''),
                'channel_url': ch.get('custom_url') or f"https://youtube.com/channel/{ch.get('channel_id', '')}",
                'subscriber_count': ch.get('subscriber_count', 0),
            })

        if not leads:
            return {
                'success': True,
                'message': 'No contacts with emails found in database',
                'pushed': 0,
                'total_in_db': 0
            }

        # Push in batches of 1000 (Instantly v2 limit)
        instantly = InstantlyClient(api_key)
        total_pushed = 0
        batch_size = 1000
        errors = []

        for i in range(0, len(leads), batch_size):
            batch = leads[i:i + batch_size]
            result = instantly.add_leads_to_campaign(campaign_id, batch)
            if result.get('success'):
                total_pushed += result.get('submitted_count', result.get('count', 0))
            else:
                errors.append(result.get('error', 'Unknown error'))

        return {
            'success': len(errors) == 0,
            'message': f'Pushed {total_pushed} leads to Instantly' + (f' ({len(errors)} batch errors)' if errors else ''),
            'pushed': total_pushed,
            'total_in_db': len(leads),
            'errors': errors if errors else None
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Push to Instantly error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/projections")
async def get_weekly_projections():
    """Calculate realistic weekly projections for influencer discovery"""
    try:
        db = get_db()
        
        # YouTube API quota limits
        DAILY_QUOTA = 10000
        SEARCH_COST = 100  # per search query
        DETAILS_COST = 1   # per channel
        WORK_DAYS_PER_WEEK = 5
        
        # Calculate actual success rate from database
        channels_result = db.table("run_channels").select("id", count="exact").execute()
        total_channels = channels_result.count if channels_result.count else 0
        
        scrapes_result = db.table("run_scrapes").select("id", count="exact").neq("owner_email", None).execute()
        total_emails = scrapes_result.count if scrapes_result.count else 0
        
        # Calculate success rate (default to 15% if no data)
        success_rate = (total_emails / total_channels * 100) if total_channels > 0 else 15.0
        
        # Calculate daily capacity
        # For 100 channels: search (100 units) + details (100 units) = 200 units per search
        cost_per_search_100_channels = SEARCH_COST + (100 * DETAILS_COST)  # 200 units
        searches_per_day = DAILY_QUOTA // cost_per_search_100_channels  # 50 searches/day
        channels_per_day = searches_per_day * 100  # 5000 channels/day
        emails_per_day = int(channels_per_day * (success_rate / 100))
        
        # Weekly projections
        channels_per_week = channels_per_day * WORK_DAYS_PER_WEEK
        emails_per_week = emails_per_day * WORK_DAYS_PER_WEEK
        
        # Monthly projections (4 weeks)
        emails_per_month = emails_per_week * 4
        
        return {
            'success': True,
            'daily': {
                'max_searches': searches_per_day,
                'max_channels': channels_per_day,
                'expected_emails': emails_per_day
            },
            'weekly': {
                'max_channels': channels_per_week,
                'expected_emails': emails_per_week
            },
            'monthly': {
                'expected_emails': emails_per_month
            },
            'metrics': {
                'current_success_rate': round(success_rate, 1),
                'total_channels_discovered': total_channels,
                'total_emails_found': total_emails,
                'quota_limit': DAILY_QUOTA,
                'work_days_per_week': WORK_DAYS_PER_WEEK
            },
            'notes': {
                'finite_limit': 'No - YouTube constantly has new channels being created',
                'optimization': f'With {success_rate:.1f}% success rate, focus on high-quality niches',
                'scaling': 'Can run multiple searches in parallel to maximize daily quota usage'
            }
        }
    except Exception as e:
        logger.error(f"Projections error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/progress")
async def get_progress():
    """Get current progress vs goals (daily, weekly, monthly)"""
    try:
        db = get_db()
        from datetime import datetime, timedelta
        
        now = datetime.now()
        today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
        week_start = today_start - timedelta(days=today_start.weekday())  # Monday
        month_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        
        # Fixed Goals
        DAILY_GOAL = 200  # emails per day
        WEEKLY_GOAL = 1000  # emails per week
        MONTHLY_GOAL = 4000  # emails per month
        
        # Today's progress
        today_emails = db.table("run_scrapes")\
            .select("id", count="exact")\
            .neq("owner_email", None)\
            .gte("scraped_at", today_start.isoformat())\
            .execute()
        today_count = today_emails.count if today_emails.count else 0
        
        # This week's progress
        week_emails = db.table("run_scrapes")\
            .select("id", count="exact")\
            .neq("owner_email", None)\
            .gte("scraped_at", week_start.isoformat())\
            .execute()
        week_count = week_emails.count if week_emails.count else 0
        
        # This month's progress
        month_emails = db.table("run_scrapes")\
            .select("id", count="exact")\
            .neq("owner_email", None)\
            .gte("scraped_at", month_start.isoformat())\
            .execute()
        month_count = month_emails.count if month_emails.count else 0
        
        # Calculate percentages
        daily_percentage = (today_count / DAILY_GOAL * 100) if DAILY_GOAL > 0 else 0
        weekly_percentage = (week_count / WEEKLY_GOAL * 100) if WEEKLY_GOAL > 0 else 0
        monthly_percentage = (month_count / MONTHLY_GOAL * 100) if MONTHLY_GOAL > 0 else 0
        
        # Status determination
        def get_status(percentage):
            if percentage >= 100:
                return 'completed'
            elif percentage >= 75:
                return 'on_track'
            elif percentage >= 50:
                return 'behind'
            else:
                return 'critical'
        
        return {
            'success': True,
            'daily': {
                'goal': DAILY_GOAL,
                'actual': today_count,
                'remaining': max(0, DAILY_GOAL - today_count),
                'percentage': round(daily_percentage, 1),
                'status': get_status(daily_percentage)
            },
            'weekly': {
                'goal': WEEKLY_GOAL,
                'actual': week_count,
                'remaining': max(0, WEEKLY_GOAL - week_count),
                'percentage': round(weekly_percentage, 1),
                'status': get_status(weekly_percentage)
            },
            'monthly': {
                'goal': MONTHLY_GOAL,
                'actual': month_count,
                'remaining': max(0, MONTHLY_GOAL - month_count),
                'percentage': round(monthly_percentage, 1),
                'status': get_status(monthly_percentage)
            },
            'period_info': {
                'today': today_start.strftime('%Y-%m-%d'),
                'week_start': week_start.strftime('%Y-%m-%d'),
                'month_start': month_start.strftime('%Y-%m-%d')
            }
        }
    except Exception as e:
        logger.error(f"Progress error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/health")
async def health_check():
    return {
        "status": "healthy",
        "timestamp": str(datetime.now()),
        "version": "2.0-discovery",
        "endpoints": ["stats", "youtubers", "export", "discovery", "projections"]
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "api:app",
        host="0.0.0.0",
        port=int(os.getenv("PORT", "8000")),
        reload=True
    )
