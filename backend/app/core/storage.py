import os
import shutil
import tempfile
import logging
from abc import ABC, abstractmethod
from fastapi import UploadFile
from supabase import create_client, Client
from app.core.config import settings

logger = logging.getLogger("council_of_minds.storage")

class StorageProvider(ABC):
    @abstractmethod
    async def save(self, user_id: str, file: UploadFile, document_id: str, ext: str) -> str:
        """Saves file and returns a URI or path identifier."""
        pass

    @abstractmethod
    async def delete(self, file_uri: str) -> None:
        """Deletes the file from storage."""
        pass

    @abstractmethod
    async def get_local_path(self, file_uri: str) -> str:
        """
        Returns an absolute local file path for reading. 
        If remote, securely downloads to a temporary file.
        """
        pass

    @abstractmethod
    async def cleanup_local_path(self, file_uri: str, local_path: str) -> None:
        """Cleans up temporary file if it was downloaded."""
        pass

class LocalStorageProvider(StorageProvider):
    async def save(self, user_id: str, file: UploadFile, document_id: str, ext: str) -> str:
        user_upload_dir = os.path.join(settings.UPLOAD_DIR, user_id)
        os.makedirs(user_upload_dir, exist_ok=True)
        
        file_path = os.path.join(user_upload_dir, f"{document_id}.{ext}")
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
        
        logger.info(f"LocalStorageProvider: saved file to {file_path}")
        return file_path

    async def delete(self, file_uri: str) -> None:
        if os.path.exists(file_uri):
            os.remove(file_uri)
            logger.info(f"LocalStorageProvider: deleted file {file_uri}")
        else:
            logger.warning(f"LocalStorageProvider: file not found for deletion: {file_uri}")

    async def get_local_path(self, file_uri: str) -> str:
        # Local paths are already local
        return file_uri

    async def cleanup_local_path(self, file_uri: str, local_path: str) -> None:
        # Do not delete local persistence files
        pass

class SupabaseStorageProvider(StorageProvider):
    def __init__(self):
        self.supabase: Client = create_client(settings.SUPABASE_URL, settings.SUPABASE_SERVICE_ROLE_KEY)
        self.bucket = settings.SUPABASE_STORAGE_BUCKET

    async def save(self, user_id: str, file: UploadFile, document_id: str, ext: str) -> str:
        supabase_path = f"{user_id}/{document_id}.{ext}"
        
        # Read the file contents
        content = await file.read()
        
        try:
            # Upload to Supabase Storage
            res = self.supabase.storage.from_(self.bucket).upload(
                file=content,
                path=supabase_path,
                file_options={"content-type": file.content_type}
            )
            logger.info(f"SupabaseStorageProvider: successfully uploaded file to {supabase_path}")
            return f"supabase://{supabase_path}"
        except Exception as e:
            logger.error(f"SupabaseStorageProvider: failed to upload file {supabase_path}: {e}")
            raise

    async def delete(self, file_uri: str) -> None:
        if not file_uri.startswith("supabase://"):
            return
            
        supabase_path = file_uri.replace("supabase://", "")
        try:
            res = self.supabase.storage.from_(self.bucket).remove([supabase_path])
            logger.info(f"SupabaseStorageProvider: deleted file {supabase_path}")
        except Exception as e:
            logger.error(f"SupabaseStorageProvider: failed to delete file {supabase_path}: {e}")

    async def get_local_path(self, file_uri: str) -> str:
        if not file_uri.startswith("supabase://"):
            return file_uri
            
        supabase_path = file_uri.replace("supabase://", "")
        
        try:
            # Download file content as bytes
            res = self.supabase.storage.from_(self.bucket).download(supabase_path)
            
            # Create a temporary file with the correct extension so loaders parse it correctly
            ext = os.path.splitext(supabase_path)[1]
            temp_file = tempfile.NamedTemporaryFile(delete=False, suffix=ext)
            temp_file.write(res)
            temp_file.close()
            
            logger.info(f"SupabaseStorageProvider: downloaded {supabase_path} to temp file {temp_file.name}")
            return temp_file.name
        except Exception as e:
            logger.error(f"SupabaseStorageProvider: failed to download file {supabase_path}: {e}")
            raise

    async def cleanup_local_path(self, file_uri: str, local_path: str) -> None:
        if file_uri.startswith("supabase://") and os.path.exists(local_path):
            try:
                os.remove(local_path)
                logger.info(f"SupabaseStorageProvider: cleaned up temp file {local_path}")
            except Exception as e:
                logger.error(f"SupabaseStorageProvider: failed to cleanup temp file {local_path}: {e}")

def get_storage_provider() -> StorageProvider:
    """Factory to get the configured storage provider."""
    if settings.STORAGE_TYPE.lower() == "supabase":
        return SupabaseStorageProvider()
    return LocalStorageProvider()
