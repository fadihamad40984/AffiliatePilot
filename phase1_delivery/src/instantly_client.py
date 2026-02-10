import requests
import logging
from typing import List, Dict, Optional

logger = logging.getLogger(__name__)

class InstantlyClient:
    DEFAULT_TIMEOUT = 15
    
    def __init__(self, api_key: str):
        self.api_key = api_key
        self.base_url = "https://api.instantly.ai/api/v2"
        self.headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}"
        }
        
        if not api_key:
            logger.warning("Instantly.ai API key not configured - lead push will be disabled")
    
    def get_campaigns(self) -> List[Dict]:
        try:
            response = requests.get(
                f"{self.base_url}/campaigns",
                headers=self.headers,
                timeout=self.DEFAULT_TIMEOUT
            )
            
            if response.status_code in (200, 201):
                data = response.json()
                # v2 API wraps campaigns in {"items": [...]}
                if isinstance(data, dict):
                    return data.get("items", [])
                if isinstance(data, list):
                    return data
                return []
            else:
                logger.error(f"Instantly.ai error: {response.status_code} - {response.text}")
                return []
                
        except Exception as e:
            logger.error(f"Failed to get campaigns: {e}")
            return []
    
    def add_leads_to_campaign(self, campaign_id: str, leads: List[Dict]) -> Dict:
        if not self.api_key:
            logger.warning("Cannot add leads - no API key configured")
            return {"success": False, "error": "No API key"}
        
        if not leads:
            return {"success": True, "count": 0}
        
        try:
            formatted_leads = []
            for lead in leads:
                email = lead.get("email")
                if not email:
                    logger.warning(f"Skipping lead without email: {lead}")
                    continue
                
                first_name = lead.get("first_name") or None
                
                formatted_lead = {
                    "email": email,
                    "first_name": first_name,
                    "last_name": lead.get("last_name", ""),
                    "company_name": lead.get("company_name", ""),
                    "personalization": lead.get("personalization", ""),
                    "phone": lead.get("phone", ""),
                    "website": lead.get("website", ""),
                    "custom_variables": {
                        "channel_url": lead.get("channel_url", ""),
                        "subscriber_count": str(lead.get("subscriber_count", ""))
                    }
                }
                formatted_leads.append(formatted_lead)
            
            if not formatted_leads:
                return {"success": True, "count": 0}
            
            response = requests.post(
                f"{self.base_url}/leads/add",
                json={
                    "campaign_id": campaign_id,
                    "skip_if_in_campaign": True,
                    "leads": formatted_leads
                },
                headers=self.headers,
                timeout=self.DEFAULT_TIMEOUT
            )
            
            if response.status_code in (200, 201):
                result = response.json()
                return {
                    "success": True,
                    "count": len(formatted_leads),
                    "submitted_count": result.get("leads_uploaded", len(formatted_leads)),
                    "response": result
                }
            else:
                logger.error(f"Instantly.ai error: {response.status_code} - {response.text}")
                return {
                    "success": False,
                    "error": f"API error: {response.status_code}",
                    "count": 0
                }
                
        except Exception as e:
            logger.error(f"Failed to push leads: {e}")
            return {
                "success": False,
                "error": str(e),
                "count": 0
            }
    
    def get_campaign_stats(self, campaign_id: str) -> Optional[Dict]:
        try:
            response = requests.get(
                f"{self.base_url}/campaigns/{campaign_id}",
                headers=self.headers,
                timeout=self.DEFAULT_TIMEOUT
            )
            
            if response.status_code in (200, 201):
                return response.json()
            else:
                logger.error(f"Failed to get campaign stats: {response.status_code} - {response.text}")
                return None
                
        except Exception as e:
            logger.error(f"Error getting campaign stats: {e}")
            return None
