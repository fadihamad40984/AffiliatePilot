"""Utility functions for email and URL extraction"""
import re
from typing import Optional, Tuple
from urllib.parse import urlparse


def extract_email_and_name(text: str) -> Tuple[Optional[str], Optional[str]]:
    """Extract email and first name from text"""
    if not text:
        return None, None
        
    email_pattern = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
    emails = re.findall(email_pattern, text, re.IGNORECASE)
    
    exclude_patterns = ['example@', 'test@', 'noreply@', 'no-reply@', 'donotreply@', 'do-not-reply@']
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

    return email, first_name


def extract_website_url(description: str, custom_url: str = None) -> Optional[str]:
    """Extract website URL from channel description"""
    if not description:
        return None

    SOCIAL_DOMAINS = {
        'youtube.com', 'youtu.be', 'twitter.com', 'x.com', 'instagram.com',
        'facebook.com', 'fb.com', 'linkedin.com', 'tiktok.com', 'pinterest.com',
        'twitch.tv', 'discord.gg', 'discord.com', 't.me', 'telegram.me',
        'patreon.com', 'onlyfans.com', 'linktr.ee', 'linktree.com',
    }

    url_pattern = r'https?://[^\s<>"{}|\\^`\[\]]+'
    found_urls = re.findall(url_pattern, description)
    
    for url in found_urls:
        cleaned = _clean_validate_url(url, SOCIAL_DOMAINS)
        if cleaned:
            return cleaned

    domain_pattern = r'\b((?:www\.)?[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?(?:\.[a-z]{2,})+)\b'
    found_domains = re.findall(domain_pattern, description, re.IGNORECASE)
    
    for domain in found_domains:
        url = f"https://{domain}"
        cleaned = _clean_validate_url(url, SOCIAL_DOMAINS)
        if cleaned:
            return cleaned

    return None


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
    if not name or len(name) < 2:
        return None
    if not name[0].isupper():
        name = name.capitalize()
    return name


def _clean_validate_url(url: str, exclude_domains: set) -> Optional[str]:
    try:
        url = url.rstrip('.,;:!)">]')
        
        parsed = urlparse(url)
        if not parsed.scheme:
            url = "https://" + url
            parsed = urlparse(url)
            
        domain = parsed.netloc.lower()
        if domain.startswith('www.'):
            domain = domain[4:]
            
        if any(exc in domain for exc in exclude_domains):
            return None
            
        if '.' not in domain:
            return None
            
        return url
    except:
        return None
