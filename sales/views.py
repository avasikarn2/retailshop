
from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Q
from django.db.models import Sum
from decimal import Decimal
from .models import Sale
from branches.models import Branch
from django.contrib import messages
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db import transaction
from django.core.exceptions import ValidationError

from django.db.models import Count, Q
from django.core.paginator import Paginator

from django.utils import timezone
from django.db.models import Max
from .models import Sale, SaleItem
from .forms import SaleForm, SaleItemFormSet , PaymentForm
from .services import complete_sale
from .models import SalesReturn, SalesReturnItem

from .forms import SalesReturnForm
from .forms import SalesReturnItemFormSet
from .services import complete_sales_return

from django.views.decorators.http import require_POST

@login_required
@require_POST
def sales_return_complete(request, pk):

    try:
        sales_return = complete_sales_return(
            return_id=pk,
            user=request.user
        )

        messages.success(
            request,
            f'ยืนยันรับคืนสินค้า {sales_return.return_number or sales_return.pk} เรียบร้อยแล้ว'
        )

    except ValidationError as e:
        messages.error(request, e.messages[0])

    except SalesReturn.DoesNotExist:
        messages.error(
            request,
            'ไม่พบเอกสารรับคืนสินค้าที่ต้องการ'
        )

    return redirect(
        'sales_return_detail',
        pk=pk
    )

@login_required
def sales_list(request):

    sales = Sale.objects.select_related(
        'branch',
        'cashier',
    ).all()

    # =====================================
    # FILTER BY ROLE
    # User: เห็นเฉพาะรายการขายของตัวเอง
    # Staff: เห็นรายการขายทั้งหมด
    # =====================================
    if request.user.profile.role == 'user':
        sales = sales.filter(
            cashier=request.user
        )

    # =====================================
    # SEARCH
    # =====================================
    search = request.GET.get('search', '').strip()

    if search:
        sales = sales.filter(
            Q(sale_number__icontains=search) |
            Q(cashier__username__icontains=search) |
            Q(cashier__first_name__icontains=search) |
            Q(cashier__last_name__icontains=search)
        )

    # =====================================
    # FILTER BRANCH
    # =====================================
    branch_id = request.GET.get('branch', '')

    if branch_id:
        sales = sales.filter(
            branch_id=branch_id
        )

    # =====================================
    # FILTER STATUS
    # =====================================
    status = request.GET.get('status', '')

    if status:
        sales = sales.filter(
            status=status
        )

    # =====================================
    # ORDERING
    # =====================================
    sales = sales.order_by('-created_at')

    # =====================================
    # PAGINATION
    # =====================================
    paginator = Paginator(sales, 20)

    page_number = request.GET.get('page')

    page_obj = paginator.get_page(page_number)

    # =====================================
    # CONTEXT
    # =====================================
    context = {
        'page_obj': page_obj,
        'sales': page_obj.object_list,

        'branches': Branch.objects.filter(
            is_active=True
        ).order_by('branch_name'),

        'search': search,
        'selected_branch': branch_id,
        'selected_status': status,

        'status_choices': Sale.STATUS_CHOICES,
    }

    return render(
        request,
        'sales/sales_list.html',
        context
    )

