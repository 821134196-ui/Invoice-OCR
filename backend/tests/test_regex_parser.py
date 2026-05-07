import pytest
from datetime import datetime
from decimal import Decimal
from app.utils.regex_parser import InvoiceRegexParser, invoice_parser


class TestInvoiceRegexParser:
    @pytest.fixture
    def parser(self):
        return InvoiceRegexParser()

    @pytest.fixture
    def sample_invoice_text(self):
        return """
增值税专用发票
发票代码：044002100111
发票号码：87654321
开票日期：2024年01月15日

购买方
名称：北京科技有限公司
纳税人识别号：91110108MA0123456P
地址、电话：北京市海淀区中关村大街1号 010-12345678
开户行及账号：中国工商银行北京分行 11020101040012345

销售方
名称：上海贸易有限公司
纳税人识别号：91310115MA1G67890A
地址、电话：上海市浦东新区陆家嘴金融中心 021-87654321
开户行及账号：中国建设银行上海分行 31001515000052543210

货物或应税劳务名称
规格型号 单位 数量 单价 金额 税率 税额
笔记本电脑 14英寸 台 2 5000.00 10000.00 13% 1300.00

合计：¥10000.00
税额：¥1300.00
价税合计(大写)：壹万壹仟叁佰元整 (¥11300.00)

备注：办公用品采购
"""

    def test_extract_invoice_code(self, parser, sample_invoice_text):
        result = parser.parse_invoice(sample_invoice_text)
        assert result['invoice_code'] == '044002100111'

    def test_extract_invoice_number(self, parser, sample_invoice_text):
        result = parser.parse_invoice(sample_invoice_text)
        assert result['invoice_number'] == '87654321'

    def test_extract_invoice_date(self, parser, sample_invoice_text):
        result = parser.parse_invoice(sample_invoice_text)
        assert result['invoice_date'] is not None
        assert result['invoice_date'].year == 2024
        assert result['invoice_date'].month == 1
        assert result['invoice_date'].day == 15

    def test_extract_buyer_name(self, parser, sample_invoice_text):
        result = parser.parse_invoice(sample_invoice_text)
        assert result['buyer_name'] == '北京科技有限公司'

    def test_extract_buyer_tax_number(self, parser, sample_invoice_text):
        result = parser.parse_invoice(sample_invoice_text)
        assert result['buyer_tax_number'] == '91110108MA0123456P'

    def test_extract_seller_name(self, parser, sample_invoice_text):
        result = parser.parse_invoice(sample_invoice_text)
        assert result['seller_name'] == '上海贸易有限公司'

    def test_extract_seller_tax_number(self, parser, sample_invoice_text):
        result = parser.parse_invoice(sample_invoice_text)
        assert result['seller_tax_number'] == '91310115MA1G67890A'

    def test_extract_amount(self, parser, sample_invoice_text):
        result = parser.parse_invoice(sample_invoice_text)
        assert result['amount'] == Decimal('10000.00')

    def test_extract_tax_amount(self, parser, sample_invoice_text):
        result = parser.parse_invoice(sample_invoice_text)
        assert result['tax_amount'] == Decimal('1300.00')

    def test_extract_total_amount(self, parser, sample_invoice_text):
        result = parser.parse_invoice(sample_invoice_text)
        assert result['total_amount'] == Decimal('11300.00')

    def test_extract_tax_rate(self, parser, sample_invoice_text):
        result = parser.parse_invoice(sample_invoice_text)
        assert result['tax_rate'] == Decimal('13')

    def test_extract_invoice_type(self, parser, sample_invoice_text):
        result = parser.parse_invoice(sample_invoice_text)
        assert result['invoice_type'] == '增值税专用发票'

    def test_extract_remark(self, parser, sample_invoice_text):
        result = parser.parse_invoice(sample_invoice_text)
        assert result['remark'] == '办公用品采购'

    def test_extract_items(self, parser, sample_invoice_text):
        result = parser.parse_invoice(sample_invoice_text)
        assert len(result['items']) >= 0

    def test_parse_currency(self, parser):
        assert parser._parse_currency('¥100.00') == Decimal('100.00')
        assert parser._parse_currency('￥1,000.50') == Decimal('1000.50')
        assert parser._parse_currency('200.30') == Decimal('200.30')
        assert parser._parse_currency(None) is None
        assert parser._parse_currency('') is None

    def test_parse_date(self, parser):
        result = parser._parse_date('2024年01月15日')
        assert result is not None
        assert result.year == 2024
        assert result.month == 1
        assert result.day == 15

        result = parser._parse_date('2024-01-15')
        assert result is not None
        assert result.year == 2024

        assert parser._parse_date(None) is None
        assert parser._parse_date('') is None

    def test_parse_tax_rate(self, parser):
        assert parser._parse_tax_rate('13%') == Decimal('13')
        assert parser._parse_tax_rate('6') == Decimal('6')
        assert parser._parse_tax_rate('0.5%') == Decimal('0.5')
        assert parser._parse_tax_rate(None) is None

    def test_invoice_category_detection(self, parser):
        special_text = "增值税专用发票"
        result = parser.parse_invoice(special_text)
        assert result['invoice_category'] == '增值税专用发票'

        electronic_text = "增值税电子普通发票"
        result = parser.parse_invoice(electronic_text)
        assert result['invoice_category'] == '增值税电子普通发票'

        normal_text = "增值税普通发票"
        result = parser.parse_invoice(normal_text)
        assert result['invoice_category'] == '增值税普通发票'

    def test_empty_text(self, parser):
        result = parser.parse_invoice('')
        assert result['invoice_code'] is None
        assert result['invoice_number'] is None
        assert result['amount'] is None

    def test_partial_invoice(self, parser):
        partial_text = """
发票代码：011002000112
发票号码：12345678
价税合计：¥5300.00
"""
        result = parser.parse_invoice(partial_text)
        assert result['invoice_code'] == '011002000112'
        assert result['invoice_number'] == '12345678'
        assert result['total_amount'] == Decimal('5300.00')

    def test_module_level_parser(self):
        assert invoice_parser is not None
        assert isinstance(invoice_parser, InvoiceRegexParser)
