"""Simple pipeline: Search YouTube -> Scrape -> Push to Instantly"""
import logging
from datetime import datetime
from uuid import uuid4
from typing import List, Dict, Optional
import csv
import os
import json
from openai import OpenAI

from .youtube_discovery import YouTubeDiscovery
from .scraper_client import MrScrappyClient
from .utils import extract_email_and_name
from .db_runs import get_db
from .instantly_client import InstantlyClient

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# ── Silence noisy third-party loggers ──
for _noisy in ("httpx", "httpcore", "googleapiclient", "googleapiclient.discovery_cache",
               "google.auth", "urllib3", "openai", "hpack"):
    logging.getLogger(_noisy).setLevel(logging.WARNING)


class Phase1Pipeline:
    
    def __init__(self, config: dict):
        self.config = config
        self.youtube = YouTubeDiscovery(config['youtube_api_key'])
        self.scraper = MrScrappyClient(config.get('scraper_url', 'https://mrscrappy.onrender.com'), config.get('scraper_key'))
        
        # SambaNova AI for keyword expansion
        sambanova_key = config.get('sambanova_api_key')
        if sambanova_key:
            self.openai_client = OpenAI(
                api_key=sambanova_key,
                base_url=config.get('llm_base_url', 'https://api.sambanova.ai/v1')
            )
        else:
            self.openai_client = None
        
        # Instantly.ai client
        instantly_key = config.get('instantly_api_key')
        self.instantly = InstantlyClient(instantly_key) if instantly_key else None
        
        self.db = get_db()
        self.run_id = str(uuid4())
        self.db_run_id = None
    
    def expand_keyword_with_llm(self, keyword: str, count: int = 8) -> List[str]:
        """Expand single keyword into multiple variations using LLM"""
        if not self.openai_client:
            return [keyword]
        
        prompt = f"""Generate {count} similar but distinct search keywords for finding YouTube channels related to: "{keyword}"

The keywords should:
- Be variations that would return DIFFERENT search results
- Target the same general niche or audience
- Use different phrasing, angles, or subcategories

Return ONLY a JSON array of keywords, nothing else.
Example: ["keyword1", "keyword2", "keyword3"]"""

        try:
            response = self.openai_client.chat.completions.create(
                model=self.config.get('llm_model', 'Meta-Llama-3.1-8B-Instruct'),
                messages=[{"role": "user", "content": prompt}],
                temperature=self.config.get('llm_temperature', 0.2),
                max_tokens=500
            )
            
            content = response.choices[0].message.content.strip()
            keywords = json.loads(content)
            
            if keyword not in keywords:
                keywords.insert(0, keyword)
            
            logger.info(f"✨ Expanded to {len(keywords)} keywords")
            return keywords
            
        except Exception as e:
            logger.error(f"LLM expansion failed: {e}")
            return [keyword]
    
    async def run(self, search_query: str, max_channels: int = 100, use_expansion: bool = False) -> Dict:
        """Main pipeline: search -> scrape -> push to Instantly"""
        
        print(f"🚀 Starting Pipeline - Run ID: {self.run_id}")
        print(f"📝 Query: {search_query} | Target: {max_channels} channels")
        
        # Create run record in DB
        if not self.db_run_id:
            try:
                self.db.table("runs").insert({
                    "id": self.run_id,
                    "niche": search_query,
                    "max_channels": max_channels,
                    "status": "running",
                    "started_at": datetime.now().isoformat()
                }).execute()
                self.db_run_id = self.run_id
            except Exception as e:
                logger.error(f"Error creating run record: {e}")
        
        # Step 1: Discover YouTube channels
        print("\n📺 Step 1: Discovering YouTube channels...")
        if use_expansion:
            channels = await self.discover_channels_with_expansion(search_query, max_channels)
        else:
            channels = await self.discover_channels(search_query, max_channels)
        
        print(f"   ✅ Found {len(channels)} channels")
        
        # Save channels to DB (single batch insert)
        if self.db_run_id:
            from .db_runs import create_run_channels_batch
            try:
                create_run_channels_batch(self.db_run_id, channels)
            except Exception as e:
                logger.error(f"Error saving channels batch: {e}")
        
        if not channels:
            print("No channels found. Exiting.")
            return self._finalize(0, 0)

        # Step 2: Process channels (extract emails from YouTube or scrape websites)
        print("\n🔗 Step 2: Processing Channels...")
        
        contacts = []
        channels_with_youtube_email = 0
        channels_with_website = 0
        
        for index, channel in enumerate(channels, 1):
            channel_id = channel['channel_id']
            channel_title = channel.get('channel_title', 'Unknown')
            youtube_email = channel.get('youtube_email')
            youtube_first_name = channel.get('youtube_first_name')
            website_url = channel.get('website_url')
            
            # Priority 1: Email from YouTube description
            if youtube_email:
                channels_with_youtube_email += 1
                print(f"   [{index}/{len(channels)}] ✅ Email found: {youtube_email}")
                
                self._save_scrape_to_db(channel_id, website_url, youtube_email, youtube_first_name)
                
                contacts.append({
                    'email': youtube_email,
                    'first_name': youtube_first_name,
                    'channel_url': channel.get('custom_url') or f"https://youtube.com/channel/{channel_id}",
                    'website': website_url or 'N/A'
                })
                continue
            
            # Priority 2: Scrape website if available
            if website_url:
                channels_with_website += 1
                print(f"   [{index}/{len(channels)}] 🌐 Scraping: {website_url}")
                
                scrape_result = self.scraper.safe_scrape(website_url)
                
                if scrape_result.get('success'):
                    email = scrape_result.get('email')
                    first_name = scrape_result.get('first_name')
                    
                    # Fallback: extract from text if not found
                    if not email:
                        extracted_email, extracted_name = extract_email_and_name(scrape_result.get('text', ''))
                        email = extracted_email
                        first_name = first_name or extracted_name
                    
                    if email:
                        self._save_scrape_to_db(channel_id, website_url, email, first_name, 
                                              scrape_result.get('phone'), scrape_result.get('business_name'))
                        
                        contacts.append({
                            'email': email,
                            'first_name': first_name,
                            'channel_url': channel.get('custom_url') or f"https://youtube.com/channel/{channel_id}",
                            'website': website_url
                        })
        
        print(f"\n📊 Summary:")
        print(f"   • Total channels: {len(channels)}")
        print(f"   • Emails from YouTube: {channels_with_youtube_email}")
        print(f"   • Scraped websites: {channels_with_website}")
        print(f"   • Total contacts: {len(contacts)}")
        
        # Step 3: Export and push to Instantly
        export_file = ""
        if contacts:
            # Generate CSV backup
            export_file = self._generate_csv(contacts, self.config.get('campaign_name', 'Default'))
            print(f"\n📤 CSV Export: {export_file}")
            
            # Push to Instantly.ai
            campaign_id = self.config.get('instantly_campaign_id')
            if self.instantly and campaign_id:
                print(f"\n🚀 Pushing {len(contacts)} leads to Instantly campaign...")
                
                instantly_leads = [{
                    'email': c.get('email', ''),
                    'first_name': c.get('first_name', ''),
                    'custom_variables': {
                        'channel_url': c.get('channel_url', ''),
                        'website': c.get('website', '')
                    }
                } for c in contacts]
                
                result = self.instantly.add_leads_to_campaign(campaign_id, instantly_leads)
                if result.get('success'):
                    print(f"   ✅ Successfully pushed {result.get('count', 0)} leads to Instantly")
                else:
                    print(f"   ⚠️  Failed to push to Instantly: {result.get('error', 'Unknown error')}")
        
        return self._finalize(len(channels), len(contacts), export_file)
    
    def _save_scrape_to_db(self, channel_id: str, website_url: Optional[str], 
                           email: str, first_name: Optional[str], 
                           phone: Optional[str] = None, business_name: Optional[str] = None):
        """Save scrape result to database"""
        if not self.db_run_id:
            return
        
        try:
            self.db.table("run_scrapes").insert({
                "run_id": self.db_run_id,
                "channel_id": channel_id,
                "website_url": website_url,
                "owner_email": email,
                "owner_first_name": first_name,
                "owner_phone": phone,
                "scrape_status": "success",
                "scraped_at": datetime.now().isoformat()
            }).execute()
        except Exception as e:
            logger.error(f"Error saving scrape: {e}")
    
    def _generate_csv(self, contacts: List[Dict], campaign_name: str) -> str:
        """Generate CSV export file"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        os.makedirs("instantly_exports", exist_ok=True)
        filename = os.path.join("instantly_exports", f"instantly_export_{campaign_name}_{timestamp}.csv")
        
        with open(filename, 'w', newline='', encoding='utf-8') as csvfile:
            writer = csv.DictWriter(csvfile, fieldnames=['First Name', 'Email', 'Channel URL', 'Website'])
            writer.writeheader()
            
            for contact in contacts:
                writer.writerow({
                    'First Name': contact.get('first_name', ''),
                    'Email': contact.get('email', ''),
                    'Channel URL': contact.get('channel_url', ''),
                    'Website': contact.get('website', '')
                })
        
        return filename
    
    def _finalize(self, channels_found: int, contacts_found: int, export_file: str = "") -> Dict:
        """Update database and return results"""
        if self.db_run_id:
            try:
                self.db.table("runs").update({
                    "status": "completed",
                    "total_channels_found": channels_found,
                    "total_contacts": contacts_found,
                    "completed_at": datetime.now().isoformat()
                }).eq("id", self.db_run_id).execute()
            except Exception as e:
                logger.error(f"Error updating run status: {e}")
        
        return {
            'export_file': export_file,
            'stats': {
                'discovered': channels_found,
                'exported': contacts_found
            }
        }
    
    async def discover_channels(self, query: str, max_results: int) -> List[Dict]:
        """Simple channel discovery"""
        result = self.youtube.search_channels(query, max_results)
        channel_ids = result['channel_ids']
        
        if not channel_ids:
            return []
            
        return self.youtube.get_channel_details(channel_ids)
    
    async def discover_channels_with_expansion(self, query: str, max_results: int) -> List[Dict]:
        """Channel discovery with keyword expansion"""
        keywords = self.expand_keyword_with_llm(query, count=8)
        results_per_keyword = max_results // len(keywords) if len(keywords) > 1 else max_results
        
        all_channels = []
        
        for idx, keyword in enumerate(keywords, 1):
            print(f"\n   🔍 [{idx}/{len(keywords)}] Searching: '{keyword}'")
            
            result = self.youtube.search_channels(keyword, results_per_keyword)
            channel_ids = result['channel_ids']
            
            if not channel_ids:
                print(f"      ⚠️  No channels found")
                continue
            
            details = self.youtube.get_channel_details(channel_ids)
            all_channels.extend(details)
            print(f"      ✅ Found {len(details)} channels")
        
        # Deduplicate by email
        unique_channels = self.youtube.deduplicate_by_email(all_channels)
        print(f"\n   ✨ After deduplication: {len(unique_channels)} unique channels")
        
        return unique_channels
