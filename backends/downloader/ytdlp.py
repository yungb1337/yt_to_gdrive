import os
import yt_dlp
from typing import List, Optional, Tuple
from pathlib import Path
from tqdm import tqdm

from core.interfaces import DownloaderInterface
from core.models import VideoMetadata
from utils.logger import logger
from utils.config import config
from utils.helpers import sanitize_filename

class TqdmProgressHook:
    def __init__(self):
        self.pbar = None
        self.current_video = ""

    def __call__(self, d):
        if d['status'] == 'downloading':
            filename = d.get('filename', '')
            if self.pbar is None or self.current_video != filename:
                if self.pbar:
                    self.pbar.close()
                self.current_video = filename
                total_bytes = d.get('total_bytes') or d.get('total_bytes_estimate')
                basename = os.path.basename(filename)
                desc = f"DL {basename[:30]}..." if len(basename) > 30 else f"DL {basename}"
                self.pbar = tqdm(total=total_bytes, unit='B', unit_scale=True, desc=desc, leave=False)
            
            downloaded = d.get('downloaded_bytes', 0)
            if self.pbar.total is None and (d.get('total_bytes') or d.get('total_bytes_estimate')):
                self.pbar.total = d.get('total_bytes') or d.get('total_bytes_estimate')
                
            self.pbar.n = downloaded
            self.pbar.refresh()
            
        elif d['status'] == 'finished':
            if self.pbar:
                self.pbar.n = self.pbar.total or d.get('downloaded_bytes', 0)
                self.pbar.close()
                self.pbar = None
        elif d['status'] == 'error':
            if self.pbar:
                self.pbar.close()
                self.pbar = None

class YtDlpDownloader(DownloaderInterface):
    """yt-dlp implementation of the DownloaderInterface."""
    
    def scan_playlist(self, playlist_url: str) -> Tuple[str, List[VideoMetadata]]:
        ydl_opts = {
            'extract_flat': True,
            'quiet': True,
            'no_warnings': True,
            'ignoreerrors': True,
        }
        
        if config.cookies_from_browser:
            ydl_opts['cookiesfrombrowser'] = (config.cookies_from_browser,)
        elif config.cookies:
            ydl_opts['cookiefile'] = config.cookies

        videos = []
        playlist_title = "Unknown Playlist"
        logger.info(f"Scanning playlist: {playlist_url}")
        
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            try:
                result = ydl.extract_info(playlist_url, download=False)
                if result:
                    playlist_title = result.get('title', 'Unknown Playlist')
                    if 'entries' in result:
                        for entry in result['entries']:
                            if entry and entry.get('id'):
                                videos.append(VideoMetadata(
                                    id=entry.get('id'),
                                    title=entry.get('title') or "Unknown",
                                    uploader=entry.get('uploader'),
                                    duration=entry.get('duration'),
                                    url=entry.get('url')
                                ))
                    elif result.get('id'):
                        videos.append(VideoMetadata(
                            id=result.get('id'),
                            title=result.get('title') or "Unknown",
                            uploader=result.get('uploader'),
                            duration=result.get('duration'),
                            url=result.get('webpage_url', playlist_url)
                        ))
            except Exception as e:
                logger.error(f"Error scanning playlist {playlist_url}: {e}")

        logger.info(f"Found {len(videos)} videos in '{playlist_title}'.")
        return (playlist_title, videos)

    def download_video(self, video_id: str, video_title: str) -> Optional[Path]:
        safe_title = sanitize_filename(video_title)
        output_template = str(config.downloads_dir / f"{safe_title} [{video_id}].%(ext)s")
        
        progress_hook = TqdmProgressHook()
        
        if config.audio_only:
            ydl_opts = {
                'format': 'bestaudio/best',
                'outtmpl': output_template,
                'quiet': True,
                'no_warnings': True,
                'progress_hooks': [progress_hook],
                'noprogress': True,
                'postprocessors': [{
                    'key': 'FFmpegExtractAudio',
                    'preferredcodec': 'mp3',
                    'preferredquality': '320',
                }],
            }
        else:
            if config.highest_res:
                format_str = 'bestvideo+bestaudio/best'
            else:
                format_str = 'bestvideo[height<=1080]+bestaudio/best[height<=1080]/best'
                
            ydl_opts = {
                'format': format_str,
                'outtmpl': output_template,
                'merge_output_format': 'mp4',
                'quiet': True,
                'no_warnings': True,
                'progress_hooks': [progress_hook],
                'noprogress': True,
            }
        
        if config.cookies_from_browser:
            ydl_opts['cookiesfrombrowser'] = (config.cookies_from_browser,)
        elif config.cookies:
            ydl_opts['cookiefile'] = config.cookies
            
        url = f"https://www.youtube.com/watch?v={video_id}"
        logger.info(f"Downloading {video_id}...")
        
        import time
        max_retries = 3
        for attempt in range(max_retries):
            try:
                with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                    info = ydl.extract_info(url, download=True)
                    ext = info.get('ext', 'mp4')
                    requested_downloads = info.get('requested_downloads')
                    if requested_downloads:
                        final_filename = requested_downloads[0].get('filepath')
                        return Path(final_filename)
                    else:
                        potential_file = config.downloads_dir / f"{safe_title} [{video_id}].{ext}"
                        if potential_file.exists():
                            return potential_file
                        for f in config.downloads_dir.iterdir():
                            if f.is_file() and f"[{video_id}]" in f.name:
                                return f
            except Exception as e:
                if "WinError 32" in str(e) and attempt < max_retries - 1:
                    logger.warning(f"File locked (WinError 32), retrying merge for {video_id} in {2**attempt}s...")
                    if progress_hook.pbar:
                        progress_hook.pbar.close()
                    time.sleep(2 ** attempt)
                    # Reset progress hook for retry
                    progress_hook = TqdmProgressHook()
                    ydl_opts['progress_hooks'] = [progress_hook]
                    continue
                
                logger.error(f"Failed to download {video_id}: {e}")
                if progress_hook.pbar:
                    progress_hook.pbar.close()
                return None
                
        return None
