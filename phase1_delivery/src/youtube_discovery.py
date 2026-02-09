import logging
from typing import List, Dict, Optional, Set, Callable
from datetime import datetime
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from .utils import extract_website_url, extract_email_and_name
import re

logger = logging.getLogger(__name__)

class YouTubeDiscovery:
    def __init__(self, api_key: str):
        self.youtube = build('youtube', 'v3', developerKey=api_key)
        self.quota_used = 0
        self.DAILY_QUOTA = 10000
        self.seen_emails: Set[str] = set()  # Track emails for deduplication
        
    def search_channels(self, query: str, max_results: int = 50, page_token: Optional[str] = None) -> Dict:
        """Search for channels with pagination support.
        
        Returns:
            Dict with 'channel_ids' (List[str]) and 'nextPageToken' (Optional[str])
        """
        channel_ids = []
        next_page_token = page_token
        page_num = 0
        
        logger.debug(f"🔍 Starting search for '{query}' - Target: {max_results} channels")
        
        while len(channel_ids) < max_results:
            page_num += 1
            
            if self.quota_used + 100 > self.DAILY_QUOTA:
                logger.warning("Daily quota limit approaching for search.")
                break
                
            try:
                remaining = max_results - len(channel_ids)
                limit = min(remaining, 50)
                
                logger.debug(f"📄 Fetching page {page_num} - Requesting {limit} results (have {len(channel_ids)} so far)")
                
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
                logger.debug(f"✅ Page {page_num} returned {len(items)} channels")
                
                for item in items:
                    channel_ids.append(item["id"]["channelId"])
                    
                next_page_token = response.get("nextPageToken")
                if not next_page_token:
                    logger.debug(f"Reached end of results after page {page_num} (Total: {len(channel_ids)})")
                    break
                
                # Check if we got fewer results than requested - might mean we're near the end
                if len(items) < limit:
                    logger.debug(f"Page {page_num} returned {len(items)} of {limit} requested - approaching end of results")
                    
            except HttpError as e:
                logger.error(f"YouTube API Search Error: {e}")
                break
        
        logger.debug(f"🎯 Search complete: Found {len(channel_ids)} total channels (Target was: {max_results})")
        
        if len(channel_ids) < max_results:
            logger.debug(f"YouTube only had {len(channel_ids)} channels available for query '{query}'")
        
        return {
            'channel_ids': channel_ids,
            'nextPageToken': next_page_token
        }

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

    def deduplicate_by_email(self, channels: List[Dict]) -> List[Dict]:
        """Remove duplicate channels based on email address.
        
        Args:
            channels: List of channel data dictionaries
            
        Returns:
            Deduplicated list of channels
        """
        deduplicated = []
        initial_count = len(channels)
        
        for channel in channels:
            email = channel.get('youtube_email')
            
            # Keep channels without email (can't dedupe them)
            if not email:
                deduplicated.append(channel)
                continue
                
            # Skip if we've seen this email before
            if email in self.seen_emails:
                logger.debug(f"Skipping duplicate email: {email}")
                continue
                
            # New email, add to results and tracking
            self.seen_emails.add(email)
            deduplicated.append(channel)
        
        removed_count = initial_count - len(deduplicated)
        if removed_count > 0:
            logger.info(f"🧹 Deduplication: Removed {removed_count} duplicates (kept {len(deduplicated)} unique channels)")
        
        return deduplicated

    def expand_keywords_with_llm(self, keyword: str, llm_function: Callable[[str], List[str]], count: int = 8) -> List[str]:
        """Expand a keyword into similar keywords using an LLM.
        
        Args:
            keyword: The base keyword to expand
            llm_function: A callable that takes a prompt and returns a list of keywords
            count: Number of similar keywords to generate (default: 8)
            
        Returns:
            List of expanded keywords including the original
        """
        logger.info(f"🤖 Expanding keyword '{keyword}' using LLM...")
        
        prompt = f"""Generate {count} similar but distinct search keywords for finding YouTube channels related to: "{keyword}"

The keywords should:
- Be variations that would return DIFFERENT search results
- Target the same general niche or audience
- Use different phrasing, angles, or subcategories
- Be suitable for YouTube channel searches

Return ONLY the keywords as a JSON array, nothing else.
Example: ["keyword1", "keyword2", "keyword3"]"""

        try:
            expanded_keywords = llm_function(prompt)
            
            # Add original keyword if not in results
            if keyword not in expanded_keywords:
                expanded_keywords.insert(0, keyword)
                
            logger.info(f"✨ Expanded to {len(expanded_keywords)} keywords: {expanded_keywords}")
            return expanded_keywords
            
        except Exception as e:
            logger.error(f"LLM keyword expansion failed: {e}")
            logger.warning(f"Falling back to original keyword only")
            return [keyword]

    def search_with_keyword_expansion(
        self, 
        keyword: str, 
        results_per_keyword: int = 200,
        llm_function: Optional[Callable[[str], List[str]]] = None,
        expansion_count: int = 8
    ) -> List[Dict]:
        """Search using keyword expansion strategy for better quality and coverage.
        
        Args:
            keyword: Base keyword to search for
            results_per_keyword: Number of results to fetch per keyword (default: 200)
            llm_function: Optional LLM function for keyword expansion
            expansion_count: Number of similar keywords to generate (default: 8)
            
        Returns:
            Deduplicated list of channel data
        """
        # Expand keywords if LLM function provided
        if llm_function:
            keywords = self.expand_keywords_with_llm(keyword, llm_function, expansion_count)
        else:
            keywords = [keyword]
            logger.warning("No LLM function provided, using single keyword search")
        
        all_channels = []
        
        for idx, kw in enumerate(keywords, 1):
            logger.info(f"🔍 [{idx}/{len(keywords)}] Searching for: '{kw}'")
            
            # Search for channels
            search_result = self.search_channels(kw, max_results=results_per_keyword)
            channel_ids = search_result['channel_ids']
            
            if not channel_ids:
                logger.warning(f"No channels found for '{kw}'")
                continue
            
            # Get details for these channels
            logger.info(f"📊 Fetching details for {len(channel_ids)} channels...")
            channels = self.get_channel_details(channel_ids)
            all_channels.extend(channels)
            
            logger.info(f"✅ Collected {len(channels)} channels for '{kw}' (Total so far: {len(all_channels)})")
        
        # Deduplicate by email
        logger.info(f"\n🧹 Deduplicating {len(all_channels)} total channels...")
        unique_channels = self.deduplicate_by_email(all_channels)
        
        logger.info(f"\n🎯 Final Results: {len(unique_channels)} unique channels from {len(keywords)} keywords")
        return unique_channels

    def _parse_channel_data(self, item: Dict) -> Dict:
        snippet = item.get("snippet", {})
        stats = item.get("statistics", {})
        branding = item.get("brandingSettings", {}).get("channel", {})
        
        channel_id = item.get("id")
        title = snippet.get("title")
        # Get description from snippet (YouTube API returns full description here)
        description = snippet.get("description", "")
        custom_url = snippet.get("customUrl")
        
        website_url = extract_website_url(description, custom_url)
        youtube_email, youtube_first_name = extract_email_and_name(description or '')
        
        # If no email in description, check brandingSettings (About page)
        if not youtube_email:
            about_text = branding.get('description', '') or ''
            if about_text:
                youtube_email, youtube_first_name = extract_email_and_name(about_text)
        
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
