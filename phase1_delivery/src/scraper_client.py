import requests
import logging
from typing import Optional, Dict, Any
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type

logger = logging.getLogger(__name__)

class MrScrappyClient:
    def __init__(self, api_url: str = "https://mrscrappy.onrender.com", api_key: str = None):
        self.base_url = api_url.rstrip('/')
        self.api_key = api_key
        self.fetch_endpoint = f"{self.base_url}/fetch-page"
        logger.debug(f"Initialized MRSCRAPPY client with URL: {self.base_url}")
        
    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        retry=retry_if_exception_type((requests.Timeout, requests.ConnectionError))
    )
    def scrape_website(self, url: str) -> dict:
        logger.debug(f"Scraping {url} via MRSCRAPPY API...")
        
        try:
            response = requests.post(
                self.fetch_endpoint,
                json={"url": url},
                headers={"Content-Type": "application/json"},
                timeout=30
            )
            
            data = response.json()
            
            if data.get('ok'):
                contacts = data.get('contacts', {})
                content = data.get('content', {})
                meta = data.get('meta', {})
                
                primary_email = contacts.get('primaryEmail')
                first_name = None
                business_name = contacts.get('businessName')
                
                if primary_email:
                    first_name = self._extract_name_from_email(primary_email)
                
                if not first_name and business_name:
                    first_name = self._extract_first_name_from_business(business_name)
                
                return {
                    'success': True,
                    'url': url,
                    'final_url': meta.get('final_url', url),
                    'text': content.get('text', '') if content else '',
                    'title': content.get('title', '') if content else '',
                    'email': primary_email,
                    'first_name': first_name,
                    'phone': contacts.get('primaryPhone'),
                    'business_name': business_name,
                    'address': contacts.get('address', {}).get('address') if contacts.get('address') else None,
                    'all_emails': [e.get('value') for e in contacts.get('emails', [])],
                    'all_phones': [p.get('value') for p in contacts.get('phones', [])],
                    'content_type': meta.get('content_type'),
                    'word_count': content.get('wordCount', 0) if content else 0,
                    'response_time_ms': 0
                }
            else:
                error_type = data.get('error', 'unknown_error')
                error_message = data.get('message', 'Unknown error')
                status_code = data.get('status')
                
                logger.warning(f"MRSCRAPPY error for {url}: {error_type} - {error_message}")
                
                if error_type == 'timeout_or_network':
                    raise requests.Timeout(error_message)
                
                return {
                    'success': False,
                    'error': f'{error_type}: {error_message}',
                    'error_type': error_type,
                    'url': url,
                    'status_code': status_code,
                    'response_time_ms': 0
                }
                
        except requests.Timeout as e:
            logger.error(f"Timeout scraping {url}: {e}")
            raise
            
        except requests.ConnectionError as e:
            logger.error(f"Connection error scraping {url}: {e}")
            raise
            
        except Exception as e:
            logger.error(f"Unexpected error scraping {url}: {e}")
            return {
                'success': False,
                'error': str(e),
                'url': url,
                'response_time_ms': 0
            }

    def safe_scrape(self, url: str) -> dict:
        try:
            return self.scrape_website(url)
        except Exception as e:
            logger.error(f"Final failure scraping {url}: {e}")
            return {
                'success': False,
                'error': str(e),
                'url': url,
                'response_time_ms': 0
            }
    
    def _extract_name_from_email(self, email: str) -> Optional[str]:
        try:
            import re
            local_part = email.split('@')[0]
            name_parts = re.split(r'[._-]', local_part)
            raw_name = name_parts[0]
            
            if raw_name and raw_name.isalpha() and len(raw_name) > 1:
                return raw_name.capitalize()
        except:
            pass
        return None
    
    def _extract_first_name_from_business(self, business_name: str) -> Optional[str]:
        try:
            import re
            cleaned = re.sub(r'\b(Inc|LLC|Ltd|Corp|Corporation|Company|Co)\b\.?', '', business_name, flags=re.IGNORECASE)
            words = cleaned.strip().split()
            
            if words:
                first_word = words[0]
                if first_word.isalpha() and first_word[0].isupper() and 2 <= len(first_word) <= 20:
                    return first_word
        except:
            pass
        return None
