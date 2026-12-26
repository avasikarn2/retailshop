 
from decimal import Decimal
from django.db.models import Q, Sum, Count
from django.utils import timezone
from django.db import transaction
from datetime import datetime, time, timedelta
from django.contrib import messages
from django.contrib.auth.decorators import login_required

from django.db.models import Sum
from django.shortcuts import render, redirect, get_object_or_404
from django.views.decorators.http import require_POST, require_GET
from django.core.exceptions import ValidationError
from .models import StockReceipt, StockReceiptItem, Stock, StockMovement
from .forms import (StockReceiptForm, StockReceiptItemFormSet,)
from .services import confirm_stock_receipt
from branches.models import Branch
from catalog.models import Product

from django.db.models import Max
from .models import StockAdjustment, StockAdjustmentItem
from .forms import StockAdjustmentForm, StockAdjustmentItemFormSet
from .services import confirm_stock_adjustment
from django.http import JsonResponse
from .models import StockTransfer, StockTransferItem
from .forms import StockTransferForm, StockTransferItemFormSet

from django.utils.dateparse import parse_date
from django.core.paginator import Paginator
from .services import (
    ship_stock_transfer,
    receive_stock_transfer,
    )
    
# =====================================
# STOCK RECEIPT LIST
# =====================================

@login_required
def stock_receipt_list(request):

    receipts = (
        StockReceipt.objects
        .select_related(
            'branch',
            'created_by',
            'received_by'
        )
        .annotate(
            total_items=Sum('items__quantity')
        )
        .order_by('-created_at')
    )

    return render(
        request,
        'inventory/stock_receipt_list.html',
        {
            'receipts': receipts,
        }
    )


# =====================================
# STOCK RECEIPT CREATE
# =====================================


@login_required
def stock_receipt_create(request):

    if request.method == 'POST':

        form = StockReceiptForm(request.POST)

        formset = StockReceiptItemFormSet(request.POST)

        if form.is_valid() and formset.is_valid():

            try:
                with transaction.atomic():

                    receipt = form.save(commit=False)
                    receipt.created_by = request.user
                    receipt.status = 'draft'
                    
                    # สร้างเลขที่ใบรับสินค้าชั่วคราว
                    today = timezone.localdate()
                    prefix = f"RECEIPT-{today.strftime('%Y%m%d')}"

                    last_receipt = StockReceipt.objects.filter(
                         receipt_number__startswith=prefix
                    ).order_by('-receipt_number').first()

                    if last_receipt:
                        last_number = int(last_receipt.receipt_number.split('-')[-1])
                        next_number = last_number + 1
                    else:
                        next_number = 1

                    receipt.receipt_number = f"{prefix}-{next_number:04d}"

                    receipt.save()

                    formset.instance = receipt

                    items = formset.save(commit=False)

                    if not items:
                        raise ValidationError(
                            'กรุณาเพิ่มรายการสินค้าอย่างน้อย 1 รายการ'
                        )

                    for item in items:

                        product = item.product

                        item.product_name = product.name
                        item.sku = product.sku
                        item.unit = product.unit

                        item.line_total = (
                            item.quantity * item.unit_cost
                        )

                        item.save()

                    for deleted_item in formset.deleted_objects:
                        deleted_item.delete()

                    messages.success(
                        request,
                        'สร้างใบรับสินค้าเรียบร้อยแล้ว'
                    )

                    return redirect(
                        'stock_receipt_detail',
                        pk=receipt.pk
                    )

            except ValidationError as e:

                messages.error(
                    request,
                    '; '.join(e.messages)
                )

        else:

            messages.error(
                request,
                'กรุณาตรวจสอบข้อมูลใบรับสินค้าและรายการสินค้า'
            )

    else:

        form = StockReceiptForm()
        formset = StockReceiptItemFormSet()

    return render(
        request,
        'inventory/stock_receipt_form.html',
        {
            'form': form,
            'formset': formset,
        }
    )



