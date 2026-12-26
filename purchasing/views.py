
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Q

from django.utils import timezone
from django.db.models import Sum, Count, F, DecimalField, ExpressionWrapper
from decimal import Decimal
from django.db import transaction
from django.core.exceptions import ValidationError
from django.core.exceptions import PermissionDenied

from .models import Supplier, PurchaseOrder, PurchaseOrderItem

from inventory.models import StockReceipt, StockReceiptItem
from inventory.services import get_purchase_order_item_receiving_summary

from .forms import (
    SupplierForm,
    PurchaseOrderForm,
    PurchaseOrderItemForm,
    PurchaseReceivingForm,
    PurchaseReceivingItemFormSet,
    )
from django.forms import BaseFormSet, formset_factory

from django.views.decorators.http import require_POST

from inventory.services import (
    get_purchase_order_item_receiving_summary,
    confirm_stock_receipt,
)
# =====================================
# SUPPLIER LIST
# =====================================

@login_required
def supplier_list(request):

    suppliers = Supplier.objects.all().order_by('supplier_code')

    search = request.GET.get('search', '')
    status = request.GET.get('status', '')

    # Search
    if search:
        suppliers = suppliers.filter(
            Q(supplier_code__icontains=search) |
            Q(supplier_name__icontains=search) |
            Q(contact_person__icontains=search) |
            Q(phone__icontains=search)
        )

    # Filter Status
    if status == 'active':
        suppliers = suppliers.filter(is_active=True)

    elif status == 'inactive':
        suppliers = suppliers.filter(is_active=False)

    return render(
        request,
        'purchasing/supplier_list.html',
        {
            'suppliers': suppliers,
            'search': search,
            'status': status,
        }
    )


# =====================================
# SUPPLIER CREATE
# =====================================

@login_required
def supplier_create(request):

    if request.method == 'POST':
        form = SupplierForm(request.POST)

        if form.is_valid():
            supplier = form.save()

            messages.success(
                request,
                f'เพิ่มผู้จำหน่าย {supplier.supplier_name} เรียบร้อยแล้ว'
            )

            return redirect('supplier_list')

    else:
        form = SupplierForm()

    return render(
        request,
        'purchasing/supplier_form.html',
        {
            'form': form,
            'title': 'เพิ่มผู้จำหน่าย',
            'action': 'create',
        }
    )


# =====================================
# SUPPLIER EDIT
# =====================================

@login_required
def supplier_edit(request, pk):

    supplier = get_object_or_404(Supplier, pk=pk)

    if request.method == 'POST':
        form = SupplierForm(request.POST, instance=supplier)

        if form.is_valid():
            supplier = form.save()

            messages.success(
                request,
                f'แก้ไขข้อมูลผู้จำหน่าย {supplier.supplier_name} เรียบร้อยแล้ว'
            )

            return redirect('supplier_detail', pk=supplier.pk)

    else:
        form = SupplierForm(instance=supplier)

    return render(
        request,
        'purchasing/supplier_form.html',
        {
            'form': form,
            'supplier': supplier,
            'title': 'แก้ไขข้อมูลผู้จำหน่าย',
            'action': 'edit',
        }
    )


# =====================================
# SUPPLIER DETAIL
# =====================================

@login_required
def supplier_detail(request, pk):

    supplier = get_object_or_404(
        Supplier,
        pk=pk
    )

    return render(
        request,
        'purchasing/supplier_detail.html',
        {
            'supplier': supplier,
        }
    )

@login_required
def purchase_order_list(request):

    orders = PurchaseOrder.objects.select_related(
        'supplier',
        'branch',
        'created_by'
    ).order_by('-created_at')

    search = request.GET.get('search', '').strip()
    status = request.GET.get('status', '')

    if search:
        orders = orders.filter(
            Q(po_number__icontains=search) |
            Q(supplier__supplier_name__icontains=search) |
            Q(branch__branch_name__icontains=search)
        )

    if status:
        orders = orders.filter(status=status)

    context = {
        'orders': orders,
        'search': search,
        'status': status,
        'status_choices': PurchaseOrder.STATUS_CHOICES,
    }

    return render(
        request,
        'purchasing/purchase_order_list.html',
        context
    )

