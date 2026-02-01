import re
from typing import Optional
from urllib.parse import urlparse

def extract_website_url(description: str, custom_url: str = None) -> Optional[str]:
    if not description:
        return None

    SOCIAL_DOMAINS = {
        'youtube.com', 'youtu.be',
        'twitter.com', 'x.com',
        'instagram.com',
        'facebook.com', 'fb.com',
        'linkedin.com',
        'tiktok.com',
        'pinterest.com',
        'twitch.tv',
        'discord.gg', 'discord.com',
        't.me', 'telegram.me',
        'patreon.com',
        'onlyfans.com',
        'linktr.ee', 'linktree.com',
    }
    
    BIO_LINK_DOMAINS = {'linktr.ee', 'beacons.ai', 'bio.link', 'campsite.bio'}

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
