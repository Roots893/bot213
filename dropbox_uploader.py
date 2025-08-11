"""
Dropbox uploader for large files that exceed Telegram limits
"""
import os
import logging
import dropbox
from dropbox.exceptions import AuthError, ApiError
from datetime import datetime, timedelta
from typing import Optional

logger = logging.getLogger(__name__)

class DropboxUploader:
    def __init__(self, access_token: Optional[str] = None):
        """Initialize Dropbox uploader with access token"""
        self.access_token = access_token or os.getenv('DROPBOX_ACCESS_TOKEN')
        self.client: Optional[dropbox.Dropbox] = None
        
        if self.access_token:
            try:
                self.client = dropbox.Dropbox(self.access_token)
                # Test connection
                self.client.users_get_current_account()
                logger.info("Dropbox client initialized successfully")
            except AuthError as e:
                logger.error(f"Dropbox authentication failed: {e}")
                self.client = None
            except Exception as e:
                logger.error(f"Dropbox initialization error: {e}")
                self.client = None
        else:
            logger.warning("No Dropbox access token provided")
    
    def is_available(self):
        """Check if Dropbox is available for uploads"""
        return self.client is not None
    
    def upload_file(self, file_path: str, remote_filename: Optional[str] = None) -> Optional[str]:
        """
        Upload file to Dropbox and return shareable link
        
        Args:
            file_path (str): Local path to file
            remote_filename (str): Custom filename in Dropbox (optional)
            
        Returns:
            str: Shareable download link or None if failed
        """
        if not self.is_available() or not self.client:
            logger.error("Dropbox client not available")
            return None
            
        if not os.path.exists(file_path):
            logger.error(f"File not found: {file_path}")
            return None
            
        try:
            # Use original filename if no custom name provided
            if not remote_filename:
                remote_filename = os.path.basename(file_path)
            
            # Add timestamp to avoid conflicts
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            name, ext = os.path.splitext(remote_filename)
            remote_path = f"/telegram_bot/{timestamp}_{name}{ext}"
            
            file_size = os.path.getsize(file_path)
            logger.info(f"Uploading {file_path} ({file_size} bytes) to {remote_path}")
            
            # Upload file in chunks for large files
            chunk_size = 4 * 1024 * 1024  # 4MB chunks
            
            with open(file_path, 'rb') as file:
                if file_size <= chunk_size:
                    # Small file - upload in one go
                    file_data = file.read()
                    self.client.files_upload(file_data, remote_path)
                else:
                    # Large file - upload in chunks
                    upload_session_start_result = self.client.files_upload_session_start(
                        file.read(chunk_size)
                    )
                    cursor = dropbox.files.UploadSessionCursor(
                        session_id=upload_session_start_result.session_id,
                        offset=file.tell()
                    )
                    
                    # Upload remaining chunks
                    while file.tell() < file_size:
                        remaining = file_size - file.tell()
                        chunk = file.read(min(chunk_size, remaining))
                        
                        if remaining <= chunk_size:
                            # Last chunk
                            commit = dropbox.files.CommitInfo(path=remote_path)
                            self.client.files_upload_session_finish(chunk, cursor, commit)
                        else:
                            # Continue uploading
                            self.client.files_upload_session_append_v2(chunk, cursor)
                            cursor.offset = file.tell()
            
            # Create shareable link
            try:
                # Try to create a direct download link
                shared_link = self.client.sharing_create_shared_link_with_settings(
                    remote_path,
                    settings=dropbox.sharing.SharedLinkSettings(
                        requested_visibility=dropbox.sharing.RequestedVisibility.public
                    )
                )
                
                # Convert to direct download link
                download_url = shared_link.url.replace('?dl=0', '?dl=1')
                logger.info(f"File uploaded successfully: {download_url}")
                return download_url
                
            except ApiError as e:
                if e.error.is_shared_link_already_exists():
                    # Link already exists, get existing link
                    links = self.client.sharing_list_shared_links(path=remote_path)
                    if links.links:
                        download_url = links.links[0].url.replace('?dl=0', '?dl=1')
                        logger.info(f"Using existing shared link: {download_url}")
                        return download_url
                raise e
                
        except Exception as e:
            logger.error(f"Failed to upload file to Dropbox: {e}")
            return None
    
    def cleanup_old_files(self, days_old=7):
        """
        Clean up old files from Dropbox (optional maintenance)
        
        Args:
            days_old (int): Delete files older than this many days
        """
        if not self.is_available():
            return
            
        try:
            cutoff_date = datetime.now() - timedelta(days=days_old)
            
            # List files in telegram_bot folder
            result = self.client.files_list_folder("/telegram_bot")
            
            for entry in result.entries:
                if hasattr(entry, 'server_modified'):
                    if entry.server_modified < cutoff_date:
                        try:
                            self.client.files_delete_v2(entry.path_lower)
                            logger.info(f"Deleted old file: {entry.name}")
                        except Exception as e:
                            logger.warning(f"Failed to delete {entry.name}: {e}")
                            
        except Exception as e:
            logger.error(f"Failed to cleanup old files: {e}")