# =====================================
# STOCK RECEIPT DETAIL
# =====================================

@login_required
def stock_receipt_detail(request, pk):

    receipt = get_object_or_404(
        StockReceipt.objects.select_related(
            'branch',
            'created_by',
            'received_by'
        ).prefetch_related('items__product'),
        pk=pk
    )

    total_amount = sum(
        (
            item.line_total
            for item in receipt.items.all()
        ),
        Decimal('0.00')
    )

    return render(
        request,
        'inventory/stock_receipt_detail.html',
        {
            'receipt': receipt,
            'total_amount': total_amount,
        }
    )
@login_required
@require_POST
def stock_receipt_confirm(request, pk):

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
            f'ยืนยันรับสินค้า {receipt.receipt_number or receipt.pk} เรียบร้อยแล้ว'
        )

    except ValidationError as e:
        messages.error(
            request,
            '; '.join(e.messages)
        )

    return redirect(
        'stock_receipt_detail',
        pk=receipt.pk
    )
    
@login_required
def stock_overview(request):

    stocks = (
        Stock.objects
        .select_related(
            'branch',
            'product',
            'product__category'
        )
        .order_by(
            'branch__branch_name',
            'product__name'
        )
    )

    # FILTER BRANCH
    branch_id = request.GET.get('branch')

    if branch_id:
        stocks = stocks.filter(
            branch_id=branch_id
        )

    # SEARCH
    search = request.GET.get('q', '').strip()

    if search:
        stocks = stocks.filter(
            Q(product__name__icontains=search) |
            Q(product__sku__icontains=search) |
            Q(branch__branch_name__icontains=search)
        )

    total_products = stocks.count()

    total_quantity = stocks.aggregate(
        total=Sum('quantity')
    )['total'] or 0

    branches = Branch.objects.filter(
        is_active=True
    ).order_by('branch_name')

    context = {
        'stocks': stocks,
        'branches': branches,
        'selected_branch': branch_id,
        'search': search,
        'total_products': total_products,
        'total_quantity': total_quantity,
    }

    return render(
        request,
        'inventory/stock_overview.html',
        context
    )
@login_required
def stock_movement_list(request):

    movements = (
        StockMovement.objects
        .select_related(
            'branch',
            'product',
            'created_by'
        )
        .order_by('-created_at')
    )

    # =====================================
    # FILTER BRANCH
    # =====================================
    branch_id = request.GET.get('branch', '').strip()

    if branch_id:
        movements = movements.filter(
            branch_id=branch_id
        )

    # =====================================
    # FILTER MOVEMENT TYPE
    # =====================================
    movement_type = request.GET.get(
        'movement_type', ''
    ).strip()

    if movement_type:
        movements = movements.filter(
            movement_type=movement_type
        )

    # =====================================
    # FILTER DATE RANGE
    # =====================================
    date_from = request.GET.get('date_from', '').strip()
    date_to = request.GET.get('date_to', '').strip()

    try:
        if date_from:
            start_date = datetime.strptime(
                date_from, '%Y-%m-%d'
            ).date()

            start_datetime = timezone.make_aware(
                datetime.combine(start_date, time.min)
            )

            movements = movements.filter(
                created_at__gte=start_datetime
            )

        if date_to:
            end_date = datetime.strptime(
                date_to, '%Y-%m-%d'
            ).date()

            next_day = end_date + timedelta(days=1)

            end_datetime = timezone.make_aware(
                datetime.combine(next_day, time.min)
            )

            movements = movements.filter(
                created_at__lt=end_datetime
            )

    except ValueError:
        messages.error(request, 'รูปแบบวันที่ไม่ถูกต้อง')

    # =====================================
    # SEARCH
    # =====================================
    search = request.GET.get('q', '').strip()

    if search:
        movements = movements.filter(
            Q(product__name__icontains=search) |
            Q(product__sku__icontains=search) |
            Q(branch__branch_name__icontains=search) |
            Q(reference__icontains=search)
        )

    # =====================================
    # SUMMARY
    # =====================================
    total_records = movements.count()

    total_quantity = movements.aggregate(
        total=Sum('quantity')
    )['total'] or 0

    # =====================================
    # CONTEXT
    # =====================================
    context = {
        'movements': movements,
        'branches': Branch.objects.filter(
            is_active=True
        ).order_by('branch_name'),

        'movement_choices': StockMovement.MOVEMENT_CHOICES,

        'selected_branch': branch_id,
        'selected_movement_type': movement_type,
        'date_from': date_from,
        'date_to': date_to,
        'search': search,

        'total_records': total_records,
        'total_quantity': total_quantity,
    }

    return render(
        request,
        'inventory/stock_movement_list.html',
        context
    )

