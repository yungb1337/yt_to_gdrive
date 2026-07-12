from typing import List, Set
from core.models import VideoMetadata, StorageFile, SyncPlan
from utils.helpers import extract_youtube_id
from utils.logger import logger
from utils.config import config
from utils.database import db

class SyncPlanner:
    """Handles the logic of comparing source playlists and target storage."""

    @staticmethod
    def create_plan(playlist_name: str, source_videos: List[VideoMetadata], target_files: List[StorageFile]) -> SyncPlan:
        if not source_videos:
            return SyncPlan(missing_videos=[], already_synced_count=0)

        # 1. Map target files by extracted ID
        drive_video_ids: Set[str] = set()
        for f in target_files:
            vid_id = extract_youtube_id(f.name)
            if vid_id:
                drive_video_ids.add(vid_id)
                # Ensure the DB knows about this mapping
                source_match = next((v for v in source_videos if v.id == vid_id), None)
                if source_match:
                    db.add_or_update_video(vid_id, source_match.title, '', playlist_name, f.id)

        logger.info(f"Found {len(drive_video_ids)} valid YouTube videos in Drive folder.")

        # 2. Determine missing videos
        missing_videos = []
        already_synced = 0
        
        for video in source_videos:
            if video.id not in drive_video_ids or config.force:
                missing_videos.append(video)
            else:
                already_synced += 1

        return SyncPlan(missing_videos=missing_videos, already_synced_count=already_synced)
