import os
import sys
from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from typing import List, Dict, Any
from dotenv import load_dotenv
from datetime import datetime
import logging
import asyncio
from pydantic import BaseModel

sys.path.append(os.path.join(os.path.dirname(__file__), 'src'))
from src.db_runs import get_db
from src.pipeline import Phase1Pipeline

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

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

async def run_discovery_task(run_id: str, query: str, max_results: int):
    try:
        config = {
            'youtube_api_key': os.getenv('YOUTUBE_API_KEY'),
            'scraper_url': os.getenv('MR_SCRAPPY_URL'),
            'scraper_key': os.getenv('MR_SCRAPPY_API_KEY'),
            'supabase_url': os.getenv('SUPABASE_URL'),
            'supabase_key': os.getenv('SUPABASE_KEY'),
            'campaign_name': 'Dashboard_Run'
        }
        
        discovery_runs[run_id]['status'] = 'running'
        discovery_runs[run_id]['message'] = 'Processing channels...'
        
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
        
        result = await pipeline.run(query, total_requested)
        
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
            'status': 'queued',
            'message': 'Starting discovery...',
            'started_at': datetime.now().isoformat(),
            'channels_found': 0,
            'contacts_found': 0
        }
        
        background_tasks.add_task(run_discovery_task, run_id, request.query, request.max_results)
        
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
    active = {k: v for k, v in discovery_runs.items() if v['status'] in ['queued', 'running']}
    return list(active.values())

@app.get("/api/health")
async def health_check():
    return {
        "status": "healthy",
        "timestamp": str(datetime.now()),
        "version": "2.0-discovery",
        "endpoints": ["stats", "youtubers", "export", "discovery"]
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "api:app",
        host="0.0.0.0",
        port=int(os.getenv("PORT", "8000")),
        reload=True
    )
