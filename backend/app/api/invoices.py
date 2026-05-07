from datetime import datetime
from decimal import Decimal
from typing import List, Optional
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.schemas.invoice import (
    Invoice,
    InvoiceCreate,
    InvoiceUpdate,
    InvoiceListResponse,
    InvoiceWithItems,
    DuplicateCheckResponse
)
from app.services.invoice_service import InvoiceService

router = APIRouter(prefix="/invoices", tags=["invoices"])


@router.post("/", response_model=Invoice, status_code=201)
async def create_invoice(
    invoice_data: InvoiceCreate,
    db: AsyncSession = Depends(get_db)
):
    invoice_service = InvoiceService(db)
    invoice = await invoice_service.create_invoice(invoice_data)
    return invoice


@router.get("/{invoice_id}", response_model=InvoiceWithItems)
async def get_invoice(
    invoice_id: UUID,
    db: AsyncSession = Depends(get_db)
):
    invoice_service = InvoiceService(db)
    invoice = await invoice_service.get_invoice_by_id(invoice_id)
    if not invoice:
        raise HTTPException(status_code=404, detail="Invoice not found")
    return invoice


@router.put("/{invoice_id}", response_model=Invoice)
async def update_invoice(
    invoice_id: UUID,
    update_data: InvoiceUpdate,
    db: AsyncSession = Depends(get_db)
):
    invoice_service = InvoiceService(db)
    invoice = await invoice_service.update_invoice(invoice_id, update_data)
    if not invoice:
        raise HTTPException(status_code=404, detail="Invoice not found")
    return invoice


@router.get("/", response_model=InvoiceListResponse)
async def list_invoices(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    start_date: Optional[str] = Query(None),
    end_date: Optional[str] = Query(None),
    seller_tax_number: Optional[str] = Query(None),
    min_amount: Optional[Decimal] = Query(None),
    max_amount: Optional[Decimal] = Query(None),
    is_duplicate: Optional[bool] = Query(None),
    db: AsyncSession = Depends(get_db)
):
    start_datetime = None
    end_datetime = None
    
    if start_date:
        try:
            start_datetime = datetime.strptime(start_date, "%Y-%m-%d")
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid start_date format. Use YYYY-MM-DD")
    
    if end_date:
        try:
            end_datetime = datetime.strptime(end_date, "%Y-%m-%d")
            end_datetime = end_datetime.replace(hour=23, minute=59, second=59)
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid end_date format. Use YYYY-MM-DD")
    
    invoice_service = InvoiceService(db)
    invoices, total = await invoice_service.list_invoices(
        page=page,
        page_size=page_size,
        start_date=start_datetime,
        end_date=end_datetime,
        seller_tax_number=seller_tax_number,
        min_amount=min_amount,
        max_amount=max_amount,
        is_duplicate=is_duplicate
    )
    
    return InvoiceListResponse(
        total=total,
        page=page,
        page_size=page_size,
        items=invoices
    )


@router.get("/check-duplicate/{invoice_code}/{invoice_number}", response_model=DuplicateCheckResponse)
async def check_duplicate(
    invoice_code: str,
    invoice_number: str,
    db: AsyncSession = Depends(get_db)
):
    invoice_service = InvoiceService(db)
    is_duplicate, existing_invoice = await invoice_service.check_duplicate(
        invoice_code, 
        invoice_number
    )
    
    return DuplicateCheckResponse(
        is_duplicate=is_duplicate,
        existing_invoice=existing_invoice,
        message="Invoice already exists" if is_duplicate else "Invoice is new"
    )
