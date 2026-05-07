import io
import time
import asyncio
from datetime import datetime
from decimal import Decimal
from typing import Dict, List, Optional, Any
from uuid import UUID
from celery import shared_task
from app.tasks.celery_app import celery_app
from app.utils.regex_parser import invoice_parser
from app.utils.amount_validator import amount_validator
from app.services.file_storage import file_storage_service


class MockOCRService:
    def __init__(self):
        self.sample_invoices = [
            {
                'invoice_code': '044002100111',
                'invoice_number': '87654321',
                'invoice_date': '2024年01月15日',
                'buyer_name': '北京科技有限公司',
                'buyer_tax_number': '91110108MA0123456P',
                'buyer_address_phone': '北京市海淀区中关村大街1号 010-12345678',
                'buyer_bank_account': '中国工商银行北京分行 11020101040012345',
                'seller_name': '上海贸易有限公司',
                'seller_tax_number': '91310115MA1G67890A',
                'seller_address_phone': '上海市浦东新区陆家嘴金融中心 021-87654321',
                'seller_bank_account': '中国建设银行上海分行 31001515000052543210',
                'amount': '10000.00',
                'tax_amount': '1300.00',
                'total_amount': '11300.00',
                'tax_rate': '13%',
                'invoice_type': '增值税专用发票',
                'remark': '办公用品采购',
                'items': [
                    {
                        'line_number': 1,
                        'item_name': '笔记本电脑',
                        'specification': '14英寸 i5 16G',
                        'unit': '台',
                        'quantity': '2',
                        'unit_price': '5000.00',
                        'amount': '10000.00',
                        'tax_rate': '13%',
                        'tax_amount': '1300.00'
                    }
                ]
            },
            {
                'invoice_code': '011002000112',
                'invoice_number': '12345678',
                'invoice_date': '2024年02月20日',
                'buyer_name': '广州电子科技有限公司',
                'buyer_tax_number': '91440100MA5CDEF123',
                'buyer_address_phone': '广州市天河区珠江新城 020-98765432',
                'buyer_bank_account': '中国银行广州分行 65112345678901234',
                'seller_name': '深圳电子有限公司',
                'seller_tax_number': '91440300MA6GHIJ456',
                'seller_address_phone': '深圳市南山区科技园 0755-11112222',
                'seller_bank_account': '招商银行深圳分行 755912345610802',
                'amount': '5000.00',
                'tax_amount': '300.00',
                'total_amount': '5300.00',
                'tax_rate': '6%',
                'invoice_type': '增值税电子普通发票',
                'remark': '技术服务费',
                'items': [
                    {
                        'line_number': 1,
                        'item_name': '软件开发服务费',
                        'specification': '',
                        'unit': '项',
                        'quantity': '1',
                        'unit_price': '5000.00',
                        'amount': '5000.00',
                        'tax_rate': '6%',
                        'tax_amount': '300.00'
                    }
                ]
            },
            {
                'invoice_code': '032002100543',
                'invoice_number': '56789012',
                'invoice_date': '2024年03月10日',
                'buyer_name': '杭州网络科技有限公司',
                'buyer_tax_number': '91330100MA7KLMN789',
                'buyer_address_phone': '杭州市西湖区文三路 0571-33334444',
                'buyer_bank_account': '农业银行杭州分行 19010101040098765',
                'seller_name': '宁波商贸有限公司',
                'seller_tax_number': '91330200MA8OPQR012',
                'seller_address_phone': '宁波市江北区人民路 0574-55556666',
                'seller_bank_account': '交通银行宁波分行 33200615001801012345',
                'amount': '8000.00',
                'tax_amount': '720.00',
                'total_amount': '8720.00',
                'tax_rate': '9%',
                'invoice_type': '增值税普通发票',
                'remark': '运输服务',
                'items': [
                    {
                        'line_number': 1,
                        'item_name': '货物运输服务',
                        'specification': '陆运',
                        'unit': '趟',
                        'quantity': '1',
                        'unit_price': '8000.00',
                        'amount': '8000.00',
                        'tax_rate': '9%',
                        'tax_amount': '720.00'
                    }
                ]
            }
        ]
    
    def recognize(self, file_content: bytes, content_type: str) -> Dict[str, Any]:
        import random
        time.sleep(random.uniform(1.0, 3.0))
        
        sample = random.choice(self.sample_invoices)
        
        return self._convert_sample_to_parsed(sample)
    
    def _convert_sample_to_parsed(self, sample: Dict[str, Any]) -> Dict[str, Any]:
        parsed = sample.copy()
        
        if isinstance(parsed['invoice_date'], str):
            date_str = parsed['invoice_date']
            date_str = date_str.replace('年', '-').replace('月', '-').replace('日', '')
            parsed['invoice_date'] = datetime.strptime(date_str, "%Y-%m-%d")
        
        for key in ['amount', 'tax_amount', 'total_amount']:
            if isinstance(parsed[key], str):
                parsed[key] = Decimal(parsed[key])
        
        if isinstance(parsed['tax_rate'], str):
            parsed['tax_rate'] = Decimal(parsed['tax_rate'].replace('%', ''))
        
        for item in parsed.get('items', []):
            for key in ['quantity', 'unit_price', 'amount', 'tax_amount']:
                if key in item and isinstance(item[key], str):
                    item[key] = Decimal(item[key])
            if 'tax_rate' in item and isinstance(item['tax_rate'], str):
                item['tax_rate'] = Decimal(item['tax_rate'].replace('%', ''))
        
        return parsed