# =====================================
# STOCK ADJUSTMENT LIST
# =====================================

@login_required
def stock_adjustment_list(request):

    adjustments = (
        StockAdjustment.objects
        .select_related(
            'branch',
            'created_by',
            'adjusted_by',
        )
        .annotate(
            total_items=Count('items')
        )
        .order_by('-created_at')
    )

    return render(
        request,
        'inventory/stock_adjustment_list.html',
        {
            'adjustments': adjustments,
        }
    )

# =====================================
# STOCK ADJUSTMENT CREATE
# =====================================

@login_required
def stock_adjustment_create(request):

    if request.method == 'POST':

        form = StockAdjustmentForm(request.POST)

        formset = StockAdjustmentItemFormSet(
            request.POST
        )

        if form.is_valid() and formset.is_valid():

            with transaction.atomic():

                adjustment = form.save(commit=False)

                adjustment.created_by = request.user
                adjustment.status = 'draft'
                
                # สร้างเลขที่ใบปรับปรุง ใน views inventory
                today = timezone.localdate()
                prefix = f"ADJUST-{today.strftime('%Y%m%d')}"

                last_adjustment = StockAdjustment.objects.filter(
                    adjustment_number__startswith=prefix
                ).order_by('-adjustment_number').first()

                if last_adjustment:
                    last_number = int(last_adjustment.adjustment_number.split('-')[-1])
                    next_number = last_number + 1
                else:
                    next_number = 1

                adjustment.adjustment_number = f"{prefix}-{next_number:04d}"

                adjustment.save()

                formset.instance = adjustment

                items = formset.save(commit=False)

                for deleted_item in formset.deleted_objects:
                    deleted_item.delete()

                for item in items:

                    item.adjustment = adjustment

                    # เก็บข้อมูลสินค้า ณ เวลาสร้างเอกสาร
                    item.product_name = item.product.name
                    item.sku = item.product.sku
                    item.unit = item.product.unit
                    item.unit_cost = item.product.cost_price
                    item.quantity_before = 0
                    item.difference = 0
                    item.line_total = 0

                    item.save()

            messages.success(
                request,
                f'สร้างเอกสารปรับปรุงสต็อกเรียบร้อยแล้ว'
            )

            return redirect(
                'stock_adjustment_detail',
                pk=adjustment.pk
            )

    else:

        form = StockAdjustmentForm()

        formset = StockAdjustmentItemFormSet()

    return render(
        request,
        'inventory/stock_adjustment_form.html',
        {
            'form': form,
            'formset': formset,
        }
    )

# =====================================
# STOCK ADJUSTMENT DETAIL
# =====================================

@login_required
def stock_adjustment_detail(request, pk):

    adjustment = get_object_or_404(
        StockAdjustment.objects
        .select_related(
            'branch',
            'created_by',
            'adjusted_by',
        )
        .prefetch_related(
            'items__product'
        ),
        pk=pk
    )

    total_amount = adjustment.items.aggregate(
        total=Sum('line_total')
    )['total'] or 0

    return render(
        request,
        'inventory/stock_adjustment_detail.html',
        {
            'adjustment': adjustment,
            'total_amount': total_amount,
        }
    )