@login_required
def purchase_order_create(request):

    if request.method == 'POST':
        form = PurchaseOrderForm(request.POST)

        if form.is_valid():

            order = form.save(commit=False)

            # สร้างเลขที่ใบสั่งซื้อ
            today = timezone.localdate()
            prefix = f"PO-{today.strftime('%Y%m%d')}"

            last_order = PurchaseOrder.objects.filter(
                po_number__startswith=prefix
            ).order_by('-po_number').first()

            if last_order:
                last_number = int(last_order.po_number.split('-')[-1])
                next_number = last_number + 1
            else:
                next_number = 1

            order.po_number = f"{prefix}-{next_number:04d}"
            order.created_by = request.user
            order.status = 'draft'

            order.save()

            messages.success(
                request,
                f'สร้างใบสั่งซื้อ {order.po_number} เรียบร้อยแล้ว'
            )

            return redirect('purchase_order_detail', pk=order.pk)

    else:
        form = PurchaseOrderForm(
            initial={
                'order_date': timezone.localdate()
            }
        )

    return render(
        request,
        'purchasing/purchase_order_form.html',
        {
            'form': form,
            'title': 'สร้างใบสั่งซื้อ',
        }
    )

@login_required
def purchase_order_detail(request, pk):

    order = get_object_or_404(
        PurchaseOrder.objects.select_related(
            'supplier',
            'branch',
            'created_by',
            'approved_by'
        ).prefetch_related('items__product'),
        pk=pk
    )

    items = order.items.all()

    summary = items.aggregate(
        total_quantity=Sum('quantity'),
        total_value=Sum('line_total'),
        total_items=Count('id'),
    )

    context = {
        'order': order,
        'items': items,
        'summary': summary,
    }

    return render(
        request,
        'purchasing/purchase_order_detail.html',
        context
    )

@login_required
def purchase_order_add_item(request, pk):

    order = get_object_or_404(PurchaseOrder, pk=pk)

    if order.status != 'draft':
        messages.error(
            request,
            'ไม่สามารถเพิ่มสินค้าได้ เนื่องจากใบสั่งซื้อไม่ใช่ฉบับร่าง'
        )
        return redirect('purchase_order_detail', pk=order.pk)

    if request.method == 'POST':
        form = PurchaseOrderItemForm(request.POST)

        if form.is_valid():

            product = form.cleaned_data['product']
            quantity = form.cleaned_data['quantity']
            unit_price = form.cleaned_data['unit_price']

            existing_item = PurchaseOrderItem.objects.filter(
                purchase_order=order,
                product=product
            ).first()

            if existing_item:
                messages.error(
                    request,
                    'สินค้านี้มีอยู่ในใบสั่งซื้อแล้ว'
                )
                return redirect(
                    'purchase_order_detail',
                    pk=order.pk
                )

            with transaction.atomic():

                item = form.save(commit=False)

                item.purchase_order = order
                item.product_name = product.name
                item.sku = product.sku
                item.unit = product.unit
                item.line_total = quantity * unit_price

                item.save()

            messages.success(
                request,
                f'เพิ่มสินค้า {product.name} เรียบร้อยแล้ว'
            )

            return redirect(
                'purchase_order_detail',
                pk=order.pk
            )

    else:
        form = PurchaseOrderItemForm()

    return render(
        request,
        'purchasing/purchase_order_item_form.html',
        {
            'form': form,
            'order': order,
        }
    )

@login_required
def purchase_order_delete_item(request, pk, item_id):

    order = get_object_or_404(
        PurchaseOrder,
        pk=pk
    )

    item = get_object_or_404(
        PurchaseOrderItem,
        pk=item_id,
        purchase_order=order
    )

    if request.method != 'POST':
        return redirect(
            'purchase_order_detail',
            pk=order.pk
        )

    if order.status != 'draft':
        messages.error(
            request,
            'ไม่สามารถลบสินค้าได้ เนื่องจากใบสั่งซื้อไม่ใช่ฉบับร่าง'
        )
        return redirect(
            'purchase_order_detail',
            pk=order.pk
        )

    product_name = item.product_name

    item.delete()

    messages.success(
        request,
        f'ลบสินค้า {product_name} เรียบร้อยแล้ว'
    )

    return redirect(
        'purchase_order_detail',
        pk=order.pk
    )

@login_required
@transaction.atomic
def purchase_order_submit(request, pk):

    if request.method != 'POST':
        return redirect('purchase_order_detail', pk=pk)

    order = get_object_or_404(
        PurchaseOrder.objects.select_for_update(),
        pk=pk
    )

    if order.status != 'draft':
        messages.error(
            request,
            'ใบสั่งซื้อนี้ไม่อยู่ในสถานะฉบับร่าง'
        )
        return redirect('purchase_order_detail', pk=pk)

    items = order.items.all()

    if not items.exists():
        messages.error(
            request,
            'ไม่สามารถส่งอนุมัติได้ เนื่องจากยังไม่มีรายการสินค้า'
        )
        return redirect('purchase_order_detail', pk=pk)

    for item in items:
        if item.quantity <= 0 or item.unit_price < 0:
            messages.error(
                request,
                'พบจำนวนหรือราคาสินค้าไม่ถูกต้อง'
            )
            return redirect('purchase_order_detail', pk=pk)

    order.status = 'submitted'
    order.save(update_fields=['status', 'updated_at'])

    messages.success(
        request,
        f'ส่งใบสั่งซื้อ {order.po_number} เพื่ออนุมัติเรียบร้อยแล้ว'
    )

    return redirect('purchase_order_detail', pk=pk)

