import io
import json
from datetime import datetime
from typing import List
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.schemas.invoice import ExportRequest
from app.services.invoice_service import InvoiceService

router = APIRouter(prefix="/export", tags=["export"])


def invoice_to_dict(invoice):
    return {
        "发票代码": invoice.invoice_code,
        "发票号码": invoice.invoice_number,
        "开票日期": invoice.invoice_date.strftime("%Y-%m-%d") if invoice.invoice_date else "",
        "购买方名称": invoice.buyer_name or "",
        "购买方税号": invoice.buyer_tax_number or "",
        "购买方地址电话": invoice.buyer_address_phone or "",
        "购买方开户行及账号": invoice.buyer_bank_account or "",
        "销售方名称": invoice.seller_name or "",
        "销售方税号": invoice.seller_tax_number or "",
        "销售方地址电话": invoice.seller_address_phone or "",
        "销售方开户行及账号": invoice.seller_bank_account or "",
        "不含税金额": float(invoice.amount) if invoice.amount else 0,
        "税额": float(invoice.tax_amount) if invoice.tax_amount else 0,
        "价税合计": float(invoice.total_amount) if invoice.total_amount else 0,
        "税率": float(invoice.tax_rate) if invoice.tax_rate else None,
        "发票类型": invoice.invoice_type or "",
        "备注": invoice.remark or "",
        "是否重复": invoice.is_duplicate,
        "是否已校验": invoice.is_verified,
        "识别准确率": float(invoice.recognition_accuracy) if invoice.recognition_accuracy else None,
        "识别耗时(ms)": invoice.recognition_time_ms,
        "商品明细": [
            {
                "行号": item.line_number,
                "商品名称": item.item_name or "",
                "规格型号": item.specification or "",
                "单位": item.unit or "",
                "数量": float(item.quantity) if item.quantity else None,
                "单价": float(item.unit_price) if item.unit_price else None,
                "金额": float(item.amount) if item.amount else 0,
                "税率": float(item.tax_rate) if item.tax_rate else None,
                "税额": float(item.tax_amount) if item.tax_amount else 0
            }
            for item in invoice.items
        ]
    }


@router.post("/")
async def export_invoices(
    export_request: ExportRequest,
    db: AsyncSession = Depends(get_db)
):
    if not export_request.invoice_ids:
        raise HTTPException(status_code=400, detail="No invoice IDs provided")
    
    invoice_service = InvoiceService(db)
    
    invoices = []
    for invoice_id in export_request.invoice_ids:
        invoice = await invoice_service.get_invoice_by_id(invoice_id)
        if invoice:
            invoices.append(invoice)
    
    if not invoices:
        raise HTTPException(status_code=404, detail="No invoices found")
    
    if export_request.format == "json":
        return await export_as_json(invoices)
    elif export_request.format == "csv":
        return await export_as_csv(invoices)
    elif export_request.format == "excel":
        return await export_as_excel(invoices)
    else:
        raise HTTPException(status_code=400, detail="Unsupported export format")


async def export_as_json(invoices):
    data = [invoice_to_dict(invoice) for invoice in invoices]
    json_str = json.dumps(data, ensure_ascii=False, indent=2, default=str)
    
    buffer = io.BytesIO()
    buffer.write(json_str.encode('utf-8'))
    buffer.seek(0)
    
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"invoices_{timestamp}.json"
    
    return StreamingResponse(
        buffer,
        media_type="application/json",
        headers={
            "Content-Disposition": f"attachment; filename={filename}"
        }
    )


async def export_as_csv(invoices):
    import csv
    
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    
    headers = [
        "发票代码", "发票号码", "开票日期", "购买方名称", "购买方税号",
        "销售方名称", "销售方税号", "不含税金额", "税额", "价税合计",
        "税率", "发票类型", "是否重复"
    ]
    writer.writerow(headers)
    
    for invoice in invoices:
        row = [
            invoice.invoice_code or "",
            invoice.invoice_number or "",
            invoice.invoice_date.strftime("%Y-%m-%d") if invoice.invoice_date else "",
            invoice.buyer_name or "",
            invoice.buyer_tax_number or "",
            invoice.seller_name or "",
            invoice.seller_tax_number or "",
            float(invoice.amount) if invoice.amount else 0,
            float(invoice.tax_amount) if invoice.tax_amount else 0,
            float(invoice.total_amount) if invoice.total_amount else 0,
            float(invoice.tax_rate) if invoice.tax_rate else "",
            invoice.invoice_type or "",
            "是" if invoice.is_duplicate else "否"
        ]
        writer.writerow(row)
    
    buffer.seek(0)
    
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"invoices_{timestamp}.csv"
    
    return StreamingResponse(
        iter([buffer.getvalue().encode('utf-8-sig')]),
        media_type="text/csv; charset=utf-8-sig",
        headers={
            "Content-Disposition": f"attachment; filename={filename}"
        }
    )