# =====================================
# STOCK ADJUSTMENT CONFIRM
# =====================================

@login_required
@require_POST
def stock_adjustment_confirm(request, pk):

    adjustment = get_object_or_404(
        StockAdjustment,
        pk=pk
    )

    try:

        confirm_stock_adjustment(
            adjustment_id=adjustment.pk,
            user=request.user
        )

        messages.success(
            request,
            f'ยืนยันปรับปรุงสต็อก '
            f'{adjustment.adjustment_number or adjustment.pk} เรียบร้อยแล้ว'
        )

    except ValidationError as e:

        messages.error(
            request,
            '; '.join(e.messages)
        )

    return redirect(
        'stock_adjustment_detail',
        pk=adjustment.pk
    )

# =====================================
# STOCK ADJUSTMENT PRODUCT STOCK API
# =====================================

@login_required
@require_GET
def stock_adjustment_product_stock(request):

    branch_id = request.GET.get('branch_id')
    product_id = request.GET.get('product_id')

    if not branch_id or not product_id:
        return JsonResponse({
            'success': False,
            'message': 'กรุณาเลือกสาขาและสินค้า'
        }, status=400)

    stock = Stock.objects.filter(
        branch_id=branch_id,
        product_id=product_id
    ).first()

    quantity = stock.quantity if stock else 0

    return JsonResponse({
        'success': True,
        'quantity': str(quantity)
    })

@login_required
@require_GET
def stock_adjustment_product_unit(request):

    product_id = request.GET.get('product_id')

    if not product_id:
        return JsonResponse({
            'success': False,
            'message': 'กรุณาเลือกสินค้า'
        }, status=400)

    product = Product.objects.filter(
        pk=product_id
    ).first()

    if not product:
        return JsonResponse({
            'success': False,
            'message': 'ไม่พบสินค้า'
        }, status=404)

    return JsonResponse({
        'success': True,
        'unit': product.unit,
        'unit_display': product.get_unit_display()
    })
    
@login_required
def stock_transfer_list(request):

    transfers = (
        StockTransfer.objects
        .select_related(
            'from_branch',
            'to_branch',
            'created_by'
        )
        .annotate(
            total_items=Count('items')
        )
        .order_by('-created_at')
    )

    return render(
        request,
        'inventory/stock_transfer_list.html',
        {
            'transfers': transfers,
        }
    )

@login_required
def stock_transfer_create(request):

    if request.method == 'POST':

        form = StockTransferForm(request.POST)

        formset = StockTransferItemFormSet(request.POST)

        if form.is_valid() and formset.is_valid():

            with transaction.atomic():

                transfer = form.save(commit=False)

                transfer.created_by = request.user
                transfer.status = 'draft'
                
                # สร้างเลขที่ใบขนย้าย
                today = timezone.localdate()
                prefix = f"TRANSFER-{today.strftime('%Y%m%d')}"

                last_transfer = StockTransfer.objects.filter(
                    transfer_number__startswith=prefix
                ).order_by('-transfer_number').first()

                if last_transfer:
                    last_number = int(last_transfer.transferr.split('-')[-1])
                    next_number = last_number + 1
                else:
                    next_number = 1

                transfer.transfer_number = f"{prefix}-{next_number:04d}"

                transfer.save()

                # บันทึกรายการขนย้าย
                formset.instance = transfer

                items = formset.save(commit=False)

                for deleted_item in formset.deleted_objects:
                    deleted_item.delete()

                for item in items:

                    item.transfer = transfer

                    item.product_name = item.product.name
                    item.sku = item.product.sku
                    item.unit = item.product.get_unit_display()
                    item.unit_cost = item.product.cost_price or 0
                    item.line_total = item.quantity * item.unit_cost

                    item.save()

            messages.success(
                request,
                'สร้างเอกสารโอนสินค้าสำเร็จ'
            )

            return redirect(
                'stock_transfer_detail',
                pk=transfer.pk
            )

    else:

        form = StockTransferForm()
        formset = StockTransferItemFormSet()

    return render(
        request,
        'inventory/stock_transfer_form.html',
        {
            'form': form,
            'formset': formset,
        }
    )