# =====================================
# SALE CREATE
# สร้างใบขาย
# =====================================
@login_required
def sales_create(request):

    if request.method == 'POST':
        sale_form = SaleForm(request.POST)
        formset = SaleItemFormSet(request.POST)

        if sale_form.is_valid() and formset.is_valid():

            valid_items = [
                data
                for data in formset.cleaned_data
                if data
                and not data.get('DELETE', False)
                and data.get('product')
            ]

            if not valid_items:
                messages.error(request, 'กรุณาเพิ่มรายการสินค้าอย่างน้อย 1 รายการ')

            else:
                try:
                    with transaction.atomic():

                        sale = sale_form.save(commit=False)
                        sale.status = 'draft'

                        # =====================================
                        # กำหนดแคชเชียร์ตามสิทธิ์ผู้ใช้งาน
                        # =====================================
                        if request.user.profile.role == 'user':
                            sale.cashier = request.user

                        # คำนวณยอดเงิน
                        subtotal = Decimal('0.00')
                        items_data = []

                        for data in valid_items:

                            product = data['product']
                            quantity = data['quantity']
                            unit_price = data['unit_price']
                            item_discount = data.get(
                                'discount_amount'
                            ) or Decimal('0.00')

                            gross_total = quantity * unit_price
                            line_total = gross_total - item_discount

                            if item_discount > gross_total:
                                raise ValueError(
                                    f'ส่วนลดสินค้า {product.name} มากกว่ามูลค่าสินค้า'
                                )

                            subtotal += gross_total

                            items_data.append({
                                'product': product,
                                'quantity': quantity,
                                'unit_price': unit_price,
                                'item_discount': item_discount,
                                'line_total': line_total,
                            })

                        
                            sale.subtotal = subtotal
                            sale.total_amount = (sum((item['line_total'] for item in items_data), Decimal('0.00')) - item_discount
                            ).quantize(Decimal('0.01'))

                            # สร้างเลขที่ใบขาย
                            today = timezone.localdate()
                            prefix = f"SALE-{today.strftime('%Y%m%d')}"

                            last_sale = Sale.objects.filter(
                                sale_number__startswith=prefix
                            ).order_by('-sale_number').first()

                            if last_sale:
                                last_number = int(last_sale.sale_number.split('-')[-1])
                                next_number = last_number + 1
                            else:
                                next_number = 1

                            sale.sale_number = f"{prefix}-{next_number:04d}"

                            sale.save()


                        # บันทึกรายการสินค้า
                        for data in items_data:

                            product = data['product']

                            SaleItem.objects.create(
                                sale=sale,
                                product=product,
                                product_name=product.name,
                                sku=product.sku,
                                unit=product.unit,
                                quantity=data['quantity'],
                                cost_price=product.cost_price,
                                unit_price=data['unit_price'],
                                discount_amount=data['item_discount'],
                                line_total=data['line_total'],
                            )

                    messages.success(
                        request,
                        'สร้างใบขายเรียบร้อยแล้ว'
                    )

                    return redirect(
                        'sales_detail',
                        pk=sale.pk
                    )

                except (ValueError, TypeError) as e:
                    messages.error(request, str(e))

    else:
        sale_form = SaleForm(initial={
            'cashier': request.user,
            'discount_amount': Decimal('0.00'),
        })

        formset = SaleItemFormSet()

    context = {
        'sale_form': sale_form,
        'formset': formset,
    }

    return render(
        request,
        'sales/sales_form.html',
        context
    )

@login_required
def sales_payment_create(request, pk):

    # จำกัด User ให้เข้าถึงใบขายของตัวเองเท่านั้น
    sale_queryset = Sale.objects.select_related(
        'branch',
        'cashier'
    )

    if request.user.profile.role == 'user':
        sale_queryset = sale_queryset.filter(
            cashier=request.user
        )

    sale = get_object_or_404(
        sale_queryset,
        pk=pk
    )

    if sale.status != 'draft':
        messages.error(
            request,
            'ใบขายนี้ไม่อยู่ในสถานะร่างรายการ'
        )
        return redirect('sales_detail', pk=sale.pk)

    if request.method == 'POST':
        form = PaymentForm(request.POST)

        if form.is_valid():

            try:
                with transaction.atomic():

                    # ตรวจสอบสิทธิ์อีกครั้งพร้อม Lock
                    locked_queryset = Sale.objects.select_for_update()

                    if request.user.profile.role == 'user':
                        locked_queryset = locked_queryset.filter(
                            cashier=request.user
                        )

                    sale = get_object_or_404(
                        locked_queryset,
                        pk=pk
                    )

                    if sale.status != 'draft':
                        messages.error(
                            request,
                            'ใบขายนี้ไม่อยู่ในสถานะร่างรายการ'
                        )
                        return redirect(
                            'sales_detail',
                            pk=sale.pk
                        )

                    total_paid = sale.payments.aggregate(
                        total=Sum('amount')
                    )['total'] or Decimal('0.00')

                    balance = sale.total_amount - total_paid
                    amount = form.cleaned_data['amount']

                    if amount > balance:
                        messages.error(
                            request,
                            'จำนวนเงินที่รับชำระเกินยอดคงเหลือ'
                        )

                    else:
                        payment = form.save(commit=False)
                        payment.sale = sale
                        payment.save()

                        messages.success(
                            request,
                            'บันทึกการชำระเงินเรียบร้อยแล้ว'
                        )

                        return redirect(
                            'sales_detail',
                            pk=sale.pk
                        )

            except Exception as e:
                messages.error(
                    request,
                    f'ไม่สามารถบันทึกการชำระเงินได้: {e}'
                )

    else:
        form = PaymentForm()

    total_paid = sale.payments.aggregate(
        total=Sum('amount')
    )['total'] or Decimal('0.00')

    balance = sale.total_amount - total_paid

    return render(
        request,
        'sales/sales_payment_form.html',
        {
            'sale': sale,
            'form': form,
            'total_paid': total_paid,
            'balance': balance,
        }
    )

