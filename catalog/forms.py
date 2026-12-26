from django import forms
from .models import Category, Product, ProductBarcode



class CategoryForm(forms.ModelForm):

    class Meta:
        model = Category

        fields = [
            'name',
            'description',
            'is_active',
        ]

        widgets = {
            'name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Category name'
            }),

            'description': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Description'
            }),

            'is_active': forms.CheckboxInput(attrs={
                'class': 'form-check-input'
            }),
        }
        
class ProductForm(forms.ModelForm):

    class Meta:
        model = Product

        fields = [
            'sku',
            'name',
            'category',
            'vat',
            'cost_price',
            'selling_price',
            'unit',
            'description',
            'is_active',
        ]

        widgets = {
            'sku': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Product SKU',
            }),

            'name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Product Name',
            }),

            'category': forms.Select(attrs={
                'class': 'form-select',
            }),
            'vat': forms.NumberInput(attrs={
                'class': 'form-control',
                'placeholder': 'ภาษีมูลค่าเพิ่ม',
            }),

            'cost_price': forms.NumberInput(attrs={
                'class': 'form-control',
                'step': '0.01',
                'min': '0',
            }),

            'selling_price': forms.NumberInput(attrs={
                'class': 'form-control',
                'step': '0.01',
                'min': '0',
            }),

            'unit': forms.Select(attrs={
                'class': 'form-select',
            }),

            'description': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
            }),

            'is_active': forms.CheckboxInput(attrs={
                'class': 'form-check-input',
            }),
        }
   
class BarcodeForm(forms.ModelForm):

    class Meta:
        model = ProductBarcode

        fields = [
            'product',
            'barcode',
            'barcode_type',
            'is_primary',
        ]

        widgets = {
            'product': forms.Select(attrs={
                'class': 'form-select',
            }),

            'barcode': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'กรอกหมายเลขบาร์โค้ด',
            }),

            'barcode_type': forms.Select(attrs={
                'class': 'form-select',
            }),

            'is_primary': forms.CheckboxInput(attrs={
                'class': 'form-check-input',
            }),
        }
     
