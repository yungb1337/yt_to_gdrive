from abc import ABC, abstractmethod
from pathlib import Path
from typing import List, Optional, Tuple

from core.models import VideoMetadata, StorageFile

class DownloaderInterface(ABC):
    """Abstract base class for any Downloader backend."""
    
    @abstractmethod
    def scan_playlist(self, playlist_url: str) -> Tuple[str, List[VideoMetadata]]:
        """Scans a playlist and returns a tuple of (playlist_title, list of video metadata)."""
        pass
        
    @abstractmethod
    def download_video(self, video_id: str, video_title: str) -> Optional[Path]:
        """Downloads a specific video and returns the path to the downloaded file."""
        pass


class StorageInterface(ABC):
    """Abstract base class for any Storage backend."""
    
    @abstractmethod
    def authenticate(self) -> bool:
        """Authenticates with the storage backend. Returns True if successful."""
        pass
        
    @abstractmethod
    def list_files(self, folder_id: str) -> List[StorageFile]:
        """Lists files in a specific folder."""
        pass
        
    @abstractmethod
    def get_or_create_folder(self, folder_name: str, parent_folder_id: str) -> Optional[str]:
        """Gets the ID of a folder, or creates it if it doesn't exist."""
        pass
        
    @abstractmethod
    def upload_file(self, file_path: Path, folder_id: str) -> Optional[str]:
        """Uploads a file to a specific folder. Returns the storage ID if successful."""
        pass
