
from django import forms
from django.forms import inlineformset_factory

from .models import SalesReturn
from .models import Sale, SaleItem, Payment
from django.forms import inlineformset_factory
from .models import SalesReturn, SalesReturnItem

# =====================================
# SALE FORM
# =====================================
class SaleForm(forms.ModelForm):

    class Meta:
        model = Sale
        fields = [
            'branch',
            'cashier',
            'discount_amount',
            'note',
        ]

        widgets = {
            'branch': forms.Select(attrs={
                'class': 'form-select',
            }),

            'cashier': forms.Select(attrs={
                'class': 'form-select',
            }),

            'discount_amount': forms.NumberInput(attrs={
                'class': 'form-control text-end',
                'step': '0.01',
                'min': '0',
            }),

            'note': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 2,
            }),
        }

        labels = {
            'branch': 'สาขาที่ขาย',
            'cashier': 'พนักงานขาย',
            'discount_amount': 'ส่วนลดท้ายใบขาย',
            'note': 'หมายเหตุ',
        }


# =====================================
# SALE ITEM FORM
# =====================================
class SaleItemForm(forms.ModelForm):

    class Meta:
        model = SaleItem
        fields = [
            'product',
            'quantity',
            'unit_price',
            'discount_amount',
        ]

        widgets = {
            'product': forms.Select(attrs={
                'class': 'form-select',
            }),

            'quantity': forms.NumberInput(attrs={
                'class': 'form-control text-end',
                'step': '0.001',
                'min': '0.001',
            }),

            'unit_price': forms.NumberInput(attrs={
                'class': 'form-control text-end',
                'step': '0.01',
                'min': '0',
            }),

            'discount_amount': forms.NumberInput(attrs={
                'class': 'form-control text-end',
                'step': '0.01',
                'min': '0',
            }),
        }

        labels = {
            'product': 'สินค้า',
            'quantity': 'จำนวน',
            'unit_price': 'ราคาขายต่อหน่วย',
            'discount_amount': 'ส่วนลดรายการ',
        }


SaleItemFormSet = inlineformset_factory(
    Sale,
    SaleItem,
    form=SaleItemForm,
    extra=1,
    can_delete=True,
)


# =====================================
# PAYMENT FORM
# =====================================
class PaymentForm(forms.ModelForm):

    class Meta:
        model = Payment
        fields = [
            'payment_method',
            'amount',
            'reference',
            'note',
        ]

        widgets = {
            'payment_method': forms.Select(attrs={
                'class': 'form-select',
            }),

            'amount': forms.NumberInput(attrs={
                'class': 'form-control text-end',
                'step': '0.01',
                'min': '0.01',
            }),

            'reference': forms.TextInput(attrs={
                'class': 'form-control',
            }),

            'note': forms.TextInput(attrs={
                'class': 'form-control',
            }),
        }

        labels = {
            'payment_method': 'วิธีชำระเงิน',
            'amount': 'จำนวนเงินที่ชำระ',
            'reference': 'เลขที่อ้างอิง',
            'note': 'หมายเหตุ',
        }


class SalesReturnForm(forms.ModelForm):

    class Meta:
        model = SalesReturn
        fields = [
            'sale',
            'reason',
        ]

        widgets = {
            'sale': forms.Select(attrs={
                'class': 'form-select',
            }),

            'reason': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'ระบุเหตุผลในการคืนสินค้า',
            }),
        }

        labels = {
            'sale': 'เลือกใบขายอ้างอิง',
            'reason': 'เหตุผลในการคืนสินค้า',
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.fields['sale'].queryset = (
            self.fields['sale'].queryset
            .filter(status='completed')
            .order_by('-created_at')
        )
        
class SalesReturnItemForm(forms.ModelForm):

    class Meta:
        model = SalesReturnItem
        fields = [
            'sale_item',
            'quantity',
        ]

        widgets = {
            'sale_item': forms.Select(attrs={
                'class': 'form-select sale-item-select',
            }),

            'quantity': forms.NumberInput(attrs={
                'class': 'form-control return-quantity',
                'min': '0.001',
                'step': '0.001',
                'placeholder': 'จำนวนที่คืน',
            }),
        }

        labels = {
            'sale_item': 'สินค้าในใบขาย',
            'quantity': 'จำนวนที่คืน',
        }

    def __init__(self, *args, **kwargs):
        sale = kwargs.pop('sale', None)

        super().__init__(*args, **kwargs)

        if sale:
            self.fields['sale_item'].queryset = (
                SaleItem.objects.filter(
                    sale=sale
                ).order_by('id')
            )
        else:
            self.fields['sale_item'].queryset = (
                SaleItem.objects.none()
            )

SalesReturnItemFormSet = inlineformset_factory(
    SalesReturn,
    SalesReturnItem,
    form=SalesReturnItemForm,
    extra=1,
    can_delete=True,
)