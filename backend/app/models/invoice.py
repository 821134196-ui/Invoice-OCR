import uuid
from datetime import datetime
from decimal import Decimal
from typing import Optional
from sqlalchemy import String, DateTime, Numeric, ForeignKey, Text, Boolean, Index
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.core.database import Base


class Invoice(Base):
    __tablename__ = "invoices"
    
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    invoice_code: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    invoice_number: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    invoice_date: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    
    buyer_name: Mapped[str] = mapped_column(String(200), nullable=True)
    buyer_tax_number: Mapped[str] = mapped_column(String(50), nullable=True)
    buyer_address_phone: Mapped[str] = mapped_column(String(200), nullable=True)
    buyer_bank_account: Mapped[str] = mapped_column(String(200), nullable=True)
    
    seller_name: Mapped[str] = mapped_column(String(200), nullable=True)
    seller_tax_number: Mapped[str] = mapped_column(String(50), nullable=True)
    seller_address_phone: Mapped[str] = mapped_column(String(200), nullable=True)
    seller_bank_account: Mapped[str] = mapped_column(String(200), nullable=True)
    
    amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False, default=0)
    tax_amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False, default=0)
    total_amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False, default=0)
    tax_rate: Mapped[Decimal] = mapped_column(Numeric(5, 2), nullable=True)
    
    invoice_type: Mapped[str] = mapped_column(String(50), nullable=True)
    invoice_category: Mapped[str] = mapped_column(String(50), nullable=True)
    
    remark: Mapped[str] = mapped_column(Text, nullable=True)
    
    original_file_id: Mapped[str] = mapped_column(String(100), nullable=True)
    original_file_name: Mapped[str] = mapped_column(String(200), nullable=True)
    original_file_url: Mapped[str] = mapped_column(Text, nullable=True)
    
    is_duplicate: Mapped[bool] = mapped_column(Boolean, default=False, index=True)
    is_verified: Mapped[bool] = mapped_column(Boolean, default=False)
    verification_status: Mapped[str] = mapped_column(String(50), nullable=True)
    
    recognition_accuracy: Mapped[Decimal] = mapped_column(Numeric(5, 2), nullable=True)
    recognition_time_ms: Mapped[int] = mapped_column(nullable=True)
    
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, index=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    items: Mapped[list["InvoiceItem"]] = relationship(
        "InvoiceItem", 
        back_populates="invoice",
        cascade="all, delete-orphan"
    )
    
    __table_args__ = (
        Index('ix_invoice_code_number', 'invoice_code', 'invoice_number', unique=False),
        Index('ix_invoice_date', 'invoice_date'),
        Index('ix_seller_tax_number', 'seller_tax_number'),
        Index('ix_created_at', 'created_at'),
    )
    
    def __repr__(self):
        return f"<Invoice(id={self.id}, code={self.invoice_code}, number={self.invoice_number})>"


class InvoiceItem(Base):
    __tablename__ = "invoice_items"
    
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    invoice_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), 
        ForeignKey("invoices.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    
    line_number: Mapped[int] = mapped_column(nullable=False)
    item_name: Mapped[str] = mapped_column(String(200), nullable=True)
    specification: Mapped[str] = mapped_column(String(100), nullable=True)
    unit: Mapped[str] = mapped_column(String(50), nullable=True)
    quantity: Mapped[Decimal] = mapped_column(Numeric(12, 4), nullable=True)
    unit_price: Mapped[Decimal] = mapped_column(Numeric(12, 6), nullable=True)
    amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False, default=0)
    tax_rate: Mapped[Decimal] = mapped_column(Numeric(5, 2), nullable=True)
    tax_amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False, default=0)
    
    item_bbox: Mapped[str] = mapped_column(String(100), nullable=True)
    
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    invoice: Mapped["Invoice"] = relationship("Invoice", back_populates="items")
    
    def __repr__(self):
        return f"<InvoiceItem(id={self.id}, item_name={self.item_name})>"


class RecognitionHistory(Base):
    __tablename__ = "recognition_history"
    
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    invoice_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), 
        ForeignKey("invoices.id", ondelete="SET NULL"),
        nullable=True,
        index=True
    )
    
    task_id: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    file_name: Mapped[str] = mapped_column(String(200), nullable=True)
    
    status: Mapped[str] = mapped_column(String(50), nullable=False)
    error_message: Mapped[str] = mapped_column(Text, nullable=True)
    
    recognition_time_ms: Mapped[int] = mapped_column(nullable=True)
    accuracy: Mapped[Decimal] = mapped_column(Numeric(5, 2), nullable=True)
    
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, index=True)
    completed_at: Mapped[datetime] = mapped_column(DateTime, nullable=True)
    
    def __repr__(self):
        return f"<RecognitionHistory(id={self.id}, task_id={self.task_id}, status={self.status})>"


class RecognitionStatistic(Base):
    __tablename__ = "recognition_statistics"
    
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    statistic_date: Mapped[datetime] = mapped_column(DateTime, nullable=False, index=True, unique=True)
    
    total_recognitions: Mapped[int] = mapped_column(nullable=False, default=0)
    successful_recognitions: Mapped[int] = mapped_column(nullable=False, default=0)
    failed_recognitions: Mapped[int] = mapped_column(nullable=False, default=0)
    
    total_fields: Mapped[int] = mapped_column(nullable=False, default=0)
    correct_fields: Mapped[int] = mapped_column(nullable=False, default=0)
    
    total_recognition_time_ms: Mapped[int] = mapped_column(nullable=False, default=0)
    
    duplicates_found: Mapped[int] = mapped_column(nullable=False, default=0)
    
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    @property
    def average_accuracy(self) -> float:
        if self.total_fields == 0:
            return 0.0
        return round(self.correct_fields / self.total_fields * 100, 2)
    
    @property
    def average_recognition_time_ms(self) -> float:
        if self.total_recognitions == 0:
            return 0.0
        return round(self.total_recognition_time_ms / self.total_recognitions, 2)
    
    def __repr__(self):
        return f"<RecognitionStatistic(id={self.id}, date={self.statistic_date})>"
