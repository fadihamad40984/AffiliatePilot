import logging
from typing import List, Dict, Optional
from datetime import datetime
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from .url_extractor import extract_website_url
from .email_extractor import extract_email_and_name
import re

logger = logging.getLogger(__name__)

class YouTubeDiscovery:
    def __init__(self, api_key: str):
        self.youtube = build('youtube', 'v3', developerKey=api_key)
        self.quota_used = 0
        self.DAILY_QUOTA = 10000
        
    def search_channels(self, query: str, max_results: int = 50) -> List[str]:
        channel_ids = []
        next_page_token = None
        page_num = 0
        
        logger.info(f"🔍 Starting search for '{query}' - Target: {max_results} channels")
        
        while len(channel_ids) < max_results:
            page_num += 1
            
            if self.quota_used + 100 > self.DAILY_QUOTA:
                logger.warning("Daily quota limit approaching for search.")
                break
                
            try:
                remaining = max_results - len(channel_ids)
                limit = min(remaining, 50)
                
                logger.info(f"📄 Fetching page {page_num} - Requesting {limit} results (have {len(channel_ids)} so far)")
                
                request = self.youtube.search().list(
                    part="id",
                    q=query,
                    type="channel",
                    maxResults=limit,
                    pageToken=next_page_token
                )
                response = request.execute()
                self.quota_used += 100
                
                items = response.get("items", [])
                logger.info(f"✅ Page {page_num} returned {len(items)} channels")
                
                for item in items:
                    channel_ids.append(item["id"]["channelId"])
                    
                next_page_token = response.get("nextPageToken")
                if not next_page_token:
                    logger.warning(f"⚠️ No next page token - YouTube has no more results after page {page_num}")
                    break
                    
            except HttpError as e:
                logger.error(f"YouTube API Search Error: {e}")
                break
        
        logger.info(f"🎯 Search complete: Found {len(channel_ids)} total channels")
        return channel_ids

    def get_channel_details(self, channel_ids: List[str]) -> List[Dict]:
        results = []
        chunks = [channel_ids[i:i + 50] for i in range(0, len(channel_ids), 50)]
        
        for chunk in chunks:
            if self.quota_used + 1 > self.DAILY_QUOTA:
                logger.warning("Daily quota limit reached for details.")
                break
                
            try:
                request = self.youtube.channels().list(
                    part="snippet,contentDetails,statistics,brandingSettings",
                    id=",".join(chunk)
                )
                response = request.execute()
                self.quota_used += 1
                
                for item in response.get("items", []):
                    data = self._parse_channel_data(item)
                    results.append(data)
                    
            except HttpError as e:
                logger.error(f"YouTube API Details Error: {e}")
                
        return results

    def _parse_channel_data(self, item: Dict) -> Dict:
        snippet = item.get("snippet", {})
        stats = item.get("statistics", {})
        
        channel_id = item.get("id")
        title = snippet.get("title")
        description = snippet.get("description")
        custom_url = snippet.get("customUrl")
        
        website_url = extract_website_url(description, custom_url)
        youtube_email, youtube_first_name = extract_email_and_name(description or '')
        
        return {
            "channel_id": channel_id,
            "channel_title": title,
            "channel_description": description,
            "custom_url": custom_url,
            "subscriber_count": int(stats.get("subscriberCount", 0)),
            "video_count": int(stats.get("videoCount", 0)),
            "view_count": int(stats.get("viewCount", 0)),
            "published_at": snippet.get("publishedAt"),
            "thumbnail_url": snippet.get("thumbnails", {}).get("high", {}).get("url"),
            "country": snippet.get("country"),
            "website_url": website_url,
            "youtube_email": youtube_email,
            "youtube_first_name": youtube_first_name,
            "discovered_at": datetime.utcnow().isoformat()
        }
