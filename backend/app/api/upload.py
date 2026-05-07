from datetime import datetime
from typing import List
from fastapi import APIRouter, Depends, File, UploadFile, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.core.config import settings
from app.schemas.invoice import (
    BatchUploadResponse,
    RecognitionTaskResponse,
    RecognitionResultResponse
)
from app.services.invoice_service import InvoiceService
from app.services.file_storage import file_storage_service
from app.tasks.ocr_tasks import process_invoice_ocr

router = APIRouter(prefix="/upload", tags=["upload"])


def validate_file(file: UploadFile) -> bool:
    if file.content_type not in settings.SUPPORTED_FILE_TYPES:
        return False
    return True


@router.post("/", response_model=BatchUploadResponse)
async def upload_invoices(
    files: List[UploadFile] = File(...),
    db: AsyncSession = Depends(get_db)
):
    if not files:
        raise HTTPException(status_code=400, detail="No files uploaded")
    
    task_ids = []
    invoice_service = InvoiceService(db)
    
    for file in files:
        if not validate_file(file):
            raise HTTPException(
                status_code=400, 
                detail=f"Unsupported file type: {file.content_type}. "
                       f"Supported types: {settings.SUPPORTED_FILE_TYPES}"
            )
        
        file_content = await file.read()
        
        if len(file_content) > settings.MAX_FILE_SIZE:
            raise HTTPException(
                status_code=400,
                detail=f"File {file.filename} exceeds maximum size of "
                       f"{settings.MAX_FILE_SIZE / 1024 / 1024}MB"
            )
        
        try:
            file_id, file_url = file_storage_service.upload_file(
                file_content=file_content,
                file_name=file.filename,
                content_type=file.content_type
            )
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Failed to store file: {str(e)}")
        
        task = process_invoice_ocr.delay(
            file_id=file_id,
            file_name=file.filename,
            file_url=file_url,
            content_type=file.content_type
        )
        
        await invoice_service.create_recognition_history(
            task_id=task.id,
            file_name=file.filename
        )
        
        task_ids.append(task.id)
    
    return BatchUploadResponse(
        task_ids=task_ids,
        total_files=len(files)
    )


@router.get("/task/{task_id}", response_model=RecognitionTaskResponse)
async def get_task_status(
    task_id: str,
    db: AsyncSession = Depends(get_db)
):
    invoice_service = InvoiceService(db)
    
    stmt = invoice_service.db.execute(
        "SELECT * FROM recognition_history WHERE task_id = :task_id",
        {"task_id": task_id}
    )
    
    from app.models.invoice import RecognitionHistory
    from sqlalchemy import select
    
    result = await invoice_service.db.execute(
        select(RecognitionHistory).where(RecognitionHistory.task_id == task_id)
    )
    history = result.scalar_one_or_none()
    
    if not history:
        raise HTTPException(status_code=404, detail="Task not found")
    
    return RecognitionTaskResponse(
        task_id=task_id,
        status=history.status,
        file_name=history.file_name,
        created_at=history.created_at
    )


@router.get("/result/{task_id}", response_model=RecognitionResultResponse)
async def get_recognition_result(
    task_id: str,
    db: AsyncSession = Depends(get_db)
):
    from celery.result import AsyncResult
    from app.tasks.celery_app import celery_app
    
    task_result = AsyncResult(task_id, app=celery_app)
    
    invoice_service = InvoiceService(db)
    
    if task_result.state == "PENDING":
        return RecognitionResultResponse(
            task_id=task_id,
            status="PENDING"
        )
    
    elif task_result.state == "STARTED":
        return RecognitionResultResponse(
            task_id=task_id,
            status="PROCESSING"
        )
    
    elif task_result.state == "SUCCESS":
        result_data = task_result.result
        
        invoice = None
        if result_data.get("invoice_id"):
            from uuid import UUID
            invoice = await invoice_service.get_invoice_by_id(
                UUID(result_data["invoice_id"])
            )
        
        return RecognitionResultResponse(
            task_id=task_id,
            status="SUCCESS",
            invoice=invoice,
            recognition_time_ms=result_data.get("recognition_time_ms")
        )
    
    elif task_result.state == "FAILURE":
        return RecognitionResultResponse(
            task_id=task_id,
            status="FAILED",
            error_message=str(task_result.info)
        )
    
    else:
        return RecognitionResultResponse(
            task_id=task_id,
            status=task_result.state
        )
