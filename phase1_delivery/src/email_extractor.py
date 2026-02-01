import re
from typing import Optional, Tuple, List

def extract_email_and_name(text: str) -> Tuple[Optional[str], Optional[str]]:
    if not text:
        return None, None
        
    email_pattern = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
    
    emails = re.findall(email_pattern, text, re.IGNORECASE)
    
    exclude_patterns = [
        'example@', 'test@', 'noreply@', 'no-reply@',
        'donotreply@', 'do-not-reply@'
    ]
    exclude_exts = ['.png', '.jpg', '.jpeg', '.gif', '.webp', '.svg']

    valid_emails = []
    for email in emails:
        lower_email = email.lower()
        if any(p in lower_email for p in exclude_patterns):
            continue
        if any(lower_email.endswith(ext) for ext in exclude_exts):
            continue
        valid_emails.append(email)
    
    email = valid_emails[0] if valid_emails else None
    
    first_name = None
    
    if email:
        first_name = _extract_name_from_email(email)
    
    text_name = _extract_name_from_text(text)
    if text_name:
        first_name = text_name
    
    if first_name:
        first_name = _validate_cleanup_name(first_name)
        
    if not first_name and email:
        first_name = _extract_name_from_email(email)
        if first_name:
             first_name = _validate_cleanup_name(first_name)

    return email, first_name

def _extract_name_from_email(email: str) -> Optional[str]:
    try:
        local_part = email.split('@')[0]
        name_parts = re.split(r'[._-]', local_part)
        raw_name = name_parts[0]
        if raw_name and raw_name.isalpha() and len(raw_name) > 1:
            return raw_name.capitalize()
    except:
        pass
    return None

def _extract_name_from_text(text: str) -> Optional[str]:
    contact_patterns = [
        r'Contact:?\s+([A-Z][a-z]+)',
        r'Founder:?\s+([A-Z][a-z]+)',
        r'CEO:?\s+([A-Z][a-z]+)',
        r'by\s+([A-Z][a-z]+)',
        r'Hi, I\'m\s+([A-Z][a-z]+)',
        r'Hi, I am\s+([A-Z][a-z]+)'
    ]
    
    for pattern in contact_patterns:
        match = re.search(pattern, text)
        if match:
            return match.group(1)
    return None

def _validate_cleanup_name(name: str) -> Optional[str]:
    if not name: 
        return None
    if len(name) < 2: 
        return None
    if not name[0].isupper():
        name = name.capitalize()
        
    return name
