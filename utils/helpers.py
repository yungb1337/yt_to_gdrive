import re
import string

# Regex to find YouTube ID in filenames like "Title [abc12345678].mp4"
YT_ID_REGEX = re.compile(r'\[([a-zA-Z0-9_-]{11})\]')

def extract_youtube_id(filename: str) -> str | None:
    """
    Extracts the 11-character YouTube ID from a filename if it's enclosed in brackets.
    """
    match = YT_ID_REGEX.search(filename)
    if match:
        return match.group(1)
    
    # Fallback: if the filename itself without extension is exactly 11 chars
    base_name = filename.rsplit('.', 1)[0]
    if len(base_name) == 11 and re.match(r'^[a-zA-Z0-9_-]{11}$', base_name):
         return base_name
         
    return None

def sanitize_filename(filename: str) -> str:
    """
    Removes characters that are invalid for Windows file systems.
    """
    if not filename:
        filename = "Unknown"
    valid_chars = f"-_.() {string.ascii_letters}{string.digits}"
    sanitized = ''.join(c for c in str(filename) if c in valid_chars)
    return sanitized.strip()
