
from decimal import Decimal
from django import forms
from .models import Supplier
from .models import Supplier, PurchaseOrder
from branches.models import Branch
from purchasing.models import Supplier, PurchaseOrder, PurchaseOrderItem
from catalog.models import Product
from django.forms import BaseFormSet, formset_factory
from inventory.services import get_purchase_order_item_receiving_summary
from django.core.exceptions import ValidationError

class SupplierForm(forms.ModelForm):

    class Meta:
        model = Supplier

        fields = [
            'supplier_code',
            'supplier_name',
            'contact_person',
            'phone',
            'email',
            'tax_id',
            'address',
            'note',
            'is_active',
        ]

        widgets = {
            'supplier_code': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'เช่น SUP001'
            }),

            'supplier_name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'ชื่อบริษัทหรือผู้จำหน่าย'
            }),

            'contact_person': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'ชื่อผู้ติดต่อ'
            }),

            'phone': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'เบอร์โทรศัพท์'
            }),

            'email': forms.EmailInput(attrs={
                'class': 'form-control',
                'placeholder': 'อีเมล'
            }),

            'tax_id': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'เลขประจำตัวผู้เสียภาษี'
            }),

            'address': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'ที่อยู่ผู้จำหน่าย'
            }),

            'note': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'หมายเหตุเพิ่มเติม'
            }),

            'is_active': forms.CheckboxInput(attrs={
                'class': 'form-check-input'
            }),
        }

    def clean_supplier_code(self):
        code = self.cleaned_data['supplier_code'].strip().upper()
        return code

class PurchaseOrderForm(forms.ModelForm):

    class Meta:
        model = PurchaseOrder

        fields = [
            'supplier',
            'branch',
            'order_date',
            'expected_date',
            'note',
        ]

        widgets = {
            'supplier': forms.Select(attrs={
                'class': 'form-select',
            }),

            'branch': forms.Select(attrs={
                'class': 'form-select',
            }),

            'order_date': forms.DateInput(attrs={
                'class': 'form-control',
                'type': 'date',
            }),

            'expected_date': forms.DateInput(attrs={
                'class': 'form-control',
                'type': 'date',
            }),

            'note': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'หมายเหตุเพิ่มเติม',
            }),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.fields['supplier'].queryset = (
            Supplier.objects.filter(is_active=True)
        )

        self.fields['branch'].queryset = (
            Branch.objects.filter(is_active=True)
        )

class PurchaseOrderItemForm(forms.ModelForm):

    class Meta:
        model = PurchaseOrderItem

        fields = [
            'product',
            'quantity',
            'unit_price',
        ]

        widgets = {
            'product': forms.Select(attrs={
                'class': 'form-select',
            }),

            'quantity': forms.NumberInput(attrs={
                'class': 'form-control',
                'step': '0.001',
                'min': '0.001',
                'placeholder': 'จำนวนสินค้า',
            }),

            'unit_price': forms.NumberInput(attrs={
                'class': 'form-control',
                'step': '0.01',
                'min': '0',
                'placeholder': 'ราคาต่อหน่วย',
            }),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.fields['product'].queryset = (
            Product.objects.filter(is_active=True)
        )
class PurchaseReceivingForm(forms.Form):

    purchase_order = forms.ModelChoiceField(
        queryset=PurchaseOrder.objects.none(),
        label='เลือกใบสั่งซื้อ',
        widget=forms.Select(attrs={
            'class': 'form-select',
        })
    )

    note = forms.CharField(
        required=False,
        label='หมายเหตุ',
        widget=forms.Textarea(attrs={
            'class': 'form-control',
            'rows': 3,
            'placeholder': 'หมายเหตุการรับสินค้า',
        })
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.fields['purchase_order'].queryset = (
            PurchaseOrder.objects
            .filter(status='approved')
            .select_related('supplier', 'branch')
            .order_by('-created_at')
        )
# =====================================
# PURCHASE RECEIVING ITEM FORM
# =====================================

class PurchaseReceivingItemForm(forms.Form):

    product_name = forms.CharField(
        label='สินค้า',
        required=False,
        disabled=True,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
        })
    )

    ordered_quantity = forms.DecimalField(
        label='จำนวนสั่ง',
        required=False,
        disabled=True,
        decimal_places=3,
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
        })
    )

    received_quantity = forms.DecimalField(
        label='รับสะสม',
        required=False,
        disabled=True,
        decimal_places=3,
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
        })
    )

    remaining_quantity = forms.DecimalField(
        label='คงเหลือ',
        required=False,
        disabled=True,
        decimal_places=3,
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
        })
    )

    quantity = forms.DecimalField(
        label='รับครั้งนี้',
        required=True,
        min_value=Decimal('0.001'),
        decimal_places=3,
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'step': '0.001',
            'min': '0.001',
            'placeholder': 'จำนวนรับสินค้า',
        })
    )

    unit_cost = forms.DecimalField(
        label='ราคาทุนต่อหน่วย',
        required=False,
        disabled=True,
        decimal_places=2,
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
        })
    )

    def __init__(self, *args, po_item=None, summary=None, **kwargs):
        super().__init__(*args, **kwargs)

        if po_item is None or summary is None:
            raise ValueError(
                'ต้องระบุ po_item และ summary'
            )

        self.po_item = po_item
        self.remaining_quantity = summary['remaining_quantity']

        self.fields['product_name'].initial = (
            po_item.product_name
        )

        self.fields['ordered_quantity'].initial = (
            summary['ordered_quantity']
        )

        self.fields['received_quantity'].initial = (
            summary['received_quantity']
        )

        self.fields['remaining_quantity'].initial = (
            summary['remaining_quantity']
        )

        self.fields['unit_cost'].initial = (
            po_item.unit_price
        )

        self.fields['quantity'].max_value = (
            summary['remaining_quantity']
        )

        self.fields['quantity'].widget.attrs['max'] = str(
            summary['remaining_quantity']
        )

    def clean_quantity(self):

        quantity = self.cleaned_data['quantity']

        if quantity > self.remaining_quantity:
            raise ValidationError(
                f'จำนวนรับเกินยอดคงเหลือ '
                f'(คงเหลือ {self.remaining_quantity})'
            )

        return quantity
        
# =====================================
# PURCHASE RECEIVING ITEM FORMSET
# =====================================

class BasePurchaseReceivingItemFormSet(BaseFormSet):

    def __init__(self, *args, po_items=None, **kwargs):

        self.po_items = list(po_items or [])

        super().__init__(*args, **kwargs)

    def get_form_kwargs(self, index):

        kwargs = super().get_form_kwargs(index)

        po_item = self.po_items[index]

        summary = get_purchase_order_item_receiving_summary(
            po_item
        )

        kwargs.update({
            'po_item': po_item,
            'summary': summary,
        })

        return kwargs


PurchaseReceivingItemFormSet = formset_factory(
    PurchaseReceivingItemForm,
    formset=BasePurchaseReceivingItemFormSet,
    extra=0,
    min_num=1,
    validate_min=True,
)