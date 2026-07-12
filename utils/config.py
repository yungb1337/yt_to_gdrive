import os
import argparse
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

class Config:
    def __init__(self):
        # Directories (we are in utils/, so base_dir is parent)
        self.base_dir = Path(__file__).parent.parent
        self.logs_dir = self.base_dir / "logs"
        self.downloads_dir = self.base_dir / "downloads"
        self.cache_dir = self.base_dir / "cache"
        
        self.playlists = self._parse_env_block("YOUTUBE_PLAYLISTS")
        self.drive_folders = self._parse_env_block("DRIVE_FOLDER_IDS")
        self.max_downloads = int(os.getenv("MAX_CONCURRENT_DOWNLOADS", "1"))
        self.delete_local = os.getenv("DELETE_LOCAL_AFTER_UPLOAD", "true").lower() == "true"
        self.highest_res = os.getenv("DOWNLOAD_HIGHEST_RES", "false").lower() in ("true", "yes", "1")
        self.audio_only = os.getenv("DOWNLOAD_AUDIO_ONLY", "false").lower() in ("true", "yes", "1")
        self.parent_drive_folder_id = os.getenv("PARENT_DRIVE_FOLDER_ID", "").strip()
        
        
        # Create directories if they don't exist
        self.logs_dir.mkdir(exist_ok=True)
        self.downloads_dir.mkdir(exist_ok=True)
        self.cache_dir.mkdir(exist_ok=True)
        
        self.db_path = self.cache_dir / "sync.db"
        
        # Command line arguments
        self._parse_args()

    def _parse_env_block(self, block_name: str) -> dict[str, str]:
        """Parses a block of config from .env mimicking an ini-like section"""
        result = {}
        env_path = self.base_dir / ".env"
        if not env_path.exists():
            return result
            
        with open(env_path, "r", encoding="utf-8") as f:
            lines = f.readlines()
            
        in_block = False
        for line in lines:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
                
            if line.startswith(f"{block_name}="):
                in_block = True
                continue
                
            if in_block:
                if "=" in line and not line.endswith("="):
                    key, val = line.split("=", 1)
                    if not key.strip() or val.strip() == "":
                         in_block = False
                         continue
                    if key.isupper() and " " not in key and not val.startswith("http") and not val.isalnum():
                         in_block = False
                         continue
                    
                    result[key.strip()] = val.strip()
                else:
                    in_block = False
                    
        return result

    def _parse_args(self):
        parser = argparse.ArgumentParser(description="YouTube Playlist to Google Drive Backup Tool")
        parser.add_argument("--dry-run", action="store_true", help="Scan and show what would be done, without downloading or uploading.")
        parser.add_argument("--playlist", type=str, help="Sync only a specific playlist name.")
        parser.add_argument("--force", action="store_true", help="Force upload even if it appears in Drive.")
        parser.add_argument("--verbose", action="store_true", help="Enable debug logging.")
        parser.add_argument("--cookies-from-browser", type=str, help="Browser to extract cookies from (e.g. chrome, firefox, edge, brave)")
        parser.add_argument("--cookies", type=str, help="Path to a cookies.txt file")
        
        args, _ = parser.parse_known_args()
        self.dry_run = args.dry_run
        self.target_playlist = args.playlist
        self.force = args.force
        self.verbose = args.verbose
        self.cookies_from_browser = getattr(args, "cookies_from_browser", None)
        self.cookies = getattr(args, "cookies", None)

config = Config()
