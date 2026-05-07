import io
import uuid
from datetime import timedelta
from typing import Optional, Tuple
from minio import Minio
from minio.error import S3Error
from app.core.config import settings


class FileStorageService:
    def __init__(self):
        self.client = Minio(
            settings.MINIO_SERVER,
            access_key=settings.MINIO_ACCESS_KEY,
            secret_key=settings.MINIO_SECRET_KEY,
            secure=settings.MINIO_SECURE
        )
        self.bucket = settings.MINIO_BUCKET
        self._ensure_bucket_exists()
    
    def _ensure_bucket_exists(self):
        try:
            if not self.client.bucket_exists(self.bucket):
                self.client.make_bucket(self.bucket)
        except S3Error as e:
            raise Exception(f"Failed to create bucket: {e}")
    
    def upload_file(
        self, 
        file_content: bytes, 
        file_name: str, 
        content_type: str
    ) -> Tuple[str, str]:
        file_id = str(uuid.uuid4())
        file_extension = file_name.split('.')[-1] if '.' in file_name else ''
        object_name = f"{file_id}.{file_extension}" if file_extension else file_id
        
        try:
            self.client.put_object(
                bucket_name=self.bucket,
                object_name=object_name,
                data=io.BytesIO(file_content),
                length=len(file_content),
                content_type=content_type
            )
            
            file_url = self.get_file_url(object_name)
            return file_id, file_url
        except S3Error as e:
            raise Exception(f"Failed to upload file: {e}")
    
    def get_file_url(self, object_name: str, expires: int = 86400) -> str:
        try:
            return self.client.presigned_get_object(
                bucket_name=self.bucket,
                object_name=object_name,
                expires=timedelta(seconds=expires)
            )
        except S3Error as e:
            raise Exception(f"Failed to get file URL: {e}")
    
    def download_file(self, file_id: str) -> bytes:
        try:
            response = self.client.get_object(
                bucket_name=self.bucket,
                object_name=file_id
            )
            return response.read()
        except S3Error as e:
            raise Exception(f"Failed to download file: {e}")
        finally:
            response.close()
            response.release_conn()
    
    def delete_file(self, file_id: str) -> bool:
        try:
            self.client.remove_object(
                bucket_name=self.bucket,
                object_name=file_id
            )
            return True
        except S3Error as e:
            raise Exception(f"Failed to delete file: {e}")
    
    def get_object_name_from_file_id(self, file_id: str, original_file_name: str) -> str:
        file_extension = original_file_name.split('.')[-1] if '.' in original_file_name else ''
        return f"{file_id}.{file_extension}" if file_extension else file_id


file_storage_service = FileStorageService()
