from decimal import Decimal, ROUND_HALF_UP
from typing import Dict, List, Optional, Tuple, Any
from app.utils.regex_parser import InvoiceRegexParser


class AmountValidator:
    VALID_TAX_RATES = [
        Decimal('0'),
        Decimal('0.5'),
        Decimal('1'),
        Decimal('1.5'),
        Decimal('3'),
        Decimal('5'),
        Decimal('6'),
        Decimal('7'),
        Decimal('9'),
        Decimal('10'),
        Decimal('11'),
        Decimal('13'),
        Decimal('16'),
        Decimal('17'),
    ]
    
    def __init__(self):
        self.parser = InvoiceRegexParser()
    
    def validate_amount_relationship(
        self,
        amount: Optional[Decimal],
        tax_amount: Optional[Decimal],
        total_amount: Optional[Decimal]
    ) -> Tuple[bool, str, Dict[str, Decimal]]:
        if amount is None:
            amount = Decimal('0')
        if tax_amount is None:
            tax_amount = Decimal('0')
        if total_amount is None:
            total_amount = Decimal('0')
        
        calculated_total = (amount + tax_amount).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
        
        if total_amount > 0 and abs(calculated_total - total_amount) > Decimal('0.02'):
            return (
                False,
                f"金额关系不匹配: 金额({amount}) + 税额({tax_amount}) = {calculated_total}, "
                f"但价税合计为 {total_amount}",
                {'calculated_total': calculated_total}
            )
        
        return True, "金额关系正确", {'calculated_total': calculated_total}
    
    def infer_tax_rate(
        self,
        amount: Optional[Decimal],
        tax_amount: Optional[Decimal]
    ) -> Tuple[Optional[Decimal], float]:
        if amount is None or tax_amount is None:
            return None, 0.0
        
        if amount == 0:
            return None, 0.0
        
        calculated_rate = (tax_amount / amount * Decimal('100')).quantize(
            Decimal('0.01'), 
            rounding=ROUND_HALF_UP
        )
        
        best_match = None
        best_confidence = 0.0
        
        for valid_rate in self.VALID_TAX_RATES:
            if abs(calculated_rate - valid_rate) <= Decimal('1.0'):
                confidence = float(100 - abs(calculated_rate - valid_rate) * 10)
                if confidence > best_confidence:
                    best_confidence = confidence
                    best_match = valid_rate
        
        if best_match is None:
            if calculated_rate >= Decimal('0') and calculated_rate <= Decimal('20'):
                return calculated_rate, 50.0
            return None, 0.0
        
        return best_match, min(best_confidence, 100.0)
    
    def infer_amount_from_total(
        self,
        total_amount: Optional[Decimal],
        tax_rate: Optional[Decimal]
    ) -> Tuple[Optional[Decimal], Optional[Decimal]]:
        if total_amount is None or tax_rate is None:
            return None, None
        
        if tax_rate == Decimal('0'):
            return total_amount, Decimal('0')
        
        rate_factor = tax_rate / Decimal('100')
        
        amount = (total_amount / (1 + rate_factor)).quantize(
            Decimal('0.01'), 
            rounding=ROUND_HALF_UP
        )
        
        tax_amount = (total_amount - amount).quantize(
            Decimal('0.01'), 
            rounding=ROUND_HALF_UP
        )
        
        return amount, tax_amount
    
    def validate_and_correct_invoice(
        self,
        invoice_data: Dict[str, Any]
    ) -> Tuple[Dict[str, Any], List[str]]:
        corrected_data = invoice_data.copy()
        warnings = []
        
        amount = corrected_data.get('amount')
        tax_amount = corrected_data.get('tax_amount')
        total_amount = corrected_data.get('total_amount')
        tax_rate = corrected_data.get('tax_rate')
        
        is_valid, message, calc_result = self.validate_amount_relationship(
            amount, tax_amount, total_amount
        )
        
        if not is_valid:
            warnings.append(message)
            
            if total_amount and total_amount > 0:
                if tax_rate:
                    inferred_amount, inferred_tax = self.infer_amount_from_total(
                        total_amount, tax_rate
                    )
                    if inferred_amount and inferred_tax:
                        corrected_data['amount'] = inferred_amount
                        corrected_data['tax_amount'] = inferred_tax
                        warnings.append(
                            f"已根据价税合计({total_amount})和税率({tax_rate}%)推断: "
                            f"金额={inferred_amount}, 税额={inferred_tax}"
                        )
                else:
                    if amount and amount > 0 and tax_amount and tax_amount > 0:
                        inferred_rate, confidence = self.infer_tax_rate(amount, tax_amount)
                        if inferred_rate and confidence > 70:
                            corrected_data['tax_rate'] = inferred_rate
                            warnings.append(
                                f"已推断税率: {inferred_rate}% (置信度: {confidence:.1f}%)"
                            )
        
        if tax_rate is None:
            if amount and tax_amount and amount > 0:
                inferred_rate, confidence = self.infer_tax_rate(amount, tax_amount)
                if inferred_rate:
                    corrected_data['tax_rate'] = inferred_rate
                    warnings.append(
                        f"已推断税率: {inferred_rate}% (置信度: {confidence:.1f}%)"
                    )
        
        items = corrected_data.get('items', [])
        for i, item in enumerate(items):
            item_warnings = self._validate_item(item, i + 1)
            warnings.extend(item_warnings)
        
        if items and amount:
            total_items_amount = sum(
                (item.get('amount') or Decimal('0')) 
                for item in items
            )
            total_items_tax = sum(
                (item.get('tax_amount') or Decimal('0')) 
                for item in items
            )
            
            if abs(total_items_amount - amount) > Decimal('1.0'):
                warnings.append(
                    f"商品明细金额合计({total_items_amount})与发票金额({amount})差异较大"
                )
            
            if abs(total_items_tax - (tax_amount or Decimal('0'))) > Decimal('1.0'):
                warnings.append(
                    f"商品明细税额合计({total_items_tax})与发票税额({tax_amount})差异较大"
                )
        
        return corrected_data, warnings
    
    def _validate_item(
        self,
        item: Dict[str, Any],
        line_number: int
    ) -> List[str]:
        warnings = []
        
        amount = item.get('amount') or Decimal('0')
        tax_amount = item.get('tax_amount') or Decimal('0')
        quantity = item.get('quantity')
        unit_price = item.get('unit_price')
        tax_rate = item.get('tax_rate')
        
        if quantity and unit_price and quantity > 0:
            calculated_amount = (quantity * unit_price).quantize(
                Decimal('0.01'), 
                rounding=ROUND_HALF_UP
            )
            
            if abs(calculated_amount - amount) > Decimal('0.1'):
                warnings.append(
                    f"第{line_number}行: 数量({quantity}) * 单价({unit_price}) = {calculated_amount}, "
                    f"但金额为 {amount}"
                )
        
        if tax_rate is None and amount > 0 and tax_amount > 0:
            inferred_rate, confidence = self.infer_tax_rate(amount, tax_amount)
            if inferred_rate:
                item['tax_rate'] = inferred_rate
                warnings.append(
                    f"第{line_number}行: 已推断税率 {inferred_rate}% (置信度: {confidence:.1f}%)"
                )
        
        return warnings
    
    def calculate_recognition_accuracy(
        self,
        parsed_data: Dict[str, Any],
        reference_data: Optional[Dict[str, Any]] = None
    ) -> float:
        if reference_data:
            return self._calculate_accuracy_with_reference(parsed_data, reference_data)
        
        return self._calculate_accuracy_self_check(parsed_data)
    
    def _calculate_accuracy_with_reference(
        self,
        parsed_data: Dict[str, Any],
        reference_data: Dict[str, Any]
    ) -> float:
        key_fields = [
            'invoice_code',
            'invoice_number',
            'invoice_date',
            'buyer_name',
            'buyer_tax_number',
            'seller_name',
            'seller_tax_number',
            'amount',
            'tax_amount',
            'total_amount',
        ]
        
        correct = 0
        total = 0
        
        for field in key_fields:
            total += 1
            parsed = parsed_data.get(field)
            reference = reference_data.get(field)
            
            if parsed is None and reference is None:
                correct += 1
            elif parsed is not None and reference is not None:
                if isinstance(parsed, Decimal) and isinstance(reference, Decimal):
                    if abs(parsed - reference) <= Decimal('0.02'):
                        correct += 1
                elif parsed == reference:
                    correct += 1
        
        return round(correct / total * 100, 2) if total > 0 else 0.0
    
    def _calculate_accuracy_self_check(
        self,
        parsed_data: Dict[str, Any]
    ) -> float:
        score = 0.0
        total_checks = 0
        
        key_fields = [
            'invoice_code',
            'invoice_number',
            'invoice_date',
            'buyer_tax_number',
            'seller_tax_number',
        ]
        
        for field in key_fields:
            total_checks += 1
            value = parsed_data.get(field)
            if value:
                score += 1.0
        
        amount = parsed_data.get('amount')
        tax_amount = parsed_data.get('tax_amount')
        total_amount = parsed_data.get('total_amount')
        
        if amount is not None and tax_amount is not None and total_amount is not None:
            total_checks += 1
            calculated = (amount + tax_amount).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
            if abs(calculated - total_amount) <= Decimal('0.02'):
                score += 1.0
        
        items = parsed_data.get('items', [])
        if items:
            total_checks += 1
            if len(items) > 0:
                score += 1.0
        
        return round(score / total_checks * 100, 2) if total_checks > 0 else 50.0


amount_validator = AmountValidator()
