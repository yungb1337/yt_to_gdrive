import os
from typing import Dict
from core.interfaces import DownloaderInterface, StorageInterface
from core.planner import SyncPlanner
from utils.logger import logger
from utils.config import config
from utils.database import db

class SyncEngine:
    """Pure orchestration engine for synchronizing playlists to storage."""

    def __init__(self, downloader: DownloaderInterface, storage: StorageInterface):
        self.downloader = downloader
        self.storage = storage

    def run(self, playlists: Dict[str, str], drive_folders: Dict[str, str]):
        """Executes the sync operation across all configured playlists."""
        
        logger.info("Starting Synchronization Engine")
        
        if not self.storage.authenticate():
            logger.error("Failed to authenticate with storage backend. Exiting.")
            return

        for playlist_name, url in playlists.items():
            if config.target_playlist and config.target_playlist != playlist_name:
                continue
                
            folder_id = drive_folders.get(playlist_name)
            try:
                self._sync_playlist(playlist_name, url, folder_id)
            except Exception as e:
                logger.exception(f"Unexpected error syncing playlist {playlist_name}: {e}")
                
        logger.info("Sync complete.")

    def _sync_playlist(self, config_name: str, source_url: str, target_folder_id: str | None):
        logger.info(f"--- Starting sync for playlist mapped as '{config_name}' ---")
        
        # 1. Fetch from source
        playlist_title, source_videos = self.downloader.scan_playlist(source_url)
        if not source_videos:
            logger.warning(f"No videos found in playlist {config_name} or failed to fetch.")
            return

        # Resolve target folder ID dynamically if not hardcoded
        if not target_folder_id and config.parent_drive_folder_id:
            logger.info(f"Dynamically resolving Drive folder for '{playlist_title}'...")
            if hasattr(self.storage, 'get_or_create_folder'):
                target_folder_id = self.storage.get_or_create_folder(playlist_title, config.parent_drive_folder_id)
                
        if not target_folder_id:
            logger.warning(f"No target folder configured and no parent folder set for playlist '{playlist_title}'. Skipping.")
            return

        # 2. Fetch from target
        target_files = self.storage.list_files(target_folder_id)

        # 3. Create Plan
        plan = SyncPlanner.create_plan(playlist_title, source_videos, target_files)
        
        missing = plan.missing_videos
        
        if not missing:
            logger.info(f"Playlist {playlist_name} is already fully synced.")
            return

        logger.info(f"Missing {len(missing)} videos.")
        
        if config.dry_run:
            logger.info(f"[DRY-RUN] Would download and upload {len(missing)} videos.")
            return

        import concurrent.futures

        def process_video(video):
            try:
                logger.info(f"Processing missing video: {video.id} ({video.title})")
                
                # Download
                downloaded_path = self.downloader.download_video(video.id, video.title)
                if not downloaded_path:
                    logger.error(f"Skipping upload for {video.id} due to download failure.")
                    return
                    
                # Upload
                uploaded_file_id = self.storage.upload_file(downloaded_path, target_folder_id)
                if uploaded_file_id:
                    # Verify and update DB
                    logger.info(f"Successfully uploaded {video.id} to Storage.")
                    db.add_or_update_video(video.id, video.title, '', playlist_title, uploaded_file_id)
                    
                    # Clean up
                    if config.delete_local:
                        logger.info(f"Deleting local file: {downloaded_path.name}")
                        try:
                            os.remove(downloaded_path)
                        except Exception as e:
                            logger.error(f"Failed to delete {downloaded_path}: {e}")
                else:
                    logger.error(f"Failed to upload {video.id}. Local file kept.")
            except Exception as e:
                logger.exception(f"Unexpected error processing video {video.id}: {e}")

        workers = config.max_downloads
        if workers > 1 and len(missing) > 1:
            logger.info(f"Starting {workers} concurrent workers for downloading/uploading.")
            with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as executor:
                list(executor.map(process_video, missing))
        else:
            for video in missing:
                process_video(video)