@login_required
@transaction.atomic
def purchase_order_approve(request, pk):

    if request.method != 'POST':
        return redirect('purchase_order_detail', pk=pk)

    # ตรวจสอบสิทธิ์ผู้อนุมัติ
    if not (
        request.user.is_superuser or
        request.user.has_perm('purchasing.approve_purchaseorder')
    ):
        raise PermissionDenied

    order = get_object_or_404(
        PurchaseOrder.objects.select_for_update(),
        pk=pk
    )

    if order.status != 'submitted':
        messages.error(
            request,
            'ใบสั่งซื้อนี้ไม่ได้อยู่ในสถานะรออนุมัติ'
        )
        return redirect('purchase_order_detail', pk=pk)

    if not order.items.exists():
        messages.error(
            request,
            'ไม่สามารถอนุมัติได้ เนื่องจากไม่มีรายการสินค้า'
        )
        return redirect('purchase_order_detail', pk=pk)

    order.status = 'approved'
    order.approved_by = request.user
    order.approved_at = timezone.now()

    order.save(update_fields=[
        'status',
        'approved_by',
        'approved_at',
        'updated_at',
    ])

    messages.success(
        request,
        f'อนุมัติใบสั่งซื้อ {order.po_number} เรียบร้อยแล้ว'
    )

    return redirect('purchase_order_detail', pk=pk)

@login_required
@transaction.atomic
def purchase_order_cancel(request, pk):

    if request.method != 'POST':
        return redirect('purchase_order_detail', pk=pk)

    if not (
        request.user.is_superuser or
        request.user.has_perm('purchasing.delete_purchaseorder')
    ):
        raise PermissionDenied

    order = get_object_or_404(
        PurchaseOrder.objects.select_for_update(),
        pk=pk
    )

    if order.status not in ['draft', 'submitted']:
        messages.error(
            request,
            'ไม่สามารถยกเลิกใบสั่งซื้อที่อนุมัติแล้วได้'
        )
        return redirect('purchase_order_detail', pk=pk)

    order.status = 'cancelled'

    order.save(update_fields=[
        'status',
        'updated_at',
    ])

    messages.success(
        request,
        f'ยกเลิกใบสั่งซื้อ {order.po_number} เรียบร้อยแล้ว'
    )

    return redirect('purchase_order_detail', pk=pk)
    
