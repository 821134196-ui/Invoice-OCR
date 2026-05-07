from datetime import datetime, date
from decimal import Decimal
from typing import List, Optional, Tuple
from uuid import UUID
from sqlalchemy import select, func, and_
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from app.models.invoice import Invoice, InvoiceItem, RecognitionHistory, RecognitionStatistic
from app.schemas.invoice import InvoiceCreate, InvoiceUpdate


class InvoiceService:
    def __init__(self, db: AsyncSession):
        self.db = db
    
    async def check_duplicate(
        self, 
        invoice_code: str, 
        invoice_number: str
    ) -> Tuple[bool, Optional[Invoice]]:
        stmt = select(Invoice).where(
            and_(
                Invoice.invoice_code == invoice_code,
                Invoice.invoice_number == invoice_number
            )
        )
        result = await self.db.execute(stmt)
        existing_invoice = result.scalar_one_or_none()
        
        return existing_invoice is not None, existing_invoice
    
    async def create_invoice(
        self, 
        invoice_data: InvoiceCreate,
        original_file_id: Optional[str] = None,
        original_file_name: Optional[str] = None,
        original_file_url: Optional[str] = None
    ) -> Invoice:
        is_duplicate, existing_invoice = await self.check_duplicate(
            invoice_data.invoice_code or "",
            invoice_data.invoice_number or ""
        )
        
        invoice = Invoice(
            invoice_code=invoice_data.invoice_code,
            invoice_number=invoice_data.invoice_number,
            invoice_date=invoice_data.invoice_date,
            buyer_name=invoice_data.buyer_name,
            buyer_tax_number=invoice_data.buyer_tax_number,
            buyer_address_phone=invoice_data.buyer_address_phone,
            buyer_bank_account=invoice_data.buyer_bank_account,
            seller_name=invoice_data.seller_name,
            seller_tax_number=invoice_data.seller_tax_number,
            seller_address_phone=invoice_data.seller_address_phone,
            seller_bank_account=invoice_data.seller_bank_account,
            amount=invoice_data.amount or Decimal('0'),
            tax_amount=invoice_data.tax_amount or Decimal('0'),
            total_amount=invoice_data.total_amount or Decimal('0'),
            tax_rate=invoice_data.tax_rate,
            invoice_type=invoice_data.invoice_type,
            invoice_category=invoice_data.invoice_category,
            remark=invoice_data.remark,
            original_file_id=original_file_id,
            original_file_name=original_file_name,
            original_file_url=original_file_url,
            is_duplicate=is_duplicate
        )
        
        self.db.add(invoice)
        
        if invoice_data.items:
            for item_data in invoice_data.items:
                item = InvoiceItem(
                    line_number=item_data.line_number,
                    item_name=item_data.item_name,
                    specification=item_data.specification,
                    unit=item_data.unit,
                    quantity=item_data.quantity,
                    unit_price=item_data.unit_price,
                    amount=item_data.amount,
                    tax_rate=item_data.tax_rate,
                    tax_amount=item_data.tax_amount,
                    item_bbox=item_data.item_bbox
                )
                invoice.items.append(item)
        
        await self.db.commit()
        await self.db.refresh(invoice)

        if is_duplicate:
            await self._increment_duplicate_statistic()

        return invoice
    
    async def get_invoice_by_id(self, invoice_id: UUID) -> Optional[Invoice]:
        stmt = select(Invoice).options(
            selectinload(Invoice.items)
        ).where(Invoice.id == invoice_id)
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()
    
    async def update_invoice(
        self, 
        invoice_id: UUID, 
        update_data: InvoiceUpdate
    ) -> Optional[Invoice]:
        invoice = await self.get_invoice_by_id(invoice_id)
        if not invoice:
            return None
        
        update_dict = update_data.model_dump(exclude_unset=True)
        for key, value in update_dict.items():
            setattr(invoice, key, value)
        
        await self.db.commit()
        await self.db.refresh(invoice)
        return invoice
    
    async def list_invoices(
        self,
        page: int = 1,
        page_size: int = 20,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        seller_tax_number: Optional[str] = None,
        min_amount: Optional[Decimal] = None,
        max_amount: Optional[Decimal] = None,
        is_duplicate: Optional[bool] = None
    ) -> Tuple[List[Invoice], int]:
        stmt = select(Invoice)
        count_stmt = select(func.count(Invoice.id))
        
        conditions = []
        
        if start_date:
            conditions.append(Invoice.created_at >= start_date)
        if end_date:
            conditions.append(Invoice.created_at <= end_date)
        if seller_tax_number:
            conditions.append(Invoice.seller_tax_number == seller_tax_number)
        if min_amount is not None:
            conditions.append(Invoice.total_amount >= min_amount)
        if max_amount is not None:
            conditions.append(Invoice.total_amount <= max_amount)
        if is_duplicate is not None:
            conditions.append(Invoice.is_duplicate == is_duplicate)
        
        if conditions:
            stmt = stmt.where(and_(*conditions))
            count_stmt = count_stmt.where(and_(*conditions))
        
        count_result = await self.db.execute(count_stmt)
        total = count_result.scalar() or 0
        
        stmt = stmt.order_by(Invoice.created_at.desc())
        stmt = stmt.offset((page - 1) * page_size).limit(page_size)
        stmt = stmt.options(selectinload(Invoice.items))
        
        result = await self.db.execute(stmt)
        invoices = list(result.scalars().unique().all())
        
        return invoices, total
    
    async def create_recognition_history(
        self,
        task_id: str,
        file_name: Optional[str] = None,
        invoice_id: Optional[UUID] = None
    ) -> RecognitionHistory:
        history = RecognitionHistory(
            task_id=task_id,
            file_name=file_name,
            invoice_id=invoice_id,
            status="PENDING"
        )
        self.db.add(history)
        await self.db.commit()
        await self.db.refresh(history)
        return history
    
    async def update_recognition_history(
        self,
        task_id: str,
        status: str,
        error_message: Optional[str] = None,
        invoice_id: Optional[UUID] = None,
        recognition_time_ms: Optional[int] = None,
        accuracy: Optional[Decimal] = None
    ) -> Optional[RecognitionHistory]:
        stmt = select(RecognitionHistory).where(RecognitionHistory.task_id == task_id)
        result = await self.db.execute(stmt)
        history = result.scalar_one_or_none()
        
        if not history:
            return None
        
        history.status = status
        if error_message:
            history.error_message = error_message
        if invoice_id:
            history.invoice_id = invoice_id
        if recognition_time_ms:
            history.recognition_time_ms = recognition_time_ms
        if accuracy:
            history.accuracy = accuracy
        if status in ["SUCCESS", "FAILED"]:
            history.completed_at = datetime.utcnow()
        
        await self.db.commit()
        await self.db.refresh(history)
        
        await self._update_daily_statistics(
            status=status,
            recognition_time_ms=recognition_time_ms,
            accuracy=accuracy
        )
        
        return history
    
    async def _increment_duplicate_statistic(self):
        today = date.today()
        today_datetime = datetime.combine(today, datetime.min.time())
        
        stmt = select(RecognitionStatistic).where(
            RecognitionStatistic.statistic_date == today_datetime
        )
        result = await self.db.execute(stmt)
        statistic = result.scalar_one_or_none()
        
        if not statistic:
            statistic = RecognitionStatistic(
                statistic_date=today_datetime,
                total_recognitions=0,
                successful_recognitions=0,
                failed_recognitions=0,
                total_fields=0,
                correct_fields=0,
                total_recognition_time_ms=0,
                duplicates_found=0,
            )
            self.db.add(statistic)
        
        statistic.duplicates_found = (statistic.duplicates_found or 0) + 1
        await self.db.commit()

    async def _update_daily_statistics(
        self,
        status: str,
        recognition_time_ms: Optional[int],
        accuracy: Optional[Decimal]
    ):
        today = date.today()
        today_datetime = datetime.combine(today, datetime.min.time())
        
        stmt = select(RecognitionStatistic).where(
            RecognitionStatistic.statistic_date == today_datetime
        )
        result = await self.db.execute(stmt)
        statistic = result.scalar_one_or_none()
        
        if not statistic:
            statistic = RecognitionStatistic(
                statistic_date=today_datetime,
                total_recognitions=0,
                successful_recognitions=0,
                failed_recognitions=0,
                total_fields=0,
                correct_fields=0,
                total_recognition_time_ms=0,
                duplicates_found=0,
            )
            self.db.add(statistic)
        
        statistic.total_recognitions = (statistic.total_recognitions or 0) + 1
        
        if status == "SUCCESS":
            statistic.successful_recognitions = (statistic.successful_recognitions or 0) + 1
            if recognition_time_ms:
                statistic.total_recognition_time_ms = (statistic.total_recognition_time_ms or 0) + recognition_time_ms
            if accuracy:
                statistic.total_fields = (statistic.total_fields or 0) + 10
                statistic.correct_fields = (statistic.correct_fields or 0) + int(accuracy * 10 / 100)
        else:
            statistic.failed_recognitions = (statistic.failed_recognitions or 0) + 1
        
        await self.db.commit()
    
    async def get_daily_statistics(
        self,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None
    ) -> List[RecognitionStatistic]:
        stmt = select(RecognitionStatistic)
        
        conditions = []
        if start_date:
            conditions.append(RecognitionStatistic.statistic_date >= start_date)
        if end_date:
            conditions.append(RecognitionStatistic.statistic_date <= end_date)
        
        if conditions:
            stmt = stmt.where(and_(*conditions))
        
        stmt = stmt.order_by(RecognitionStatistic.statistic_date.desc())
        
        result = await self.db.execute(stmt)
        return list(result.scalars().all())
    
    async def get_overall_statistics(
        self,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None
    ) -> dict:
        stmt = select(
            func.sum(RecognitionStatistic.total_recognitions).label('total_recognitions'),
            func.sum(RecognitionStatistic.successful_recognitions).label('successful_recognitions'),
            func.sum(RecognitionStatistic.failed_recognitions).label('failed_recognitions'),
            func.sum(RecognitionStatistic.total_fields).label('total_fields'),
            func.sum(RecognitionStatistic.correct_fields).label('correct_fields'),
            func.sum(RecognitionStatistic.total_recognition_time_ms).label('total_recognition_time_ms'),
            func.sum(RecognitionStatistic.duplicates_found).label('duplicates_found')
        )
        
        conditions = []
        if start_date:
            conditions.append(RecognitionStatistic.statistic_date >= start_date)
        if end_date:
            conditions.append(RecognitionStatistic.statistic_date <= end_date)
        
        if conditions:
            stmt = stmt.where(and_(*conditions))
        
        result = await self.db.execute(stmt)
        row = result.first()
        
        total_recognitions = row.total_recognitions or 0
        total_fields = row.total_fields or 0
        correct_fields = row.correct_fields or 0
        total_recognition_time_ms = row.total_recognition_time_ms or 0
        
        return {
            'total_recognitions': total_recognitions,
            'successful_recognitions': row.successful_recognitions or 0,
            'failed_recognitions': row.failed_recognitions or 0,
            'average_accuracy': (correct_fields / total_fields * 100) if total_fields > 0 else 0.0,
            'average_recognition_time_ms': (total_recognition_time_ms / total_recognitions) if total_recognitions > 0 else 0.0,
            'duplicates_found': row.duplicates_found or 0
        }
