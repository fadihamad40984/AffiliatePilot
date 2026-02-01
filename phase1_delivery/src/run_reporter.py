from datetime import datetime
from typing import Dict, List

class RunReport:
    
    def __init__(self, run_id: str, started_at: datetime):
        self.run_id = run_id
        self.started_at = started_at
        self.completed_at = None
        self.duration_seconds = 0
        
        self.search_query = ""
        self.channels_discovered = 0
        self.channels_processed = 0
        self.websites_found = 0
        self.websites_scraped = 0
        self.emails_extracted = 0
        self.instantly_records = 0
        
        self.failures: List[Dict] = []
    
    def log_failure(self, failure_type: str, channel_id: str, message: str):
        self.failures.append({
            'type': failure_type,
            'channel_id': channel_id,
            'message': message,
            'timestamp': datetime.now().isoformat()
        })
    
    def generate_report(self) -> str:
        duration_str = f"{self.duration_seconds:.1f}s"
        if self.duration_seconds > 60:
            duration_str = f"{self.duration_seconds/60:.1f}m"
        
        report = f"""
========================================
  DISCOVERY RUN REPORT
========================================

Run ID: {self.run_id}
Query: {self.search_query}
Started: {self.started_at.strftime('%Y-%m-%d %H:%M:%S')}
Completed: {self.completed_at.strftime('%Y-%m-%d %H:%M:%S') if self.completed_at else 'N/A'}
Duration: {duration_str}

========================================
  RESULTS
========================================

Channels Discovered: {self.channels_discovered}
Channels Processed: {self.channels_processed}
Websites Found: {self.websites_found}
Websites Scraped: {self.websites_scraped}
Emails Extracted: {self.emails_extracted}
Instantly Records: {self.instantly_records}

Success Rate: {(self.emails_extracted / self.channels_discovered * 100) if self.channels_discovered > 0 else 0:.1f}%

========================================
  FAILURES ({len(self.failures)})
========================================
"""
        
        if self.failures:
            failure_counts = {}
            for f in self.failures:
                failure_counts[f['type']] = failure_counts.get(f['type'], 0) + 1
            
            report += "\nFailure Breakdown:\n"
            for failure_type, count in failure_counts.items():
                report += f"  - {failure_type}: {count}\n"
        else:
            report += "\nNo failures recorded.\n"
        
        report += "\n========================================\n"
        
        return report
