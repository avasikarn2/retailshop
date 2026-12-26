
from django import forms
from django.forms import inlineformset_factory, BaseInlineFormSet
from django.core.exceptions import ValidationError

from branches.models import Branch
from catalog.models import Product
from inventory.models import StockReceipt, StockReceiptItem, Supplier
from inventory.models import (
    StockAdjustment,
    StockAdjustmentItem,
    Stock,
    )
from inventory.models import StockTransfer, StockTransferItem

# =====================================
# STOCK RECEIPT FORM
# =====================================

class StockReceiptForm(forms.ModelForm):

    class Meta:
        model = StockReceipt
        fields = [
            'supplier',
            'branch',
            'note',
        ]

        widgets = {
            'supplier': forms.Select(attrs={
                'class': 'form-select',
            }),
            'branch': forms.Select(attrs={
                'class': 'form-select',
            }),
            'note': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'หมายเหตุเพิ่มเติม',
            }),
        }

        labels = {
            'supplier': 'ผู้จำหน่าย',
            'branch': 'สาขาที่รับสินค้า',
            'note': 'หมายเหตุ',
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.fields['supplier'].queryset = Supplier.objects.filter(
            is_active=True
        ).order_by('supplier_code')

        self.fields['supplier'].empty_label = '-- เลือกผู้จำหน่าย --'

        self.fields['branch'].queryset = Branch.objects.filter(
            is_active=True
        ).order_by('branch_name')

        self.fields['branch'].empty_label = '-- เลือกสาขา --'


# =====================================
# STOCK RECEIPT ITEM FORM
# =====================================

class StockReceiptItemForm(forms.ModelForm):

    class Meta:
        model = StockReceiptItem
        fields = [
            'product',
            'quantity',
            'unit_cost',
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
            'unit_cost': forms.NumberInput(attrs={
                'class': 'form-control',
                'step': '0.01',
                'min': '0',
                'placeholder': 'ต้นทุนต่อหน่วย',
            }),
        }

        labels = {
            'product': 'สินค้า',
            'quantity': 'จำนวน',
            'unit_cost': 'ต้นทุนต่อหน่วย',
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.fields['product'].queryset = Product.objects.filter(
            is_active=True
        ).order_by('name')


# =====================================
# STOCK RECEIPT ITEM FORMSET
# =====================================

class BaseStockReceiptItemFormSet(BaseInlineFormSet):

    def clean(self):
        super().clean()

        if any(self.errors):
            return

        selected_products = []

        for form in self.forms:

            if not hasattr(form, 'cleaned_data'):
                continue

            if form.cleaned_data.get('DELETE'):
                continue

            product = form.cleaned_data.get('product')

            if product is None:
                continue

            if product in selected_products:
                raise ValidationError(
                    'ไม่สามารถเลือกรายการสินค้าซ้ำกันได้'
                )

            selected_products.append(product)


StockReceiptItemFormSet = inlineformset_factory(
    StockReceipt,
    StockReceiptItem,
    form=StockReceiptItemForm,
    formset=BaseStockReceiptItemFormSet,
    extra=1,
    can_delete=True,
    min_num=1,
    validate_min=True,
)

# =====================================
# STOCK ADJUSTMENT FORM
# =====================================

class StockAdjustmentForm(forms.ModelForm):

    class Meta:
        model = StockAdjustment
        fields = [
            'branch',
            'reason',
            'note',
        ]

        widgets = {
            'branch': forms.Select(attrs={
                'class': 'form-select',
            }),
            'reason': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'ระบุเหตุผลในการปรับปรุงสต็อก',
            }),
            'note': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 2,
                'placeholder': 'หมายเหตุเพิ่มเติม',
            }),
        }

        labels = {
            'branch': 'สาขา',
            'reason': 'เหตุผลในการปรับปรุง',
            'note': 'หมายเหตุ',
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.fields['branch'].queryset = Branch.objects.filter(
            is_active=True
        ).order_by('branch_name')

# =====================================
# STOCK ADJUSTMENT ITEM FORM
# =====================================

class StockAdjustmentItemForm(forms.ModelForm):

    class Meta:
        model = StockAdjustmentItem
        fields = [
            'product',
            'counted_quantity',
        ]

        widgets = {
            'product': forms.Select(attrs={
                'class': 'form-select',
            }),
            'counted_quantity': forms.NumberInput(attrs={
                'class': 'form-control',
                'step': '0.001',
                'min': '0',
                'placeholder': 'จำนวนสินค้าที่ตรวจนับจริง',
            }),
        }

        labels = {
            'product': 'สินค้า',
            'counted_quantity': 'จำนวนตรวจนับจริง',
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.fields['product'].queryset = Product.objects.filter(
            is_active=True
        ).order_by('name')

# =====================================
# STOCK ADJUSTMENT ITEM FORMSET
# =====================================

class BaseStockAdjustmentItemFormSet(BaseInlineFormSet):

    def clean(self):
        super().clean()

        if any(self.errors):
            return

        selected_products = []

        for form in self.forms:

            if not hasattr(form, 'cleaned_data'):
                continue

            if form.cleaned_data.get('DELETE'):
                continue

            product = form.cleaned_data.get('product')

            if product is None:
                continue

            if product in selected_products:
                raise ValidationError(
                    'ไม่สามารถเลือกรายการสินค้าซ้ำกันได้'
                )

            selected_products.append(product)


StockAdjustmentItemFormSet = inlineformset_factory(
    StockAdjustment,
    StockAdjustmentItem,
    form=StockAdjustmentItemForm,
    formset=BaseStockAdjustmentItemFormSet,
    extra=1,
    can_delete=True,
    min_num=1,
    validate_min=True,
)

class StockTransferForm(forms.ModelForm):

    class Meta:
        model = StockTransfer
        fields = [
            'from_branch',
            'to_branch',
            'note',
        ]

        widgets = {
            'from_branch': forms.Select(
                attrs={'class': 'form-select'}
            ),
            'to_branch': forms.Select(
                attrs={'class': 'form-select'}
            ),
            'note': forms.Textarea(
                attrs={
                    'class': 'form-control',
                    'rows': 3,
                    'placeholder': 'ระบุหมายเหตุ (ถ้ามี)'
                }
            ),
        }

        labels = {
            'from_branch': 'สาขาต้นทาง',
            'to_branch': 'สาขาปลายทาง',
            'note': 'หมายเหตุ',
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        active_branches = Branch.objects.filter(
            is_active=True
        ).order_by('branch_name')

        self.fields['from_branch'].queryset = active_branches
        self.fields['to_branch'].queryset = active_branches

    def clean(self):
        cleaned_data = super().clean()

        from_branch = cleaned_data.get('from_branch')
        to_branch = cleaned_data.get('to_branch')

        if from_branch and to_branch:
            if from_branch == to_branch:
                raise forms.ValidationError(
                    'สาขาต้นทางและสาขาปลายทางต้องไม่เป็นสาขาเดียวกัน'
                )

        return cleaned_data

class StockTransferItemForm(forms.ModelForm):

    class Meta:
        model = StockTransferItem
        fields = [
            'product',
            'quantity',
        ]

        widgets = {
            'product': forms.Select(
                attrs={'class': 'form-select'}
            ),
            'quantity': forms.NumberInput(
                attrs={
                    'class': 'form-control',
                    'step': '0.001',
                    'min': '0.001',
                    'placeholder': 'จำนวนสินค้า'
                }
            ),
        }

        labels = {
            'product': 'สินค้า',
            'quantity': 'จำนวนที่โอน',
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.fields['product'].queryset = Product.objects.filter(
            is_active=True
        ).order_by('name')

class BaseStockTransferItemFormSet(BaseInlineFormSet):

    def clean(self):
        super().clean()

        if any(self.errors):
            return

        products = []

        for form in self.forms:
            if not form.cleaned_data:
                continue

            if form.cleaned_data.get('DELETE'):
                continue

            product = form.cleaned_data.get('product')

            if product:
                if product in products:
                    raise forms.ValidationError(
                        'ไม่สามารถเลือกสินค้าซ้ำในเอกสารเดียวกันได้'
                    )

                products.append(product)


StockTransferItemFormSet = inlineformset_factory(
    StockTransfer,
    StockTransferItem,
    form=StockTransferItemForm,
    formset=BaseStockTransferItemFormSet,
    extra=1,
    can_delete=True,
    min_num=1,
    validate_min=True
)

