import sys
from utils.config import config
from utils.logger import logger
from core.engine import SyncEngine
from backends.downloader.ytdlp import YtDlpDownloader
from backends.storage.gdrive import GoogleDriveStorage

def main():
    if not config.playlists:
        logger.error("No playlists configured in .env under YOUTUBE_PLAYLISTS")
        sys.exit(1)
        
    if not config.drive_folders and not config.parent_drive_folder_id:
        logger.error("No Drive folders configured in .env under DRIVE_FOLDER_IDS, and no PARENT_DRIVE_FOLDER_ID set.")
        sys.exit(1)

    # Dependency Injection
    downloader = YtDlpDownloader()
    storage = GoogleDriveStorage()
    
    engine = SyncEngine(downloader=downloader, storage=storage)
    
    # Run Orchestration
    engine.run(playlists=config.playlists, drive_folders=config.drive_folders)

if __name__ == "__main__":
    main()