@login_required
def sales_complete(request, pk):

    if request.method != 'POST':
        return redirect('sales_detail', pk=pk)

    # จำกัด User ให้ยืนยันการขายของตัวเองเท่านั้น
    sale_queryset = Sale.objects.all()

    if request.user.profile.role == 'user':
        sale_queryset = sale_queryset.filter(
            cashier=request.user
        )

    sale = get_object_or_404(
        sale_queryset,
        pk=pk
    )

    try:
        sale = complete_sale(
            sale_id=sale.pk,
            user=request.user
        )

        messages.success(
            request,
            f'ยืนยันการขาย {sale.sale_number} เรียบร้อยแล้ว'
        )

    except ValidationError as e:
        messages.error(
            request,
            'ไม่สามารถยืนยันการขายได้: ' + ' '.join(e.messages)
        )

    except Exception as e:
        messages.error(
            request,
            f'เกิดข้อผิดพลาดในการยืนยันการขาย: {e}'
        )

    return redirect('sales_detail', pk=pk)

# =====================================
# SALE DETAIL
# รายละเอียดใบขาย
# =====================================

@login_required
def sales_detail(request, pk):

    sale_queryset = Sale.objects.select_related(
        'branch',
        'cashier',
    ).prefetch_related(
        'items__product',
        'payments',
    )

    # =====================================
    # FILTER BY ROLE
    # User: เข้าถึงเฉพาะรายการขายของตัวเอง
    # Staff: เข้าถึงรายการขายทั้งหมด
    # =====================================
    if request.user.profile.role == 'user':
        sale_queryset = sale_queryset.filter(
            cashier=request.user
        )

    sale = get_object_or_404(
        sale_queryset,
        pk=pk
    )

    items = sale.items.all()
    payments = sale.payments.all()

    total_quantity = (
        items.aggregate(total=Sum('quantity'))['total']
        or Decimal('0.000')
    )

    total_item_discount = (
        items.aggregate(total=Sum('discount_amount'))['total']
        or Decimal('0.00')
    )

    total_paid = (
        payments.aggregate(total=Sum('amount'))['total']
        or Decimal('0.00')
    )

    balance = sale.total_amount - total_paid

    context = {
        'sale': sale,
        'items': items,
        'payments': payments,
        'total_quantity': total_quantity,
        'total_item_discount': total_item_discount,
        'total_paid': total_paid,
        'balance': balance,
    }

    return render(
        request,
        'sales/sales_detail.html',
        context
    )


