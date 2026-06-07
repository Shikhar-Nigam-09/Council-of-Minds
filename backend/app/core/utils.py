import re
import os

def sanitize_filename(filename: str) -> str:
    """
    Strips directory traversal sequences and dangerous characters from filenames.
    Only allows alphanumeric, dot, underscore, and dash.
    """
    if not filename:
        return "unknown"
        
    # Strip path details completely
    base = os.path.basename(filename)
    
    # Replace anything that isn't word characters, dashes, or dots with underscore
    sanitized = re.sub(r'[^\w\.-]', '_', base)
    
    # Remove leading dots or dashes
    sanitized = re.sub(r'^[\.-]+', '', sanitized)
    
    return sanitized if sanitized else "unknown"

def sanitize_html(text: str) -> str:
    """
    Removes standard HTML/script tags from input text to prevent basic stored XSS.
    """
    if not text:
        return ""
    
    # Basic strip of <tag> and </tag>
    clean_text = re.sub(r'<[^>]*?>', '', text)
    return clean_text.strip()
