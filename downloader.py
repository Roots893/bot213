"""
YouTube video/audio downloader using yt-dlp
"""
import os
import asyncio
import logging
import tempfile
import yt_dlp
from pathlib import Path

logger = logging.getLogger(__name__)

class YouTubeDownloader:
    def __init__(self):
        self.download_dir = tempfile.mkdtemp(prefix="youtube_bot_")
        logger.info(f"Download directory: {self.download_dir}")
    
    async def get_video_info(self, url):
        """Get video information without downloading"""
        try:
            ydl_opts = {
                'quiet': True,
                'no_warnings': True,
            }
            
            def extract_info():
                with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                    return ydl.extract_info(url, download=False)
            
            # Run in thread pool to avoid blocking
            loop = asyncio.get_event_loop()
            info = await loop.run_in_executor(None, extract_info)
            
            if not info:
                return None
            
            # Format duration
            duration = info.get('duration', 0)
            if duration:
                minutes = duration // 60
                seconds = duration % 60
                duration_str = f"{minutes}:{seconds:02d}"
            else:
                duration_str = "Unknown"
            
            return {
                'title': info.get('title', 'Unknown Title'),
                'duration': duration_str,
                'view_count': info.get('view_count'),
                'uploader': info.get('uploader'),
                'description': info.get('description', '')[:200] + '...' if info.get('description') else None
            }
            
        except Exception as e:
            logger.error(f"Error extracting video info: {e}")
            return None
    
    async def download(self, url, format_type):
        """Download video or audio in specified format"""
        try:
            output_path = os.path.join(self.download_dir, '%(title)s.%(ext)s')
            
            if format_type == "audio":
                ydl_opts = {
                    'format': 'bestaudio/best',
                    'postprocessors': [{
                        'key': 'FFmpegExtractAudio',
                        'preferredcodec': 'mp3',
                        'preferredquality': '192',
                    }],
                    'outtmpl': output_path,
                    'quiet': True,
                    'no_warnings': True,
                }
            elif format_type in ["360p", "720p", "1080p", "1440p"]:
                height = format_type[:-1]  # Remove 'p'
                ydl_opts = {
                    'format': f'best[height<={height}][ext=mp4]/best[height<={height}]/best[ext=mp4]/best',
                    'outtmpl': output_path,
                    'quiet': True,
                    'no_warnings': True,
                }
            else:
                logger.error(f"Unknown format type: {format_type}")
                return None
            
            def download_video():
                with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                    ydl.download([url])
                    
                    # Find the downloaded file
                    for file in os.listdir(self.download_dir):
                        if file.endswith(('.mp4', '.mp3', '.m4a', '.webm')):
                            return os.path.join(self.download_dir, file)
                    return None
            
            # Run download in thread pool
            loop = asyncio.get_event_loop()
            file_path = await loop.run_in_executor(None, download_video)
            
            if file_path and os.path.exists(file_path):
                logger.info(f"Successfully downloaded: {file_path}")
                return file_path
            else:
                logger.error("Download completed but file not found")
                return None
                
        except Exception as e:
            logger.error(f"Error downloading video: {e}")
            return None
    
    def cleanup(self):
        """Clean up download directory"""
        try:
            import shutil
            shutil.rmtree(self.download_dir, ignore_errors=True)
            logger.info("Download directory cleaned up")
        except Exception as e:
            logger.error(f"Error cleaning up download directory: {e}")