@login_required
def sales_return_create(request):

    # ตรวจสอบสิทธิ์การรับคืนสินค้า
    if request.user.profile.role not in ['staff', 'director']:
        messages.error(
            request,
            'คุณไม่มีสิทธิ์เข้าถึงระบบรับคืนสินค้า'
        )
        return redirect('sales_list')

    if request.method == 'POST':
        form = SalesReturnForm(request.POST)

        if form.is_valid():
            sales_return = form.save(commit=False)

            # ตรวจสอบใบขาย
            sale = sales_return.sale

            if sale.status != 'completed':
                messages.error(
                    request,
                    'สามารถรับคืนสินค้าได้เฉพาะใบขายที่สำเร็จแล้ว'
                )
                return redirect('sales_list')

            # กำหนดข้อมูลเอกสาร
            sales_return.branch = sale.branch
            sales_return.created_by = request.user

            # สร้างเลขที่ใบคืนสินค้า
            today = timezone.localdate()
            prefix = f"SR-{today.strftime('%Y%m%d')}"

            last_return = SalesReturn.objects.filter(
                return_number__startswith=prefix
            ).order_by('-return_number').first()

            if last_return:
                last_number = int(
                    last_return.return_number.split('-')[-1]
                )
                next_number = last_number + 1
            else:
                next_number = 1

            sales_return.return_number = (
                f"{prefix}-{next_number:04d}"
            )

            sales_return.save()

            messages.success(
                request,
                'สร้างเอกสารรับคืนสินค้าเรียบร้อยแล้ว'
            )

            return redirect(
                'sales_return_detail',
                pk=sales_return.pk
            )

    else:
        form = SalesReturnForm()

    context = {
        'form': form,
    }

    return render(
        request,
        'sales/sales_return_form.html',
        context
    )

@login_required
def sales_return_detail(request, pk):

    # ตรวจสอบสิทธิ์การเข้าถึงเอกสารรับคืนสินค้า
    if request.user.profile.role not in ['staff', 'director']:
        messages.error(
            request,
            'คุณไม่มีสิทธิ์เข้าถึงเอกสารรับคืนสินค้า'
        )
        return redirect('sales_list')

    sales_return = get_object_or_404(
        SalesReturn.objects.select_related(
            'sale',
            'branch',
            'created_by',
            'received_by',
        ).prefetch_related('items'),
        pk=pk
    )

    # ส่วนโค้ดที่เหลือของคุณใช้เหมือนเดิม
    if request.method == 'POST':

        if sales_return.status != 'draft':
            messages.error(
                request,
                'เอกสารนี้ไม่สามารถแก้ไขรายการได้'
            )
            return redirect(
                'sales_return_detail',
                pk=sales_return.pk
            )

        formset = SalesReturnItemFormSet(
            request.POST,
            instance=sales_return,
            form_kwargs={
                'sale': sales_return.sale,
            }
        )

        if formset.is_valid():

            selected_items = []
            duplicate_items = set()

            for form in formset.forms:
                if not form.cleaned_data or form.cleaned_data.get('DELETE'):
                    continue

                sale_item = form.cleaned_data.get('sale_item')
                quantity = form.cleaned_data.get('quantity')

                if not sale_item or not quantity:
                    continue

                if sale_item.pk in duplicate_items:
                    form.add_error(
                        'sale_item',
                        'สินค้าเดียวกันมีรายการซ้ำในเอกสาร'
                    )
                    break

                duplicate_items.add(sale_item.pk)

                # ตรวจสอบจำนวนที่เคยรับคืนสำเร็จแล้ว
                returned = SalesReturnItem.objects.filter(
                    sale_item=sale_item,
                    sales_return__status='completed'
                ).aggregate(
                    total=Sum('quantity')
                )['total'] or Decimal('0')

                available = sale_item.quantity - returned

                if quantity > available:
                    form.add_error(
                        'quantity',
                        f'จำนวนคืนเกินจำนวนที่สามารถคืนได้ '
                        f'(คงเหลือ {available})'
                    )
                    break

                selected_items.append((form, sale_item, quantity))

            if not any(form.errors for form in formset.forms):

                # บันทึกรายการที่เพิ่มหรือลบ
                for form in formset.forms:

                    if not form.cleaned_data:
                        continue

                    if form.cleaned_data.get('DELETE'):
                        if form.instance.pk:
                            form.instance.delete()
                        continue

                    sale_item = form.cleaned_data.get('sale_item')
                    quantity = form.cleaned_data.get('quantity')

                    if not sale_item or not quantity:
                        continue

                    item = form.save(commit=False)

                    # เก็บข้อมูลสินค้า ณ เวลารับคืน
                    item.sales_return = sales_return
                    item.sale_item = sale_item
                    item.product_name = sale_item.product_name
                    item.sku = sale_item.sku
                    item.unit = sale_item.unit
                    item.quantity = quantity
                    item.unit_price = sale_item.unit_price
                    item.line_total = quantity * sale_item.unit_price

                    item.save()

                # คำนวณมูลค่ารวมเอกสาร
                total = sales_return.items.aggregate(
                    total=Sum('line_total')
                )['total'] or Decimal('0')

                sales_return.total_amount = total
                sales_return.save(update_fields=['total_amount'])

                messages.success(
                    request,
                    'บันทึกรายการสินค้ารับคืนเรียบร้อยแล้ว'
                )

                return redirect(
                    'sales_return_detail',
                    pk=sales_return.pk
                )

    else:
        formset = SalesReturnItemFormSet(
            instance=sales_return,
            form_kwargs={
                'sale': sales_return.sale,
            }
        )

    context = {
        'sales_return': sales_return,
        'formset': formset,
    }

    return render(
        request,
        'sales/sales_return_detail.html',
        context
    )