@login_required
def stock_transfer_detail(request, pk):

    transfer = get_object_or_404(
        StockTransfer.objects
        .select_related(
            'from_branch',
            'to_branch',
            'created_by',
            'shipped_by',
            'received_by'
        )
        .prefetch_related(
            'items__product'
        ),
        pk=pk
    )

    total_amount = transfer.items.aggregate(
        total=Sum('line_total')
    )['total'] or 0

    return render(
        request,
        'inventory/stock_transfer_detail.html',
        {
            'transfer': transfer,
            'total_amount': total_amount,
        }
    )

@login_required
@require_POST
def stock_transfer_ship(request, pk):

    transfer = get_object_or_404(
        StockTransfer,
        pk=pk
    )

    try:

        ship_stock_transfer(
            transfer_id=transfer.pk,
            user=request.user
        )

        messages.success(
            request,
            'ยืนยันส่งสินค้าเรียบร้อยแล้ว ระบบตัดสต็อกสาขาต้นทางแล้ว'
        )

    except ValueError as e:

        messages.error(request, str(e))

    return redirect(
        'stock_transfer_detail',
        pk=pk
    )

@login_required
@require_POST
def stock_transfer_receive(request, pk):

    transfer = get_object_or_404(
        StockTransfer,
        pk=pk
    )

    try:

        receive_stock_transfer(
            transfer_id=transfer.pk,
            user=request.user
        )

        messages.success(
            request,
            'ยืนยันรับสินค้าเรียบร้อยแล้ว ระบบเพิ่มสต็อกสาขาปลายทางแล้ว'
        )

    except ValueError as e:

        messages.error(request, str(e))

    return redirect(
        'stock_transfer_detail',
        pk=pk
    )

@login_required
@require_GET
def stock_transfer_product_stock(request):

    branch_id = request.GET.get('branch_id')
    product_id = request.GET.get('product_id')

    if not branch_id or not product_id:
        return JsonResponse({
            'success': False,
            'message': 'กรุณาระบุสาขาและสินค้า'
        }, status=400)

    stock = Stock.objects.filter(
        branch_id=branch_id,
        product_id=product_id
    ).first()

    quantity = stock.quantity if stock else 0

    return JsonResponse({
        'success': True,
        'quantity': str(quantity)
    })


