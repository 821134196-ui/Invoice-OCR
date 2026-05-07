import pytest
from decimal import Decimal
from app.utils.amount_validator import AmountValidator, amount_validator


class TestAmountValidator:
    @pytest.fixture
    def validator(self):
        return AmountValidator()

    def test_validate_amount_relationship_correct(self, validator):
        amount = Decimal('10000.00')
        tax_amount = Decimal('1300.00')
        total_amount = Decimal('11300.00')

        is_valid, message, calc = validator.validate_amount_relationship(
            amount, tax_amount, total_amount
        )

        assert is_valid is True
        assert calc['calculated_total'] == Decimal('11300.00')

    def test_validate_amount_relationship_incorrect(self, validator):
        amount = Decimal('10000.00')
        tax_amount = Decimal('1300.00')
        total_amount = Decimal('12000.00')

        is_valid, message, calc = validator.validate_amount_relationship(
            amount, tax_amount, total_amount
        )

        assert is_valid is False
        assert '不匹配' in message

    def test_validate_amount_relationship_with_tolerance(self, validator):
        amount = Decimal('10000.00')
        tax_amount = Decimal('1300.00')
        total_amount = Decimal('11300.01')

        is_valid, message, calc = validator.validate_amount_relationship(
            amount, tax_amount, total_amount
        )

        assert is_valid is True

    def test_infer_tax_rate_13_percent(self, validator):
        amount = Decimal('10000.00')
        tax_amount = Decimal('1300.00')

        rate, confidence = validator.infer_tax_rate(amount, tax_amount)

        assert rate == Decimal('13')
        assert confidence >= 90

    def test_infer_tax_rate_6_percent(self, validator):
        amount = Decimal('5000.00')
        tax_amount = Decimal('300.00')

        rate, confidence = validator.infer_tax_rate(amount, tax_amount)

        assert rate == Decimal('6')
        assert confidence >= 90

    def test_infer_tax_rate_9_percent(self, validator):
        amount = Decimal('8000.00')
        tax_amount = Decimal('720.00')

        rate, confidence = validator.infer_tax_rate(amount, tax_amount)

        assert rate == Decimal('9')
        assert confidence >= 90

    def test_infer_tax_rate_zero_amount(self, validator):
        amount = Decimal('0.00')
        tax_amount = Decimal('0.00')

        rate, confidence = validator.infer_tax_rate(amount, tax_amount)

        assert rate is None
        assert confidence == 0

    def test_infer_tax_rate_none_values(self, validator):
        rate, confidence = validator.infer_tax_rate(None, None)

        assert rate is None
        assert confidence == 0

    def test_infer_amount_from_total(self, validator):
        total_amount = Decimal('11300.00')
        tax_rate = Decimal('13')

        amount, tax_amount = validator.infer_amount_from_total(total_amount, tax_rate)

        assert amount == Decimal('10000.00')
        assert tax_amount == Decimal('1300.00')

    def test_infer_amount_from_total_zero_rate(self, validator):
        total_amount = Decimal('5000.00')
        tax_rate = Decimal('0')

        amount, tax_amount = validator.infer_amount_from_total(total_amount, tax_rate)

        assert amount == Decimal('5000.00')
        assert tax_amount == Decimal('0.00')

    def test_infer_amount_from_total_none_values(self, validator):
        amount, tax_amount = validator.infer_amount_from_total(None, None)

        assert amount is None
        assert tax_amount is None

    def test_validate_and_correct_invoice_correct(self, validator):
        invoice_data = {
            'amount': Decimal('10000.00'),
            'tax_amount': Decimal('1300.00'),
            'total_amount': Decimal('11300.00'),
            'tax_rate': Decimal('13'),
            'items': [
                {
                    'line_number': 1,
                    'item_name': '测试商品',
                    'amount': Decimal('10000.00'),
                    'tax_amount': Decimal('1300.00'),
                    'tax_rate': Decimal('13'),
                }
            ],
        }

        corrected_data, warnings = validator.validate_and_correct_invoice(invoice_data)

        assert len(warnings) == 0
        assert corrected_data['amount'] == Decimal('10000.00')

    def test_validate_and_correct_invoice_with_warning(self, validator):
        invoice_data = {
            'amount': Decimal('10000.00'),
            'tax_amount': Decimal('1300.00'),
            'total_amount': Decimal('12000.00'),
            'tax_rate': None,
            'items': [],
        }

        corrected_data, warnings = validator.validate_and_correct_invoice(invoice_data)

        assert len(warnings) > 0
        assert '不匹配' in warnings[0]

    def test_calculate_recognition_accuracy_with_reference(self, validator):
        parsed_data = {
            'invoice_code': '044002100111',
            'invoice_number': '87654321',
            'buyer_tax_number': '91110108MA0123456P',
            'amount': Decimal('10000.00'),
            'tax_amount': Decimal('1300.00'),
            'total_amount': Decimal('11300.00'),
        }

        reference_data = {
            'invoice_code': '044002100111',
            'invoice_number': '87654321',
            'buyer_tax_number': '91110108MA0123456P',
            'amount': Decimal('10000.00'),
            'tax_amount': Decimal('1300.00'),
            'total_amount': Decimal('11300.00'),
        }

        accuracy = validator.calculate_recognition_accuracy(parsed_data, reference_data)

        assert accuracy == 100.0

    def test_calculate_recognition_accuracy_with_errors(self, validator):
        parsed_data = {
            'invoice_code': '044002100111',
            'invoice_number': '87654321',
            'buyer_tax_number': '91110108MA0123456P',
            'amount': Decimal('10000.00'),
            'tax_amount': Decimal('1300.00'),
            'total_amount': Decimal('11300.00'),
        }

        reference_data = {
            'invoice_code': '044002100111',
            'invoice_number': '99999999',
            'buyer_tax_number': '91110108MA0123456P',
            'amount': Decimal('10000.00'),
            'tax_amount': Decimal('1300.00'),
            'total_amount': Decimal('11300.00'),
        }

        accuracy = validator.calculate_recognition_accuracy(parsed_data, reference_data)

        assert accuracy < 100.0
        assert accuracy >= 80.0

    def test_calculate_recognition_accuracy_self_check(self, validator):
        invoice_data = {
            'invoice_code': '044002100111',
            'invoice_number': '87654321',
            'invoice_date': '2024-01-15',
            'buyer_tax_number': '91110108MA0123456P',
            'seller_tax_number': '91310115MA1G67890A',
            'amount': Decimal('10000.00'),
            'tax_amount': Decimal('1300.00'),
            'total_amount': Decimal('11300.00'),
            'items': [
                {
                    'line_number': 1,
                    'item_name': '测试商品',
                    'amount': Decimal('10000.00'),
                    'tax_amount': Decimal('1300.00'),
                }
            ],
        }

        accuracy = validator.calculate_recognition_accuracy(invoice_data)

        assert accuracy >= 50.0

    def test_valid_tax_rates(self, validator):
        assert Decimal('0') in validator.VALID_TAX_RATES
        assert Decimal('3') in validator.VALID_TAX_RATES
        assert Decimal('6') in validator.VALID_TAX_RATES
        assert Decimal('9') in validator.VALID_TAX_RATES
        assert Decimal('13') in validator.VALID_TAX_RATES
        assert Decimal('17') in validator.VALID_TAX_RATES

    def test_validate_item_with_quantity_price(self, validator):
        item = {
            'line_number': 1,
            'quantity': Decimal('2'),
            'unit_price': Decimal('5000.00'),
            'amount': Decimal('10000.00'),
            'tax_amount': Decimal('1300.00'),
        }

        warnings = validator._validate_item(item, 1)

        assert len(warnings) == 0

    def test_validate_item_with_inconsistent_amount(self, validator):
        item = {
            'line_number': 1,
            'quantity': Decimal('2'),
            'unit_price': Decimal('5000.00'),
            'amount': Decimal('15000.00'),
            'tax_amount': Decimal('1300.00'),
        }

        warnings = validator._validate_item(item, 1)

        assert len(warnings) > 0

    def test_module_level_validator(self):
        assert amount_validator is not None
        assert isinstance(amount_validator, AmountValidator)

    def test_infer_tax_rate_with_decimal_precision(self, validator):
        amount = Decimal('9999.99')
        tax_amount = Decimal('1299.99')

        rate, confidence = validator.infer_tax_rate(amount, tax_amount)

        assert rate is not None
        assert confidence > 0

    def test_validate_amount_relationship_with_none_values(self, validator):
        is_valid, message, calc = validator.validate_amount_relationship(
            None, None, None
        )

        assert is_valid is True
        assert calc['calculated_total'] == Decimal('0.00')

    def test_validate_amount_relationship_with_partial_none(self, validator):
        is_valid, message, calc = validator.validate_amount_relationship(
            Decimal('10000.00'),
            Decimal('1300.00'),
            None
        )

        assert is_valid is True
