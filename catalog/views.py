from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.shortcuts import render, redirect

from django.shortcuts import render, redirect, get_object_or_404

from django.db import transaction
from django.views.decorators.http import require_POST
from .models import Category, Product, ProductBarcode
from .forms import CategoryForm, ProductForm, BarcodeForm

@login_required
def category_list(request):

    if request.method == 'POST':

        form = CategoryForm(request.POST)

        if form.is_valid():

            form.save()

            messages.success(
                request,
                'Category created successfully.'
            )

            return redirect('category_list')

    else:
        form = CategoryForm()

    categories = Category.objects.all()

    context = {
        'form': form,
        'categories': categories,
    }

    return render(
        request,
        'catalog/category_list.html',
        context
    )



# =====================================
# PRODUCT LIST
# =====================================
@login_required
def product_list(request):

    products = Product.objects.select_related(
        'category'
    ).order_by('name')

    return render(
        request,
        'catalog/product_list.html',
        {
            'products': products,
        }
    )


# =====================================
# PRODUCT CREATE
# =====================================
@login_required
def product_create(request):

    if request.method == 'POST':
        form = ProductForm(request.POST)

        if form.is_valid():
            form.save()

            messages.success(
                request,
                'Product created successfully.'
            )

            return redirect('product_list')

    else:
        form = ProductForm()

    return render(
        request,
        'catalog/product_form.html',
        {
            'form': form,
            'title': 'Add Product',
        }
    )


# =====================================
# PRODUCT UPDATE
# =====================================
@login_required
def product_update(request, pk):

    product = get_object_or_404(Product, pk=pk)

    if request.method == 'POST':
        form = ProductForm(request.POST, instance=product)

        if form.is_valid():
            form.save()

            messages.success(
                request,
                'Product updated successfully.'
            )

            return redirect('product_list')

    else:
        form = ProductForm(instance=product)

    return render(
        request,
        'catalog/product_form.html',
        {
            'form': form,
            'title': 'Edit Product',
        }
    )


# =====================================
# PRODUCT DEACTIVATE
# =====================================
@login_required
def product_deactivate(request, pk):

    product = get_object_or_404(Product, pk=pk)

    if request.method == 'POST':

        product.is_active = False
        product.save(update_fields=['is_active'])

        messages.success(
            request,
            'Product deactivated successfully.'
        )

    return redirect('product_list')

# =====================================
# BARCODE LIST
# =====================================
@login_required
def barcode_list(request):

    barcodes = ProductBarcode.objects.select_related(
        'product'
    ).order_by('product__name', 'barcode')

    return render(
        request,
        'catalog/barcode_list.html',
        {
            'barcodes': barcodes,
        }
    )


# =====================================
# BARCODE CREATE
# =====================================
@login_required
def barcode_create(request):

    if request.method == 'POST':
        form = BarcodeForm(request.POST)

        if form.is_valid():

            with transaction.atomic():

                product = Product.objects.select_for_update().get(
                    pk=form.cleaned_data['product'].pk
                )

                barcode = form.save(commit=False)
                barcode.product = product

                if barcode.is_primary:
                    ProductBarcode.objects.filter(
                        product=product,
                        is_primary=True
                    ).update(is_primary=False)

                barcode.save()

            messages.success(
                request,
                'เพิ่มบาร์โค้ดเรียบร้อยแล้ว'
            )

            return redirect('barcode_list')

    else:
        form = BarcodeForm()

    return render(
        request,
        'catalog/barcode_form.html',
        {
            'form': form,
            'title': 'เพิ่มบาร์โค้ดสินค้า',
        }
    )


# =====================================
# BARCODE UPDATE
# =====================================
@login_required
def barcode_update(request, pk):

    barcode_obj = get_object_or_404(
        ProductBarcode,
        pk=pk
    )

    if request.method == 'POST':

        form = BarcodeForm(
            request.POST,
            instance=barcode_obj
        )

        if form.is_valid():

            with transaction.atomic():

                product = Product.objects.select_for_update().get(
                    pk=form.cleaned_data['product'].pk
                )

                barcode = form.save(commit=False)
                barcode.product = product

                if barcode.is_primary:
                    ProductBarcode.objects.filter(
                        product=product,
                        is_primary=True
                    ).exclude(
                        pk=barcode.pk
                    ).update(is_primary=False)

                barcode.save()

            messages.success(
                request,
                'แก้ไขบาร์โค้ดเรียบร้อยแล้ว'
            )

            return redirect('barcode_list')

    else:
        form = BarcodeForm(instance=barcode_obj)

    return render(
        request,
        'catalog/barcode_form.html',
        {
            'form': form,
            'title': 'แก้ไขบาร์โค้ดสินค้า',
        }
    )


# =====================================
# BARCODE DELETE
# =====================================
@login_required
@require_POST
def barcode_delete(request, pk):

    barcode = get_object_or_404(
        ProductBarcode,
        pk=pk
    )

    barcode.delete()

    messages.success(
        request,
        'ลบบาร์โค้ดเรียบร้อยแล้ว'
    )

    return redirect('barcode_list')