mock_ocr_service = MockOCRService()


def process_pdf_to_images(file_content: bytes) -> List[bytes]:
    images = []
    try:
        import fitz
        pdf_document = fitz.open(stream=file_content, filetype="pdf")
        
        for page_num in range(pdf_document.page_count):
            page = pdf_document[page_num]
            pix = page.get_pixmap()
            img_data = pix.tobytes("png")
            images.append(img_data)
        
        pdf_document.close()
    except Exception:
        pass
    
    return images if images else [file_content]


@celery_app.task(bind=True, name="app.tasks.ocr_tasks.process_invoice_ocr", queue="ocr")
def process_invoice_ocr(
    self,
    file_id: str,
    file_name: str,
    file_url: str,
    content_type: str
) -> Dict[str, Any]:
    start_time = time.time()
    
    try:
        self.update_state(state='PROCESSING', meta={'status': 'Downloading file...'})
        
        object_name = _get_object_name(file_id, file_name)
        file_content = file_storage_service.download_file(object_name)
        
        self.update_state(state='PROCESSING', meta={'status': 'Performing OCR...'})
        
        images_to_process = [file_content]
        if content_type == "application/pdf":
            images_to_process = process_pdf_to_images(file_content)
        
        all_results = []
        for img_content in images_to_process:
            result = mock_ocr_service.recognize(img_content, content_type)
            if result:
                all_results.append(result)
        
        if not all_results:
            raise Exception("OCR recognition failed")
        
        main_result = all_results[0]
        
        self.update_state(state='PROCESSING', meta={'status': 'Validating and correcting...'})
        
        corrected_data, warnings = amount_validator.validate_and_correct_invoice(main_result)
        
        accuracy = amount_validator.calculate_recognition_accuracy(corrected_data)
        
        recognition_time_ms = int((time.time() - start_time) * 1000)
        
        self.update_state(state='PROCESSING', meta={'status': 'Saving to database...'})
        
        invoice_id = _save_invoice_to_database(
            corrected_data,
            file_id,
            file_name,
            file_url,
            accuracy,
            recognition_time_ms,
            self.request.id
        )
        
        result = {
            'invoice_id': str(invoice_id),
            'file_id': file_id,
            'file_name': file_name,
            'file_url': file_url,
            'recognition_time_ms': recognition_time_ms,
            'accuracy': float(accuracy),
            'warnings': warnings
        }
        
        return result
        
    except Exception as e:
        error_msg = str(e)
        _update_history_on_error(self.request.id, error_msg)
        raise Exception(f"OCR processing failed: {error_msg}")


def _get_object_name(file_id: str, file_name: str) -> str:
    file_extension = file_name.split('.')[-1] if '.' in file_name else ''
    return f"{file_id}.{file_extension}" if file_extension else file_id


