from datetime import datetime
from decimal import Decimal
from typing import Optional, List, Annotated
from uuid import UUID
from pydantic import BaseModel, Field, ConfigDict, PlainSerializer
from pydantic.alias_generators import to_camel
from functools import partial

DecimalToFloat = Annotated[Decimal, PlainSerializer(float, return_type=float)]

class CamelCaseBaseModel(BaseModel):
    model_config = ConfigDict(
        alias_generator=to_camel,
        populate_by_name=True,
        from_attributes=True,
    )


class InvoiceItemBase(CamelCaseBaseModel):
    line_number: int = Field(..., description="行号")
    item_name: Optional[str] = Field(None, description="商品名称")
    specification: Optional[str] = Field(None, description="规格型号")
    unit: Optional[str] = Field(None, description="单位")
    quantity: Optional[DecimalToFloat] = Field(None, description="数量")
    unit_price: Optional[DecimalToFloat] = Field(None, description="单价")
    amount: DecimalToFloat = Field(..., description="金额")
    tax_rate: Optional[DecimalToFloat] = Field(None, description="税率")
    tax_amount: DecimalToFloat = Field(..., description="税额")
    item_bbox: Optional[str] = Field(None, description="字段在图像中的位置")


class InvoiceItemCreate(InvoiceItemBase):
    pass


class InvoiceItemUpdate(CamelCaseBaseModel):
    line_number: Optional[int] = None
    item_name: Optional[str] = None
    specification: Optional[str] = None
    unit: Optional[str] = None
    quantity: Optional[DecimalToFloat] = None
    unit_price: Optional[DecimalToFloat] = None
    amount: Optional[DecimalToFloat] = None
    tax_rate: Optional[DecimalToFloat] = None
    tax_amount: Optional[DecimalToFloat] = None


class InvoiceItem(InvoiceItemBase):
    id: UUID
    invoice_id: UUID
    created_at: datetime
    updated_at: datetime


class InvoiceBase(CamelCaseBaseModel):
    invoice_code: Optional[str] = Field(None, description="发票代码")
    invoice_number: Optional[str] = Field(None, description="发票号码")
    invoice_date: Optional[datetime] = Field(None, description="开票日期")
    
    buyer_name: Optional[str] = Field(None, description="购买方名称")
    buyer_tax_number: Optional[str] = Field(None, description="购买方税号")
    buyer_address_phone: Optional[str] = Field(None, description="购买方地址电话")
    buyer_bank_account: Optional[str] = Field(None, description="购买方开户行及账号")
    
    seller_name: Optional[str] = Field(None, description="销售方名称")
    seller_tax_number: Optional[str] = Field(None, description="销售方税号")
    seller_address_phone: Optional[str] = Field(None, description="销售方地址电话")
    seller_bank_account: Optional[str] = Field(None, description="销售方开户行及账号")
    
    amount: Optional[DecimalToFloat] = Field(None, description="不含税金额")
    tax_amount: Optional[DecimalToFloat] = Field(None, description="税额")
    total_amount: Optional[DecimalToFloat] = Field(None, description="价税合计")
    tax_rate: Optional[DecimalToFloat] = Field(None, description="税率")
    
    invoice_type: Optional[str] = Field(None, description="发票类型")
    invoice_category: Optional[str] = Field(None, description="发票种类")
    
    remark: Optional[str] = Field(None, description="备注")


class InvoiceCreate(InvoiceBase):
    items: Optional[List[InvoiceItemCreate]] = Field(None, description="商品明细")


class InvoiceUpdate(InvoiceBase):
    is_verified: Optional[bool] = None
    verification_status: Optional[str] = None


class Invoice(InvoiceBase):
    id: UUID
    
    original_file_id: Optional[str] = None
    original_file_name: Optional[str] = None
    original_file_url: Optional[str] = None
    
    is_duplicate: bool = False
    is_verified: bool = False
    verification_status: Optional[str] = None
    
    recognition_accuracy: Optional[DecimalToFloat] = None
    recognition_time_ms: Optional[int] = None
    
    created_at: datetime
    updated_at: datetime
    
    items: List[InvoiceItem] = []


class InvoiceWithItems(Invoice):
    items: List[InvoiceItem] = []


class InvoiceListResponse(CamelCaseBaseModel):
    total: int
    page: int
    page_size: int
    items: List[Invoice]


class RecognitionTaskResponse(CamelCaseBaseModel):
    task_id: str
    status: str
    file_name: Optional[str] = None
    created_at: datetime


class RecognitionResultResponse(CamelCaseBaseModel):
    task_id: str
    status: str
    invoice: Optional[InvoiceWithItems] = None
    error_message: Optional[str] = None
    recognition_time_ms: Optional[int] = None


class BatchUploadResponse(CamelCaseBaseModel):
    task_ids: List[str]
    total_files: int


class ExportRequest(CamelCaseBaseModel):
    invoice_ids: List[UUID]
    format: str = Field(..., pattern="^(excel|csv|json)$")


class StatisticsResponse(CamelCaseBaseModel):
    total_recognitions: int
    successful_recognitions: int
    failed_recognitions: int
    average_accuracy: float
    average_recognition_time_ms: float
    duplicates_found: int
    date: Optional[datetime] = None


class DailyStatistics(CamelCaseBaseModel):
    date: str
    total_recognitions: int
    successful_recognitions: int
    failed_recognitions: int
    average_accuracy: float
    average_recognition_time_ms: float
    duplicates_found: int


class FieldAccuracy(CamelCaseBaseModel):
    field_name: str
    total_count: int
    correct_count: int
    accuracy: float


class AccuracyStatisticsResponse(CamelCaseBaseModel):
    daily_statistics: List[DailyStatistics]
    field_accuracy: List[FieldAccuracy]
    overall_statistics: StatisticsResponse


class DuplicateCheckResponse(CamelCaseBaseModel):
    is_duplicate: bool
    existing_invoice: Optional[Invoice] = None
    message: str