async def export_as_excel(invoices):
    from openpyxl import Workbook
    from openpyxl.styles import Font, Alignment, Border, Side, PatternFill
    from openpyxl.utils import get_column_letter
    
    wb = Workbook()
    
    main_ws = wb.active
    main_ws.title = "发票汇总"
    
    headers = [
        "发票代码", "发票号码", "开票日期", "购买方名称", "购买方税号",
        "购买方地址电话", "购买方开户行", "销售方名称", "销售方税号",
        "销售方地址电话", "销售方开户行", "不含税金额", "税额", "价税合计",
        "税率", "发票类型", "备注", "是否重复", "是否已校验"
    ]
    
    header_font = Font(bold=True, color="FFFFFF")
    header_fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
    thin_border = Border(
        left=Side(style='thin'),
        right=Side(style='thin'),
        top=Side(style='thin'),
        bottom=Side(style='thin')
    )
    
    for col, header in enumerate(headers, 1):
        cell = main_ws.cell(row=1, column=col, value=header)
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = Alignment(horizontal='center')
        cell.border = thin_border
    
    for row_idx, invoice in enumerate(invoices, 2):
        row_data = [
            invoice.invoice_code or "",
            invoice.invoice_number or "",
            invoice.invoice_date.strftime("%Y-%m-%d") if invoice.invoice_date else "",
            invoice.buyer_name or "",
            invoice.buyer_tax_number or "",
            invoice.buyer_address_phone or "",
            invoice.buyer_bank_account or "",
            invoice.seller_name or "",
            invoice.seller_tax_number or "",
            invoice.seller_address_phone or "",
            invoice.seller_bank_account or "",
            float(invoice.amount) if invoice.amount else 0,
            float(invoice.tax_amount) if invoice.tax_amount else 0,
            float(invoice.total_amount) if invoice.total_amount else 0,
            float(invoice.tax_rate) if invoice.tax_rate else None,
            invoice.invoice_type or "",
            invoice.remark or "",
            "是" if invoice.is_duplicate else "否",
            "是" if invoice.is_verified else "否"
        ]
        
        for col_idx, value in enumerate(row_data, 1):
            cell = main_ws.cell(row=row_idx, column=col_idx, value=value)
            cell.border = thin_border
    
    for col_idx in range(1, len(headers) + 1):
        main_ws.column_dimensions[get_column_letter(col_idx)].width = 15
    
    items_ws = wb.create_sheet("商品明细")
    
    item_headers = [
        "发票代码", "发票号码", "行号", "商品名称", "规格型号",
        "单位", "数量", "单价", "金额", "税率", "税额"
    ]
    
    for col, header in enumerate(item_headers, 1):
        cell = items_ws.cell(row=1, column=col, value=header)
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = Alignment(horizontal='center')
        cell.border = thin_border
    
    row_idx = 2
    for invoice in invoices:
        for item in invoice.items:
            row_data = [
                invoice.invoice_code or "",
                invoice.invoice_number or "",
                item.line_number,
                item.item_name or "",
                item.specification or "",
                item.unit or "",
                float(item.quantity) if item.quantity else None,
                float(item.unit_price) if item.unit_price else None,
                float(item.amount) if item.amount else 0,
                float(item.tax_rate) if item.tax_rate else None,
                float(item.tax_amount) if item.tax_amount else 0
            ]
            
            for col_idx, value in enumerate(row_data, 1):
                cell = items_ws.cell(row=row_idx, column=col_idx, value=value)
                cell.border = thin_border
            
            row_idx += 1
    
    for col_idx in range(1, len(item_headers) + 1):
        items_ws.column_dimensions[get_column_letter(col_idx)].width = 15
    
    buffer = io.BytesIO()
    wb.save(buffer)
    buffer.seek(0)
    
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"invoices_{timestamp}.xlsx"
    
    return StreamingResponse(
        buffer,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={
            "Content-Disposition": f"attachment; filename={filename}"
        }
    )