def _save_invoice_to_database(
    invoice_data: Dict[str, Any],
    file_id: str,
    file_name: str,
    file_url: str,
    accuracy: float,
    recognition_time_ms: int,
    task_id: str
) -> UUID:
    from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
    from app.core.config import settings
    from app.models.invoice import Invoice, InvoiceItem
    from app.services.invoice_service import InvoiceService
    
    async def _save():
        engine = create_async_engine(
            settings.SQLALCHEMY_DATABASE_URI,
            echo=False,
            future=True
        )
        async_session = async_sessionmaker(
            engine,
            expire_on_commit=False
        )
        
        async with async_session() as session:
            invoice_service = InvoiceService(session)
            
            from app.schemas.invoice import InvoiceCreate, InvoiceItemCreate
            
            items_data = []
            for item in invoice_data.get('items', []):
                items_data.append(InvoiceItemCreate(
                    line_number=item['line_number'],
                    item_name=item.get('item_name'),
                    specification=item.get('specification'),
                    unit=item.get('unit'),
                    quantity=item.get('quantity'),
                    unit_price=item.get('unit_price'),
                    amount=item.get('amount', Decimal('0')),
                    tax_rate=item.get('tax_rate'),
                    tax_amount=item.get('tax_amount', Decimal('0')),
                    item_bbox=item.get('item_bbox')
                ))
            
            invoice_create = InvoiceCreate(
                invoice_code=invoice_data.get('invoice_code'),
                invoice_number=invoice_data.get('invoice_number'),
                invoice_date=invoice_data.get('invoice_date'),
                buyer_name=invoice_data.get('buyer_name'),
                buyer_tax_number=invoice_data.get('buyer_tax_number'),
                buyer_address_phone=invoice_data.get('buyer_address_phone'),
                buyer_bank_account=invoice_data.get('buyer_bank_account'),
                seller_name=invoice_data.get('seller_name'),
                seller_tax_number=invoice_data.get('seller_tax_number'),
                seller_address_phone=invoice_data.get('seller_address_phone'),
                seller_bank_account=invoice_data.get('seller_bank_account'),
                amount=invoice_data.get('amount'),
                tax_amount=invoice_data.get('tax_amount'),
                total_amount=invoice_data.get('total_amount'),
                tax_rate=invoice_data.get('tax_rate'),
                invoice_type=invoice_data.get('invoice_type'),
                invoice_category=invoice_data.get('invoice_category'),
                remark=invoice_data.get('remark'),
                items=items_data
            )
            
            invoice = await invoice_service.create_invoice(
                invoice_create,
                original_file_id=file_id,
                original_file_name=file_name,
                original_file_url=file_url
            )
            
            invoice.recognition_accuracy = Decimal(str(accuracy))
            invoice.recognition_time_ms = recognition_time_ms
            session.add(invoice)
            await session.commit()
            
            await invoice_service.update_recognition_history(
                task_id=task_id,
                status="SUCCESS",
                invoice_id=invoice.id,
                recognition_time_ms=recognition_time_ms,
                accuracy=Decimal(str(accuracy))
            )
            
            await engine.dispose()
            
            return invoice.id
    
    try:
        loop = asyncio.get_running_loop()
    except RuntimeError:
        loop = None
    
    if loop and loop.is_running():
        import concurrent.futures
        with concurrent.futures.ThreadPoolExecutor() as pool:
            future = pool.submit(asyncio.run, _save())
            return future.result()
    else:
        return asyncio.run(_save())


def _update_history_on_error(task_id: str, error_message: str):
    from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
    from app.core.config import settings
    from app.services.invoice_service import InvoiceService
    
    async def _update():
        engine = create_async_engine(
            settings.SQLALCHEMY_DATABASE_URI,
            echo=False,
            future=True
        )
        async_session = async_sessionmaker(
            engine,
            expire_on_commit=False
        )
        
        async with async_session() as session:
            invoice_service = InvoiceService(session)
            await invoice_service.update_recognition_history(
                task_id=task_id,
                status="FAILED",
                error_message=error_message
            )
        
        await engine.dispose()
    
    try:
        loop = asyncio.get_running_loop()
    except RuntimeError:
        loop = None
    
    if loop and loop.is_running():
        import concurrent.futures
        with concurrent.futures.ThreadPoolExecutor() as pool:
            future = pool.submit(asyncio.run, _update())
            future.result()
    else:
        asyncio.run(_update())
