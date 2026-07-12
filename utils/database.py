import sqlite3
import datetime
from .config import config
from .logger import logger

class Database:
    def __init__(self):
        self.db_path = config.db_path
        self._init_db()

    def _get_connection(self):
        return sqlite3.connect(self.db_path)

    def _init_db(self):
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS videos (
                        video_id TEXT PRIMARY KEY,
                        title TEXT,
                        upload_date TEXT,
                        playlist_name TEXT,
                        last_synced TEXT,
                        drive_file_id TEXT
                    )
                ''')
                conn.commit()
        except sqlite3.Error as e:
            logger.error(f"Failed to initialize database: {e}")

    def add_or_update_video(self, video_id: str, title: str, upload_date: str, playlist_name: str, drive_file_id: str = None):
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                now = datetime.datetime.now().isoformat()
                
                # Check if exists
                cursor.execute('SELECT drive_file_id FROM videos WHERE video_id = ?', (video_id,))
                row = cursor.fetchone()
                
                if row:
                    # Update
                    current_drive_id = row[0]
                    new_drive_id = drive_file_id if drive_file_id else current_drive_id
                    cursor.execute('''
                        UPDATE videos
                        SET title = ?, upload_date = ?, playlist_name = ?, last_synced = ?, drive_file_id = ?
                        WHERE video_id = ?
                    ''', (title, upload_date, playlist_name, now, new_drive_id, video_id))
                else:
                    # Insert
                    cursor.execute('''
                        INSERT INTO videos (video_id, title, upload_date, playlist_name, last_synced, drive_file_id)
                        VALUES (?, ?, ?, ?, ?, ?)
                    ''', (video_id, title, upload_date, playlist_name, now, drive_file_id))
                    
                conn.commit()
        except sqlite3.Error as e:
            logger.error(f"Database error on add_or_update_video: {e}")

    def get_drive_file_id(self, video_id: str) -> str | None:
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute('SELECT drive_file_id FROM videos WHERE video_id = ?', (video_id,))
                row = cursor.fetchone()
                if row and row[0]:
                    return row[0]
        except sqlite3.Error as e:
            logger.error(f"Database error on get_drive_file_id: {e}")
        return None

db = Database()
