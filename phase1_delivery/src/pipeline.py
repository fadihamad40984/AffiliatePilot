import asyncio
import logging
from datetime import datetime
from uuid import uuid4
from typing import List, Dict
import csv
import os

from .youtube_discovery import YouTubeDiscovery
from .scraper_client import MrScrappyClient
from .email_extractor import extract_email_and_name
from .run_reporter import RunReport
from .db_runs import get_db

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def generate_instantly_export(contacts: List[Dict], campaign_name: str = "Default") -> str:
    if not contacts:
        return ""
    
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    
    os.makedirs("instantly_exports", exist_ok=True)
    filename = os.path.join("instantly_exports", f"instantly_export_{campaign_name}_{timestamp}.csv")
    
    fieldnames = ['First Name', 'Email', 'Channel URL', 'Website']
    
    with open(filename, 'w', newline='', encoding='utf-8') as csvfile:
        writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
        writer.writeheader()
        
        for contact in contacts:
            writer.writerow({
                'First Name': contact.get('first_name', ''),
                'Email': contact.get('email', ''),
                'Channel URL': contact.get('channel_url', ''),
                'Website': contact.get('website', '')
            })
    
    return filename

class Phase1Pipeline:
    
    def __init__(self, config: dict):
        self.config = config
        self.youtube = YouTubeDiscovery(config['youtube_api_key'])
        self.scraper = MrScrappyClient(config.get('scraper_url', 'https://mrscrappy.onrender.com'), config.get('scraper_key'))
        self.db = get_db()
        
        self.run_id = str(uuid4())
        self.db_run_id = None
        self.report = RunReport(
            run_id=self.run_id,
            started_at=datetime.now()
        )
    
    async def run(self, search_query: str, max_channels: int = 100):
        self.report.search_query = search_query
        
        print(f"🚀 Starting Phase 1 Pipeline - Run ID: {self.run_id}")
        print(f"📝 Search Query: {search_query}")
        print(f"🎯 Target: {max_channels} channels")
        
        if not self.db_run_id:
            try:
                result = self.db.table("runs").insert({
                    "id": self.run_id,
                    "niche": search_query,
                    "max_channels": max_channels,
                    "status": "running",
                    "started_at": datetime.now().isoformat()
                }).execute()
                self.db_run_id = self.run_id
                logger.info(f"Created run record: {self.db_run_id}")
            except Exception as e:
                logger.error(f"Error creating run record: {e}")
                self.db_run_id = None
        
        print("\n📺 Step 1: Discovering YouTube channels...")
        
        channels = await self.discover_channels(search_query, max_channels)
        self.report.channels_discovered = len(channels)
        print(f"   ✅ Found {len(channels)} channels")
        
        if self.db_run_id:
            for channel in channels:
                try:
                    self.db.table("run_channels").insert({
                        "run_id": self.db_run_id,
                        "channel_id": channel['channel_id'],
                        "channel_title": channel['channel_title'],
                        "custom_url": channel.get('custom_url'),
                        "subscriber_count": channel.get('subscriber_count', 0),
                        "website_url": channel.get('website_url'),
                        "youtube_email": channel.get('youtube_email'),
                        "youtube_first_name": channel.get('youtube_first_name'),
                        "discovered_at": datetime.now().isoformat()
                    }).execute()
                except Exception as e:
                    logger.error(f"Error saving channel {channel['channel_id']}: {e}")
        
        if not channels:
            print("No channels found. Exiting.")
            return self._finalize_report()

        print("\n🔗 Step 2 & 3: Processing Channels (Extract Website -> Scrape)...")
        
        scraped_data = []
        
        self.report.channels_processed = 0
        
        for index, channel in enumerate(channels, 1):
            self.report.channels_processed += 1
            channel_title = channel.get('channel_title', 'Unknown')
            channel_id = channel['channel_id']
            
            youtube_email = channel.get('youtube_email')
            youtube_first_name = channel.get('youtube_first_name')
            
            website_url = channel.get('website_url')
            
            if not website_url and not youtube_email:
                self.report.log_failure("no_website_or_email", channel_id, "No website in description and no email found")
                continue
            
            if youtube_email:
                print(f"   ✅ Found email in YouTube description: {youtube_email}")
                self.report.emails_extracted += 1
                
                if self.db_run_id:
                    try:
                        self.db.table("run_scrapes").insert({
                            "run_id": self.db_run_id,
                            "channel_id": channel_id,
                            "website_url": website_url,
                            "owner_email": youtube_email,
                            "owner_first_name": youtube_first_name,
                            "scrape_source": "youtube_description",
                            "scrape_status": "success",
                            "scraped_at": datetime.now().isoformat()
                        }).execute()
                    except Exception as e:
                        logger.error(f"Error saving YouTube email for {channel_id}: {e}")
                
                contact_entry = {
                    'email': youtube_email,
                    'first_name': youtube_first_name,
                    'channel_url': channel.get('custom_url') or f"https://youtube.com/channel/{channel_id}",
                    'website': website_url or 'N/A'
                }
                scraped_data.append(contact_entry)
                
                continue
                
            if not website_url:
                self.report.log_failure("no_website", channel_id, "No website in description")
                continue
                
            self.report.websites_found += 1
            
            print(f"   🌐 Scraping website: {website_url}")
            scrape_result = self.scraper.scrape_website(website_url)
             
            if not scrape_result.get('success'):
                self.report.log_failure("scrape_error", channel_id, str(scrape_result.get('error')))
                continue
            
            self.report.websites_scraped += 1
            
            email = scrape_result.get('email')
            first_name = scrape_result.get('first_name')
            phone = scrape_result.get('phone')
            business_name = scrape_result.get('business_name')
            
            if not email:
                extracted_email, extracted_name = extract_email_and_name(scrape_result.get('text', ''))
                email = extracted_email
                first_name = first_name or extracted_name
            
            if email:
                self.report.emails_extracted += 1
                
                if self.db_run_id:
                    try:
                        self.db.table("run_scrapes").insert({
                            "run_id": self.db_run_id,
                            "channel_id": channel_id,
                            "website_url": website_url,
                            "owner_email": email,
                            "owner_first_name": first_name,
                            "owner_phone": phone,
                            "business_name": business_name,
                            "scrape_source": "website_scrape",
                            "scrape_status": "success",
                            "scraped_at": datetime.now().isoformat()
                        }).execute()
                    except Exception as e:
                        logger.error(f"Error saving website scrape for {channel_id}: {e}")
                
                contact_entry = {
                    'email': email,
                    'first_name': first_name,
                    'channel_url': channel.get('custom_url') or f"https://youtube.com/channel/{channel_id}",
                    'website': website_url
                }
                scraped_data.append(contact_entry)
            else:
                self.report.log_failure("no_email", channel_id, "No email found in website")

        print(f"\n📤 Step 5: Generating Instantly export for {len(scraped_data)} records...")
        
        export_file = ""
        if scraped_data:
            export_file = generate_instantly_export(scraped_data, self.config.get('campaign_name', 'Carter'))
            self.report.instantly_records = len(scraped_data)
            print(f"   ✅ Created {export_file}")
        else:
            print("   ⚠️ No records to export.")
        
        result = self._finalize_report(export_file)
        return result
    
    def _finalize_report(self, export_file=""):
        if self.db_run_id:
            try:
                self.db.table("runs").update({
                    "status": "completed",
                    "total_channels_found": self.report.channels_discovered,
                    "total_channels_scraped": self.report.websites_scraped,
                    "total_contacts": self.report.emails_extracted,
                    "completed_at": datetime.now().isoformat()
                }).eq("id", self.db_run_id).execute()
            except Exception as e:
                logger.error(f"Error updating run status: {e}")
        
        self.report.completed_at = datetime.now()
        self.report.duration_seconds = (
            self.report.completed_at - self.report.started_at
        ).total_seconds()
        
        report_text = self.report.generate_report()
        
        os.makedirs("reports", exist_ok=True)
        report_file = os.path.join("reports", f"run_report_{self.run_id}.txt")
        with open(report_file, 'w', encoding='utf-8') as f:
            f.write(report_text)
        
        print(f"\n📊 Run report saved: {report_file}")
        
        return {
            'export_file': export_file,
            'report_file': report_file,
            'stats': {
                'discovered': self.report.channels_discovered,
                'exported': self.report.instantly_records,
                'processed': self.report.channels_processed
            }
        }
    
    async def discover_channels(self, query: str, max_results: int):
        channel_ids = self.youtube.search_channels(query, max_results)
        if not channel_ids:
            return []
            
        details = self.youtube.get_channel_details(channel_ids)
        return details
