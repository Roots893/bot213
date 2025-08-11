"""
Utility functions for the YouTube bot
"""
import os
import re
import logging

logger = logging.getLogger(__name__)

def validate_video_url(url):
    """Validate if the URL is a valid video URL (YouTube, TikTok, Instagram, Pinterest)"""
    video_patterns = [
        # YouTube standard videos
        r'(?:https?://)?(?:www\.)?youtube\.com/watch\?v=[\w-]+',
        r'(?:https?://)?(?:www\.)?youtu\.be/[\w-]+',
        r'(?:https?://)?(?:www\.)?youtube\.com/embed/[\w-]+',
        r'(?:https?://)?(?:www\.)?youtube\.com/v/[\w-]+',
        # YouTube Shorts
        r'(?:https?://)?(?:www\.)?youtube\.com/shorts/[\w-]+',
        r'(?:https?://)?(?:m\.)?youtube\.com/shorts/[\w-]+',
        # TikTok videos
        r'(?:https?://)?(?:www\.)?tiktok\.com/@[\w.-]+/video/\d+',
        r'(?:https?://)?(?:vm\.)?tiktok\.com/[\w-]+',
        r'(?:https?://)?(?:www\.)?tiktok\.com/t/[\w-]+',
        # Mobile TikTok
        r'(?:https?://)?(?:m\.)?tiktok\.com/@[\w.-]+/video/\d+',
        # Instagram posts, reels, stories
        r'(?:https?://)?(?:www\.)?instagram\.com/p/[\w-]+',
        r'(?:https?://)?(?:www\.)?instagram\.com/reel/[\w-]+',
        r'(?:https?://)?(?:www\.)?instagram\.com/stories/[\w.-]+/\d+',
        r'(?:https?://)?(?:www\.)?instagram\.com/tv/[\w-]+',
        # Pinterest videos
        r'(?:https?://)?(?:www\.)?pinterest\.com/pin/\d+',
        r'(?:https?://)?(?:pin\.it)/[\w-]+',
        r'(?:https?://)?(?:www\.)?pinterest\.[\w.]+/pin/\d+',
    ]
    
    for pattern in video_patterns:
        if re.match(pattern, url.strip()):
            return True
    
    return False

# Keep the old function name for backward compatibility
def validate_youtube_url(url):
    """Backward compatibility wrapper"""
    return validate_video_url(url)

def format_file_size(size_bytes):
    """Format file size in human readable format"""
    if size_bytes == 0:
        return "0 B"
    
    size_names = ["B", "KB", "MB", "GB"]
    i = 0
    
    while size_bytes >= 1024 and i < len(size_names) - 1:
        size_bytes /= 1024.0
        i += 1
    
    return f"{size_bytes:.1f} {size_names[i]}"

def cleanup_file(file_path):
    """Safely delete a file"""
    try:
        if file_path and os.path.exists(file_path):
            os.remove(file_path)
            logger.info(f"Cleaned up file: {file_path}")
    except Exception as e:
        logger.error(f"Error cleaning up file {file_path}: {e}")

def sanitize_filename(filename):
    """Sanitize filename for safe file system operations"""
    # Remove or replace invalid characters
    invalid_chars = '<>:"/\\|?*'
    for char in invalid_chars:
        filename = filename.replace(char, '_')
    
    # Limit length
    if len(filename) > 200:
        filename = filename[:200]
    
    return filename.strip()

def format_duration(seconds):
    """Format duration from seconds to HH:MM:SS or MM:SS"""
    if not seconds:
        return "Unknown"
    
    hours = seconds // 3600
    minutes = (seconds % 3600) // 60
    seconds = seconds % 60
    
    if hours > 0:
        return f"{hours}:{minutes:02d}:{seconds:02d}"
    else:
        return f"{minutes}:{seconds:02d}"

def get_video_id_from_url(url):
    """Extract video ID from YouTube URL"""
    patterns = [
        r'(?:v=|\/)([0-9A-Za-z_-]{11}).*',
        r'(?:embed\/)([0-9A-Za-z_-]{11})',
        r'(?:youtu\.be\/)([0-9A-Za-z_-]{11})'
    ]
    
    for pattern in patterns:
        match = re.search(pattern, url)
        if match:
            return match.group(1)
    
    return None
