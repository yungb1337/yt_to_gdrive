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
            logger.info(f"Playlist {playlist_title} is already fully synced.")
            return

        logger.info(f"Missing {len(missing)} videos.")
        
        if config.dry_run:
            logger.info(f"[DRY-RUN] Would download and upload {len(missing)} videos.")
            return

        import queue
        import threading
        import concurrent.futures

        # Maxsize prevents downloading too fast if upload is slow (saves disk space)
        upload_queue = queue.Queue(maxsize=10)
        
        def downloader_worker(video):
            try:
                logger.info(f"Processing missing video: {video.id} ({video.title})")
                downloaded_path = self.downloader.download_video(video.id, video.title)
                if not downloaded_path:
                    logger.error(f"Skipping upload for {video.id} due to download failure.")
                    return
                upload_queue.put((video, downloaded_path))
            except Exception as e:
                logger.exception(f"Unexpected error downloading video {video.id}: {e}")

        def uploader_worker():
            while True:
                item = upload_queue.get()
                if item is None:
                    upload_queue.task_done()
                    break
                video, downloaded_path = item
                try:
                    uploaded_file_id = self.storage.upload_file(downloaded_path, target_folder_id)
                    if uploaded_file_id:
                        logger.info(f"Successfully uploaded {video.id} to Storage.")
                        db.add_or_update_video(video.id, video.title, '', playlist_title, uploaded_file_id)
                        if config.delete_local:
                            logger.info(f"Deleting local file: {downloaded_path.name}")
                            try:
                                os.remove(downloaded_path)
                            except Exception as e:
                                logger.error(f"Failed to delete {downloaded_path}: {e}")
                    else:
                        logger.error(f"Failed to upload {video.id}. Local file kept.")
                except Exception as e:
                    logger.exception(f"Unexpected error uploading video {video.id}: {e}")
                finally:
                    upload_queue.task_done()

        workers = config.max_downloads
        logger.info(f"Starting Pipeline with {workers} downloader(s) and 1 uploader.")
        
        # Start dedicated uploader thread
        up_thread = threading.Thread(target=uploader_worker, daemon=True)
        up_thread.start()
        
        # Start downloaders
        if workers > 1:
            with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as executor:
                list(executor.map(downloader_worker, missing))
        else:
            for video in missing:
                downloader_worker(video)
                
        # Signal uploader to stop and wait for it to finish
        upload_queue.put(None)
        up_thread.join()
