import os
import time
from pathlib import Path
from typing import List, Optional
from tqdm import tqdm

from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

from core.interfaces import StorageInterface
from core.models import StorageFile
from utils.logger import logger
from utils.config import config

import threading

thread_local = threading.local()

try:
    from google.colab import auth as colab_auth
    from google.auth import default as colab_default
    IN_COLAB = True
except ImportError:
    IN_COLAB = False

class GoogleDriveStorage(StorageInterface):
    """Google Drive implementation of the StorageInterface."""
    
    SCOPES = ['https://www.googleapis.com/auth/drive']
    
    def __init__(self):
        self.creds = None
        
    def _get_service(self):
        if not hasattr(thread_local, "service"):
            if self.creds:
                thread_local.service = build('drive', 'v3', credentials=self.creds)
            else:
                return None
        return thread_local.service
        
    def authenticate(self) -> bool:
        if IN_COLAB:
            logger.info("Colab environment detected. Fetching Colab credentials...")
            # We fetch default credentials directly. 
            # authenticate_user() must be run in the notebook cell beforehand.
            creds, _ = colab_default()
            self.creds = creds
            return self._get_service() is not None

        logger.info("Local environment detected. Using credentials.json...")
        creds = None
        token_path = config.base_dir / 'token.json'
        credentials_path = config.base_dir / 'credentials.json'

        if token_path.exists():
            creds = Credentials.from_authorized_user_file(str(token_path), self.SCOPES)
            
        if not creds or not creds.valid:
            if creds and creds.expired and creds.refresh_token:
                try:
                    creds.refresh(Request())
                except Exception as e:
                    logger.error(f"Error refreshing token: {e}")
                    creds = None

            if not creds:
                if not credentials_path.exists():
                    logger.error("credentials.json not found! Please download it from Google Cloud Console.")
                    return False
                    
                flow = InstalledAppFlow.from_client_secrets_file(
                    str(credentials_path), self.SCOPES)
                creds = flow.run_local_server(port=0)
                
            with open(token_path, 'w') as token:
                token.write(creds.to_json())

        self.creds = creds
        return self._get_service() is not None

    def list_files(self, folder_id: str) -> List[StorageFile]:
        service = self._get_service()
        if not service:
            logger.error("Drive service not authenticated.")
            return []
            
        files = []
        page_token = None
        
        logger.info(f"Scanning Drive folder: {folder_id}")
        
        try:
            while True:
                response = service.files().list(
                    q=f"'{folder_id}' in parents and trashed = false",
                    spaces='drive',
                    fields='nextPageToken, files(id, name)',
                    pageToken=page_token,
                    pageSize=1000
                ).execute()
                
                for file_info in response.get('files', []):
                    files.append(StorageFile(id=file_info['id'], name=file_info['name']))
                    
                page_token = response.get('nextPageToken', None)
                if page_token is None:
                    break
        except Exception as e:
            logger.error(f"Error listing files in folder {folder_id}: {e}")
            
        logger.info(f"Found {len(files)} files in Drive.")
        return files

    def get_or_create_folder(self, folder_name: str, parent_folder_id: str) -> Optional[str]:
        service = self._get_service()
        if not service:
            logger.error("Drive service not authenticated.")
            return None
            
        try:
            # 1. Search for existing folder (Case Insensitive)
            query = f"'{parent_folder_id}' in parents and mimeType='application/vnd.google-apps.folder' and trashed=false"
            page_token = None
            found_id = None
            found_name = None
            
            while True:
                response = service.files().list(
                    q=query,
                    spaces='drive',
                    fields='nextPageToken, files(id, name)',
                    pageToken=page_token,
                    pageSize=1000
                ).execute()
                
                for f in response.get('files', []):
                    if f['name'].strip().lower() == folder_name.strip().lower():
                        found_id = f['id']
                        found_name = f['name']
                        break
                        
                if found_id:
                    break
                    
                page_token = response.get('nextPageToken', None)
                if page_token is None:
                    break
            
            if found_id:
                logger.info(f"Found existing Drive folder '{found_name}' (ID: {found_id})")
                return found_id
                
            # 2. Create new folder
            logger.info(f"Drive folder '{folder_name}' not found. Creating it...")
            folder_metadata = {
                'name': folder_name,
                'mimeType': 'application/vnd.google-apps.folder',
                'parents': [parent_folder_id]
            }
            folder = service.files().create(body=folder_metadata, fields='id').execute()
            logger.info(f"Created new Drive folder '{folder_name}' (ID: {folder.get('id')})")
            return folder.get('id')
            
        except Exception as e:
            logger.error(f"Error getting or creating folder '{folder_name}': {e}")
            return None

    def upload_file(self, file_path: Path, folder_id: str) -> Optional[str]:
        service = self._get_service()
        if not service:
            logger.error("Drive service not authenticated.")
            return None

        if not file_path.exists():
            logger.error(f"File not found: {file_path}")
            return None

        file_size = os.path.getsize(file_path)
        filename = file_path.name
        
        file_metadata = {
            'name': filename,
            'parents': [folder_id]
        }
        
        media = MediaFileUpload(str(file_path), mimetype='video/mp4', resumable=True, chunksize=2*1024*1024)
        request = service.files().create(body=file_metadata, media_body=media, fields='id')
        
        response = None
        retries = 0
        max_retries = 3
        
        logger.info(f"Uploading {filename}...")
        
        desc = f"UP {filename[:30]}..." if len(filename) > 30 else f"UP {filename}"
        with tqdm(total=file_size, unit='B', unit_scale=True, desc=desc, leave=False) as pbar:
            while response is None:
                try:
                    status, response = request.next_chunk()
                    if status:
                        pbar.n = status.resumable_progress
                        pbar.refresh()
                except Exception as e:
                    logger.error(f"Error uploading {filename}: {e}")
                    retries += 1
                    if retries > max_retries:
                        logger.error(f"Max retries reached for {filename}. Upload failed.")
                        return None
                    logger.info(f"Retrying in {2**retries} seconds...")
                    time.sleep(2**retries)
                    
            pbar.n = file_size
            pbar.refresh()
            
        if response and 'id' in response:
            logger.info(f"Upload complete: {filename} (ID: {response['id']})")
            return response['id']
            
        return None
