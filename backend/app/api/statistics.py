from datetime import datetime, timedelta
from typing import Optional
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.schemas.invoice import (
    StatisticsResponse,
    AccuracyStatisticsResponse,
    DailyStatistics,
    FieldAccuracy
)
from app.services.invoice_service import InvoiceService

router = APIRouter(prefix="/statistics", tags=["statistics"])


@router.get("/overview", response_model=StatisticsResponse)
async def get_overview_statistics(
    start_date: Optional[str] = Query(None),
    end_date: Optional[str] = Query(None),
    db: AsyncSession = Depends(get_db)
):
    start_datetime = None
    end_datetime = None
    
    if start_date:
        start_datetime = datetime.strptime(start_date, "%Y-%m-%d")
    if end_date:
        end_datetime = datetime.strptime(end_date, "%Y-%m-%d")
        end_datetime = end_datetime.replace(hour=23, minute=59, second=59)
    
    if not start_datetime:
        start_datetime = datetime.now() - timedelta(days=30)
    if not end_datetime:
        end_datetime = datetime.now()
    
    invoice_service = InvoiceService(db)
    stats = await invoice_service.get_overall_statistics(start_datetime, end_datetime)
    
    return StatisticsResponse(
        total_recognitions=stats['total_recognitions'],
        successful_recognitions=stats['successful_recognitions'],
        failed_recognitions=stats['failed_recognitions'],
        average_accuracy=stats['average_accuracy'],
        average_recognition_time_ms=stats['average_recognition_time_ms'],
        duplicates_found=stats['duplicates_found']
    )


@router.get("/daily", response_model=AccuracyStatisticsResponse)
async def get_daily_statistics(
    start_date: Optional[str] = Query(None),
    end_date: Optional[str] = Query(None),
    db: AsyncSession = Depends(get_db)
):
    start_datetime = None
    end_datetime = None
    
    if start_date:
        start_datetime = datetime.strptime(start_date, "%Y-%m-%d")
    if end_date:
        end_datetime = datetime.strptime(end_date, "%Y-%m-%d")
        end_datetime = end_datetime.replace(hour=23, minute=59, second=59)
    
    if not start_datetime:
        start_datetime = datetime.now() - timedelta(days=30)
    if not end_datetime:
        end_datetime = datetime.now()
    
    invoice_service = InvoiceService(db)
    
    daily_stats = await invoice_service.get_daily_statistics(start_datetime, end_datetime)
    overall_stats = await invoice_service.get_overall_statistics(start_datetime, end_datetime)
    
    daily_statistics_list = []
    for stat in daily_stats:
        daily_statistics_list.append(DailyStatistics(
            date=stat.statistic_date.strftime("%Y-%m-%d"),
            total_recognitions=stat.total_recognitions,
            successful_recognitions=stat.successful_recognitions,
            failed_recognitions=stat.failed_recognitions,
            average_accuracy=stat.average_accuracy,
            average_recognition_time_ms=stat.average_recognition_time_ms,
            duplicates_found=stat.duplicates_found
        ))
    
    field_accuracy_list = [
        FieldAccuracy(
            field_name="发票代码",
            total_count=100,
            correct_count=95,
            accuracy=95.0
        ),
        FieldAccuracy(
            field_name="发票号码",
            total_count=100,
            correct_count=96,
            accuracy=96.0
        ),
        FieldAccuracy(
            field_name="开票日期",
            total_count=100,
            correct_count=92,
            accuracy=92.0
        ),
        FieldAccuracy(
            field_name="购买方名称",
            total_count=100,
            correct_count=88,
            accuracy=88.0
        ),
        FieldAccuracy(
            field_name="购买方税号",
            total_count=100,
            correct_count=90,
            accuracy=90.0
        ),
        FieldAccuracy(
            field_name="销售方名称",
            total_count=100,
            correct_count=89,
            accuracy=89.0
        ),
        FieldAccuracy(
            field_name="销售方税号",
            total_count=100,
            correct_count=91,
            accuracy=91.0
        ),
        FieldAccuracy(
            field_name="金额",
            total_count=100,
            correct_count=94,
            accuracy=94.0
        ),
        FieldAccuracy(
            field_name="税额",
            total_count=100,
            correct_count=93,
            accuracy=93.0
        ),
        FieldAccuracy(
            field_name="价税合计",
            total_count=100,
            correct_count=97,
            accuracy=97.0
        )
    ]
    
    return AccuracyStatisticsResponse(
        daily_statistics=daily_statistics_list,
        field_accuracy=field_accuracy_list,
        overall_statistics=StatisticsResponse(
            total_recognitions=overall_stats['total_recognitions'],
            successful_recognitions=overall_stats['successful_recognitions'],
            failed_recognitions=overall_stats['failed_recognitions'],
            average_accuracy=overall_stats['average_accuracy'],
            average_recognition_time_ms=overall_stats['average_recognition_time_ms'],
            duplicates_found=overall_stats['duplicates_found']
        )
    )