@login_required
def sales_return_list(request):
    
     # ตรวจสอบสิทธิ์การเข้าถึงเอกสารรับคืนสินค้า
    if request.user.profile.role not in ['staff', 'director']:
        messages.error(
            request,
            'คุณไม่มีสิทธิ์เข้าถึงเอกสารรับคืนสินค้า'
        )
        return redirect('sales_list')

    sales_returns = (
        SalesReturn.objects
        .select_related(
            'sale',
            'branch',
            'created_by',
            'received_by',
        )
        .annotate(
            item_count=Count('items')
        )
        .order_by('-created_at')
    )

    # ==============================
    # FILTER: ค้นหาเลขที่เอกสาร / ใบขาย
    # ==============================
    search = request.GET.get('search', '').strip()

    if search:
        sales_returns = sales_returns.filter(
            Q(return_number__icontains=search)
            | Q(sale__sale_number__icontains=search)
        )

    # ==============================
    # FILTER: สาขา
    # ==============================
    branch_id = request.GET.get('branch', '')

    if branch_id:
        sales_returns = sales_returns.filter(
            branch_id=branch_id
        )

    # ==============================
    # FILTER: สถานะเอกสาร
    # ==============================
    status = request.GET.get('status', '')

    if status:
        sales_returns = sales_returns.filter(
            status=status
        )

    # ==============================
    # FILTER: วันที่เริ่มต้น
    # ==============================
    date_from = request.GET.get('date_from', '')

    if date_from:
        sales_returns = sales_returns.filter(
            created_at__date__gte=date_from
        )

    # ==============================
    # FILTER: วันที่สิ้นสุด
    # ==============================
    date_to = request.GET.get('date_to', '')

    if date_to:
        sales_returns = sales_returns.filter(
            created_at__date__lte=date_to
        )

    # ==============================
    # PAGINATION
    # ==============================
    paginator = Paginator(sales_returns, 20)

    page_number = request.GET.get('page')

    page_obj = paginator.get_page(page_number)

    context = {
        'sales_returns': page_obj,
        'page_obj': page_obj,
        'paginator': paginator,
        'branches': Branch.objects.all().order_by('branch_name'),
        'search': search,
        'branch_id': branch_id,
        'status': status,
        'date_from': date_from,
        'date_to': date_to,
    }

    return render(
        request,
        'sales/sales_return_list.html',
        context
    )