@login_required
def purchase_receiving_create(request):

    form = PurchaseReceivingForm(
        request.POST or None
    )

    formset = None
    purchase_order = None

    if request.method == 'POST' and form.is_valid():

        purchase_order = form.cleaned_data['purchase_order']

        po_items = list(
            PurchaseOrderItem.objects
            .filter(purchase_order=purchase_order)
            .select_related('product')
            .order_by('pk')
        )

        available_items = []

        for po_item in po_items:
            summary = get_purchase_order_item_receiving_summary(po_item)

            if summary['remaining_quantity'] > 0:
                available_items.append(po_item)

        if not available_items:
            messages.warning(
                request,
                'ใบสั่งซื้อนี้รับสินค้าครบทั้งหมดแล้ว'
            )

        else:
            is_create = (
                request.POST.get('action') == 'create_receipt'
            )

            formset = PurchaseReceivingItemFormSet(
                request.POST if is_create else None,
                initial=[{} for _ in available_items],
                po_items=available_items,
            )

            if is_create and formset.is_valid():

                try:
                    with transaction.atomic():

                        locked_po = (
                            PurchaseOrder.objects
                            .select_for_update()
                            .get(pk=purchase_order.pk)
                        )

                        if locked_po.status != 'approved':
                            raise ValidationError(
                                'ใบสั่งซื้อไม่ได้อยู่ในสถานะอนุมัติ'
                            )

                        
                        # =====================================
                        # สร้างเลขที่ใบรับสินค้าจริง
                        # =====================================

                        today = timezone.localdate()
                        prefix = f"POREC-{today.strftime('%Y%m%d')}"

                        last_receipt = StockReceipt.objects.filter(
                            po_receipt_number__startswith=f"{prefix}-"
                        ).order_by('-po_receipt_number').first()

                        if last_receipt and last_receipt.po_receipt_number:
                            last_number = int(
                                last_receipt.po_receipt_number.split('-')[-1]
                            )
                            next_number = last_number + 1
                        else:
                            next_number = 1

                        po_receipt_number = f"{prefix}-{next_number:04d}"


                        # =====================================
                        # สร้างใบรับสินค้าจริง
                        # =====================================

                        receipt = StockReceipt.objects.create(
                            po_receipt_number=po_receipt_number,
                            branch=locked_po.branch,
                            purchase_order=locked_po,
                            supplier=locked_po.supplier,  # เพิ่มบรรทัดนี้
                            note=form.cleaned_data.get('note', ''),
                            created_by=request.user,
                            status='draft',
                        )


                        for po_item, item_form in zip(
                            available_items,
                            formset.forms
                        ):

                            quantity = item_form.cleaned_data.get(
                                'quantity'
                            )

                            if not quantity:
                                continue

                            summary = (
                                get_purchase_order_item_receiving_summary(
                                    po_item
                                )
                            )

                            if quantity > summary['remaining_quantity']:
                                raise ValidationError(
                                    f'สินค้า {po_item.product_name} '
                                    'มีจำนวนคงเหลือไม่เพียงพอ'
                                )

                            unit_cost = po_item.unit_price

                            StockReceiptItem.objects.create(
                                receipt=receipt,
                                purchase_order_item=po_item,
                                product=po_item.product,
                                product_name=po_item.product_name,
                                sku=po_item.sku,
                                unit=po_item.unit,
                                quantity=quantity,
                                unit_cost=unit_cost,
                                line_total=quantity * unit_cost,
                            )

                        if not receipt.items.exists():
                            raise ValidationError(
                                'กรุณาระบุจำนวนสินค้าที่ต้องการรับอย่างน้อย 1 รายการ'
                            )

                        messages.success(
                            request,
                            'สร้างใบรับสินค้าเรียบร้อยแล้ว'
                        )

                        return redirect(
                            'purchase_receiving_detail',
                            pk=receipt.pk
                        )

                except ValidationError as e:
                    messages.error(
                        request,
                        '; '.join(e.messages)
                    )

    return render(
        request,
        'purchasing/purchase_receiving_form.html',
        {
            'form': form,
            'formset': formset,
            'purchase_order': purchase_order,
        }
    )


@login_required
def purchase_receiving_list(request):

    receipts = (
        StockReceipt.objects
        .filter(purchase_order__isnull=False)
        .select_related(
            'purchase_order',
            'purchase_order__supplier',
            'branch',
            'created_by',
            'received_by',
        )
        .order_by('-created_at')
    )

    search = request.GET.get('search', '').strip()
    status = request.GET.get('status', '').strip()

    if search:
        receipts = receipts.filter(
            Q(po_receipt_number__icontains=search) |
            Q(purchase_order__po_number__icontains=search) |
            Q(branch__branch_name__icontains=search)
        )

    if status:
        receipts = receipts.filter(status=status)

    context = {
        'receipts': receipts,
        'search': search,
        'status': status,
    }

    return render(
        request,
        'purchasing/purchase_receiving_list.html',
        context
    )

@login_required
def purchase_receiving_detail(request, pk):

    receipt = get_object_or_404(
        StockReceipt.objects.select_related(
            'purchase_order',
            'branch',
            'created_by',
            'received_by',
        ).prefetch_related(
            'items__product',
            'items__purchase_order_item',
        ),
        pk=pk,
        purchase_order__isnull=False,
    )
    
    status = request.GET.get('status', '').strip()
    items = receipt.items.all()

    total_quantity = (
        items.aggregate(
            total=Sum('quantity')
        )['total'] or Decimal('0.000')
    )

    total_amount = (
        items.aggregate(
            total=Sum('line_total')
        )['total'] or Decimal('0.00')
    )
    
       
    context = {
        'receipt': receipt,
        'items': items,
        'total_quantity': total_quantity,
        'total_amount': total_amount,
        'is_received': receipt.status == 'received',
    }

    return render(
        request,
        'purchasing/purchase_receiving_detail.html',
        context
    )
@login_required
@require_POST
def purchase_receiving_confirm(request, pk):

    receipt = get_object_or_404(
        StockReceipt,
        pk=pk
    )

    try:
        confirm_stock_receipt(
            receipt_id=receipt.pk,
            user=request.user
        )

        messages.success(
            request,
            'ยืนยันรับสินค้าเรียบร้อยแล้ว และปรับปรุงสต็อกสำเร็จ'
        )

    except ValidationError as e:
        messages.error(
            request,
            '; '.join(e.messages)
        )

    return redirect(
        'purchase_receiving_detail',
        pk=receipt.pk
    )