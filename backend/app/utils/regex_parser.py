import re
from datetime import datetime
from decimal import Decimal
from typing import Dict, List, Optional, Tuple, Any


class InvoiceRegexParser:
    INVOICE_CODE_PATTERNS = [
        r'发票代码[：:]\s*(\d{10,12})',
        r'代码[：:]\s*(\d{10,12})',
        r'(\d{12})(?:\s+|\n)(?=\d{8})',
    ]
    
    INVOICE_NUMBER_PATTERNS = [
        r'发票号码[：:]\s*(\d{8,10})',
        r'号码[：:]\s*(\d{8,10})',
        r'(\d{8})(?:\s+|\n)(?=\d{4})',
    ]
    
    INVOICE_DATE_PATTERNS = [
        r'开票日期[：:]\s*(\d{4}年\d{1,2}月\d{1,2}日)',
        r'日期[：:]\s*(\d{4}年\d{1,2}月\d{1,2}日)',
        r'(\d{4}年\d{1,2}月\d{1,2}日)',
    ]
    
    BUYER_NAME_PATTERNS = [
        r'购买方名称[：:]\s*(.+?)(?:\n|$)',
        r'购[：:]?\s*名称[：:]\s*(.+?)(?:\n|$)',
        r'名称[：:]\s*(.+?)(?:\s+税号|\n|$)',
    ]
    
    BUYER_TAX_NUMBER_PATTERNS = [
        r'购买方纳税人识别号[：:]\s*([A-Z0-9]{15,20})',
        r'购买方税号[：:]\s*([A-Z0-9]{15,20})',
        r'纳税人识别号[：:]\s*([A-Z0-9]{15,20})',
        r'税号[：:]\s*([A-Z0-9]{15,20})',
    ]
    
    BUYER_ADDRESS_PHONE_PATTERNS = [
        r'购买方地址、电话[：:]\s*(.+?)(?:\n|$)',
        r'地址、电话[：:]\s*(.+?)(?:\n|$)',
    ]
    
    BUYER_BANK_ACCOUNT_PATTERNS = [
        r'购买方开户行及账号[：:]\s*(.+?)(?:\n|$)',
        r'开户行及账号[：:]\s*(.+?)(?:\n|$)',
    ]
    
    SELLER_NAME_PATTERNS = [
        r'销售方名称[：:]\s*(.+?)(?:\n|$)',
        r'销[：:]?\s*名称[：:]\s*(.+?)(?:\n|$)',
    ]
    
    SELLER_TAX_NUMBER_PATTERNS = [
        r'销售方纳税人识别号[：:]\s*([A-Z0-9]{15,20})',
        r'销售方税号[：:]\s*([A-Z0-9]{15,20})',
    ]
    
    SELLER_ADDRESS_PHONE_PATTERNS = [
        r'销售方地址、电话[：:]\s*(.+?)(?:\n|$)',
    ]
    
    SELLER_BANK_ACCOUNT_PATTERNS = [
        r'销售方开户行及账号[：:]\s*(.+?)(?:\n|$)',
    ]
    
    AMOUNT_PATTERNS = [
        r'金额[：:]\s*([¥￥]?\s*[\d,.]+)',
        r'不含税金额[：:]\s*([¥￥]?\s*[\d,.]+)',
        r'合计[：:]\s*([¥￥]?\s*[\d,.]+)',
    ]
    
    TAX_AMOUNT_PATTERNS = [
        r'税额[：:]\s*([¥￥]?\s*[\d,.]+)',
        r'税额合计[：:]\s*([¥￥]?\s*[\d,.]+)',
    ]
    
    TOTAL_AMOUNT_PATTERNS = [
        r'价税合计[：:]\s*([¥￥]?\s*[\d,.]+)',
        r'合计金额[：:]\s*([¥￥]?\s*[\d,.]+)',
        r'人民币大写[：:]\s*.+?\(([¥￥]?\s*[\d,.]+)\)',
    ]
    
    TAX_RATE_PATTERNS = [
        r'税率[：:]\s*(\d{1,2}%?)',
        r'税率\s+(\d{1,2}%?)',
    ]
    
    REMARK_PATTERNS = [
        r'备注[：:]\s*(.+?)(?:\n|$)',
    ]
    
    INVOICE_TYPE_PATTERNS = [
        r'(增值税专用发票)',
        r'(增值税普通发票)',
        r'(增值税电子普通发票)',
        r'(电子发票)',
    ]

    def __init__(self):
        self.compiled_patterns = {}
        self._compile_patterns()
    
    def _compile_patterns(self):
        pattern_attrs = [
            'INVOICE_CODE_PATTERNS',
            'INVOICE_NUMBER_PATTERNS',
            'INVOICE_DATE_PATTERNS',
            'BUYER_NAME_PATTERNS',
            'BUYER_TAX_NUMBER_PATTERNS',
            'BUYER_ADDRESS_PHONE_PATTERNS',
            'BUYER_BANK_ACCOUNT_PATTERNS',
            'SELLER_NAME_PATTERNS',
            'SELLER_TAX_NUMBER_PATTERNS',
            'SELLER_ADDRESS_PHONE_PATTERNS',
            'SELLER_BANK_ACCOUNT_PATTERNS',
            'AMOUNT_PATTERNS',
            'TAX_AMOUNT_PATTERNS',
            'TOTAL_AMOUNT_PATTERNS',
            'TAX_RATE_PATTERNS',
            'REMARK_PATTERNS',
            'INVOICE_TYPE_PATTERNS',
        ]
        
        for attr_name in pattern_attrs:
            patterns = getattr(self, attr_name, [])
            compiled = [re.compile(pattern, re.MULTILINE | re.DOTALL) for pattern in patterns]
            key_name = attr_name.lower().replace('_patterns', '')
            self.compiled_patterns[key_name] = compiled
    
    def _extract_with_patterns(
        self, 
        text: str, 
        pattern_key: str,
        default: Any = None
    ) -> Any:
        patterns = self.compiled_patterns.get(pattern_key, [])
        for pattern in patterns:
            match = pattern.search(text)
            if match:
                return match.group(1).strip()
        return default
    
    def _parse_currency(self, value: str) -> Optional[Decimal]:
        if not value:
            return None
        
        value = value.strip()
        value = value.replace('¥', '').replace('￥', '').replace(',', '').strip()
        
        try:
            return Decimal(value)
        except (ValueError, Decimal.InvalidOperation):
            return None
    
    def _parse_date(self, date_str: str) -> Optional[datetime]:
        if not date_str:
            return None
        
        date_str = date_str.strip()
        date_str = date_str.replace('年', '-').replace('月', '-').replace('日', '')
        
        try:
            return datetime.strptime(date_str, "%Y-%m-%d")
        except ValueError:
            try:
                return datetime.strptime(date_str, "%Y/%m/%d")
            except ValueError:
                return None
    
    def _parse_tax_rate(self, rate_str: str) -> Optional[Decimal]:
        if not rate_str:
            return None
        
        rate_str = rate_str.strip().replace('%', '')
        try:
            return Decimal(rate_str)
        except (ValueError, Decimal.InvalidOperation):
            return None
    
    def parse_invoice(self, text: str) -> Dict[str, Any]:
        result = {
            'invoice_code': None,
            'invoice_number': None,
            'invoice_date': None,
            'buyer_name': None,
            'buyer_tax_number': None,
            'buyer_address_phone': None,
            'buyer_bank_account': None,
            'seller_name': None,
            'seller_tax_number': None,
            'seller_address_phone': None,
            'seller_bank_account': None,
            'amount': None,
            'tax_amount': None,
            'total_amount': None,
            'tax_rate': None,
            'invoice_type': None,
            'invoice_category': None,
            'remark': None,
            'items': []
        }
        
        result['invoice_code'] = self._extract_with_patterns(text, 'invoice_code')
        result['invoice_number'] = self._extract_with_patterns(text, 'invoice_number')
        
        date_str = self._extract_with_patterns(text, 'invoice_date')
        result['invoice_date'] = self._parse_date(date_str)
        
        result['buyer_name'] = self._extract_with_patterns(text, 'buyer_name')
        result['buyer_tax_number'] = self._extract_with_patterns(text, 'buyer_tax_number')
        result['buyer_address_phone'] = self._extract_with_patterns(text, 'buyer_address_phone')
        result['buyer_bank_account'] = self._extract_with_patterns(text, 'buyer_bank_account')
        
        result['seller_name'] = self._extract_with_patterns(text, 'seller_name')
        result['seller_tax_number'] = self._extract_with_patterns(text, 'seller_tax_number')
        result['seller_address_phone'] = self._extract_with_patterns(text, 'seller_address_phone')
        result['seller_bank_account'] = self._extract_with_patterns(text, 'seller_bank_account')
        
        amount_str = self._extract_with_patterns(text, 'amount')
        result['amount'] = self._parse_currency(amount_str)
        
        tax_amount_str = self._extract_with_patterns(text, 'tax_amount')
        result['tax_amount'] = self._parse_currency(tax_amount_str)
        
        total_amount_str = self._extract_with_patterns(text, 'total_amount')
        result['total_amount'] = self._parse_currency(total_amount_str)
        
        tax_rate_str = self._extract_with_patterns(text, 'tax_rate')
        result['tax_rate'] = self._parse_tax_rate(tax_rate_str)
        
        result['invoice_type'] = self._extract_with_patterns(text, 'invoice_type')
        result['remark'] = self._extract_with_patterns(text, 'remark')
        
        if result['invoice_type']:
            if '专用' in result['invoice_type']:
                result['invoice_category'] = '增值税专用发票'
            elif '电子' in result['invoice_type']:
                result['invoice_category'] = '增值税电子普通发票'
            elif '普通' in result['invoice_type']:
                result['invoice_category'] = '增值税普通发票'
        
        result['items'] = self._parse_items(text)
        
        return result
    
    def _parse_items(self, text: str) -> List[Dict[str, Any]]:
        items = []
        
        lines = text.split('\n')
        in_table = False
        line_number = 0
        
        for line in lines:
            line = line.strip()
            if not line:
                continue
            
            if any(keyword in line for keyword in ['货物或应税劳务', '服务名称', '规格型号', '单位', '数量', '单价', '金额', '税率', '税额']):
                in_table = True
                continue
            
            if in_table and '价税合计' in line:
                break
            
            if in_table:
                item = self._parse_item_line(line, line_number)
                if item:
                    items.append(item)
                    line_number += 1
        
        return items
    
    def _parse_item_line(self, line: str, line_number: int) -> Optional[Dict[str, Any]]:
        parts = re.split(r'\s{2,}|\t', line.strip())
        parts = [p.strip() for p in parts if p.strip()]
        
        if len(parts) < 3:
            return None
        
        item = {
            'line_number': line_number + 1,
            'item_name': None,
            'specification': None,
            'unit': None,
            'quantity': None,
            'unit_price': None,
            'amount': None,
            'tax_rate': None,
            'tax_amount': None,
            'item_bbox': None
        }
        
        idx = 0
        if idx < len(parts):
            item['item_name'] = parts[idx]
            idx += 1
        
        if idx < len(parts) and re.match(r'^[\u4e00-\u9fa5a-zA-Z0-9\-/]*$', parts[idx]):
            item['specification'] = parts[idx]
            idx += 1
        
        if idx < len(parts) and len(parts[idx]) <= 5:
            item['unit'] = parts[idx]
            idx += 1
        
        if idx < len(parts):
            quantity = self._parse_currency(parts[idx])
            if quantity is not None:
                item['quantity'] = quantity
                idx += 1
        
        if idx < len(parts):
            unit_price = self._parse_currency(parts[idx])
            if unit_price is not None:
                item['unit_price'] = unit_price
                idx += 1
        
        if idx < len(parts):
            amount = self._parse_currency(parts[idx])
            if amount is not None:
                item['amount'] = amount
                idx += 1
        
        if idx < len(parts):
            tax_rate = self._parse_tax_rate(parts[idx])
            if tax_rate is not None:
                item['tax_rate'] = tax_rate
                idx += 1
        
        if idx < len(parts):
            tax_amount = self._parse_currency(parts[idx])
            if tax_amount is not None:
                item['tax_amount'] = tax_amount
        
        if item['amount'] is None:
            for part in parts:
                amount = self._parse_currency(part)
                if amount is not None and amount > 0:
                    if item['amount'] is None:
                        item['amount'] = amount
                    else:
                        item['tax_amount'] = amount
                        break
        
        if item['amount'] is None:
            return None
        
        if item['amount'] is None:
            item['amount'] = Decimal('0')
        if item['tax_amount'] is None:
            item['tax_amount'] = Decimal('0')
        
        return item


invoice_parser = InvoiceRegexParser()