@login_required
def stock_transfer_report(request):

    branches = Branch.objects.filter(
        is_active=True
    ).order_by('branch_name')

    start_date = request.GET.get('start_date', '')
    end_date = request.GET.get('end_date', '')

    from_branch_id = request.GET.get('from_branch', '')
    to_branch_id = request.GET.get('to_branch', '')
    status = request.GET.get('status', '')
    search = request.GET.get('search', '')

    transfers = (
        StockTransfer.objects
        .select_related(
            'from_branch',
            'to_branch',
            'created_by'
        )
        .annotate(
            total_items=Count('items'),
            total_value=Sum('items__line_total')
        )
        .order_by('-created_at')
    )

    
    # Filter วันที่เริ่มต้น
    if start_date:
        start_date_obj = parse_date(start_date)

        if start_date_obj:
            start_datetime = timezone.make_aware(
                datetime.combine(
                    start_date_obj,
                    time.min
                )
            )

            transfers = transfers.filter(
                created_at__gte=start_datetime
            )

    # Filter วันที่สิ้นสุด
    if end_date:
        end_date_obj = parse_date(end_date)

        if end_date_obj:
            end_datetime = timezone.make_aware(
                datetime.combine(
                    end_date_obj + timedelta(days=1),
                    time.min
                )
            )

            transfers = transfers.filter(
                created_at__lt=end_datetime
            )

    # Filter สาขาต้นทาง
    if from_branch_id:
        transfers = transfers.filter(
            from_branch_id=from_branch_id
        )

    # Filter สาขาปลายทาง
    if to_branch_id:
        transfers = transfers.filter(
            to_branch_id=to_branch_id
        )

    # Filter สถานะ
    if status:
        transfers = transfers.filter(
            status=status
        )

    # Search เลขที่เอกสาร
    if search:
        transfers = transfers.filter(
            transfer_number__icontains=search
        )

    
    # Summary
    summary = transfers.aggregate(
        total_documents=Count('id'),
        total_value=Sum('items__line_total')
    )

    # Pagination แบ่งหน้าคราวละ 10 
    paginator = Paginator(transfers, 10)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    return render(
        request,
        'inventory/stock_transfer_report.html',
        {
            'transfers': page_obj,
            'page_obj': page_obj,
            'paginator': paginator,
            'summary': summary,
            'branches': branches,
            'start_date': start_date,
            'end_date': end_date,
            'from_branch_id': from_branch_id,
            'to_branch_id': to_branch_id,
            'status': status,
            'search': search,
        }
    )


@login_required
def stock_tempreceipt_create(request):

    if request.method == 'POST':

        form = StockReceiptForm(request.POST)
        formset = StockReceiptItemFormSet(request.POST)

        if form.is_valid() and formset.is_valid():

            try:
                with transaction.atomic():

                    receipt = form.save(commit=False)
                    receipt.created_by = request.user
                    receipt.status = 'draft'

                    # แยก Manual Receipt ออกจาก PO Receipt
                    receipt.purchase_order = None
                    receipt.po_receipt_number = None

                    # สร้างเลขที่ใบรับสินค้าชั่วคราว
                    today = timezone.localdate()
                    prefix = f"RECEIPT-{today.strftime('%Y%m%d')}"

                    last_receipt = (
                        StockReceipt.objects
                        .select_for_update()
                        .filter(
                            receipt_number__startswith=f"{prefix}-"
                        )
                        .order_by('-receipt_number')
                        .first()
                    )

                    if last_receipt:
                        last_number = int(
                            last_receipt.receipt_number.split('-')[-1]
                        )
                        next_number = last_number + 1
                    else:
                        next_number = 1

                    receipt.receipt_number = (
                        f"{prefix}-{next_number:04d}"
                    )

                    receipt.save()

                    formset.instance = receipt

                    items = formset.save(commit=False)

                    if not items:
                        raise ValidationError(
                            'กรุณาเพิ่มรายการสินค้าอย่างน้อย 1 รายการ'
                        )

                    for item in items:

                        product = item.product

                        item.product_name = product.name
                        item.sku = product.sku
                        item.unit = product.unit

                        item.line_total = (
                            item.quantity * item.unit_cost
                        )

                        item.save()

                    for deleted_item in formset.deleted_objects:
                        deleted_item.delete()

                    messages.success(
                        request,
                        'สร้างใบรับสินค้าชั่วคราวเรียบร้อยแล้ว'
                    )

                    return redirect(
                        'stock_receipt_detail',
                        pk=receipt.pk
                    )

            except ValidationError as e:

                messages.error(
                    request,
                    '; '.join(e.messages)
                )

        else:

            messages.error(
                request,
                'กรุณาตรวจสอบข้อมูลใบรับสินค้าและรายการสินค้า'
            )

    else:

        form = StockReceiptForm()
        formset = StockReceiptItemFormSet()

    return render(
        request,
        'inventory/stock_tempreceipt_form.html',
        {
            'form': form,
            'formset': formset,
        }
    )
