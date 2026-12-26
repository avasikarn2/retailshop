
from datetime import datetime, time, timedelta
from decimal import Decimal

from django.contrib.auth.decorators import login_required
from django.shortcuts import render
from django.utils import timezone
from django.db.models import Sum, Count
from datetime import datetime, time, timedelta
from sales.models import (
    Sale,
    SaleItem,
    SalesReturn,
    SalesReturnItem,
    )
from branches.models import Branch
from catalog.models import Product


@login_required
def sales_report(request):

    today = timezone.localdate()

    date_from = request.GET.get('date_from') or today.replace(day=1).isoformat()
    date_to = request.GET.get('date_to') or today.isoformat()
    branch_id = request.GET.get('branch', '')

    sales = Sale.objects.filter(
        status='completed'
    )

    returns = SalesReturn.objects.filter(
        status='completed'
    )

    # แปลงวันที่เป็นช่วงเวลาไทย
    date_from_obj = datetime.strptime(date_from, '%Y-%m-%d').date()
    date_to_obj = datetime.strptime(date_to, '%Y-%m-%d').date()

    start_datetime = timezone.make_aware(
        datetime.combine(date_from_obj, time.min)
    )

    end_datetime = timezone.make_aware(
        datetime.combine(date_to_obj + timedelta(days=1), time.min)
    )

    # กรองวันที่ขายสำเร็จ
    sales = sales.filter(
        completed_at__gte=start_datetime,
        completed_at__lt=end_datetime
    )

    # กรองวันที่รับคืนสำเร็จ
    returns = returns.filter(
        completed_at__gte=start_datetime,
        completed_at__lt=end_datetime
    )

    # กรองสาขา
    if branch_id:
        sales = sales.filter(branch_id=branch_id)
        returns = returns.filter(branch_id=branch_id)

    # สรุปยอดขาย
    sales_summary = sales.aggregate(
        total_sales=Sum('total_amount'),
        sales_count=Count('id')
    )

    # สรุปยอดรับคืน
    return_summary = returns.aggregate(
        total_returns=Sum('total_amount'),
        return_count=Count('id')
    )

    total_sales = sales_summary['total_sales'] or Decimal('0')
    total_returns = return_summary['total_returns'] or Decimal('0')

    net_sales = total_sales - total_returns
    
    # =====================================
    # รายงานยอดขายแยกตามสินค้า
    # =====================================

    # รายการสินค้าที่ขายสำเร็จ
    sale_items = SaleItem.objects.filter(
        sale__status='completed',
        sale__completed_at__gte=start_datetime,
        sale__completed_at__lt=end_datetime,
    )

    if branch_id:
        sale_items = sale_items.filter(
            sale__branch_id=branch_id
        )

    sales_by_product = sale_items.values(
        'sku',
        'unit',
        'product_name',
    ).annotate(
        sold_quantity=Sum('quantity'),
        sales_amount=Sum('line_total')
    )

    # รายการสินค้าที่รับคืนสำเร็จ
    return_items = SalesReturnItem.objects.filter(
        sales_return__status='completed',
        sales_return__completed_at__gte=start_datetime,
        sales_return__completed_at__lt=end_datetime,
    )

    if branch_id:
        return_items = return_items.filter(
            sales_return__branch_id=branch_id
        )

    returns_by_product = return_items.values(
        'sku',
        'product_name',
        'unit',
    ).annotate(
        returned_quantity=Sum('quantity'),
        returns_amount=Sum('line_total')
    )

    # รวมยอดขายและยอดคืนตามสินค้า
    product_report = {}

    for item in sales_by_product:
        key = (item['sku'], item['product_name'], item['unit'])
        

        product_report[key] = {
            'sku': item['sku'],
            'product_name': item['product_name'],
            'unit_display': dict(SaleItem.UNIT_CHOICES).get(
                item['unit'],
                item['unit']
            ),
            'unit': item['unit'],
            'sold_quantity': item['sold_quantity'] or Decimal('0'),
            'sales_amount': item['sales_amount'] or Decimal('0'),
            'returned_quantity': Decimal('0'),
            'returns_amount': Decimal('0'),
        }
        
    for item in returns_by_product:
        key = (item['sku'], item['product_name'], item['unit'])

        if key not in product_report:
            product_report[key] = {
                'sku': item['sku'],
                'product_name': item['product_name'],
                'unit': item['unit'],
                'unit_display': dict(SaleItem.UNIT_CHOICES).get(
                    item['unit'],
                    item['unit']
                ),
                'sold_quantity': Decimal('0'),
                'sales_amount': Decimal('0'),
                'returned_quantity': Decimal('0'),
                'returns_amount': Decimal('0'),
            }
        product_report[key]['returned_quantity'] = (
            item['returned_quantity'] or Decimal('0')
        )

        product_report[key]['returns_amount'] = (
            item['returns_amount'] or Decimal('0')
        )

    # คำนวณยอดสุทธิรายสินค้า
    product_report = list(product_report.values())

    for item in product_report:
        item['net_amount'] = (
            item['sales_amount'] - item['returns_amount']
        )

    product_report.sort(
        key=lambda item: item['sales_amount'],
        reverse=True
    )
    
    context = {
        'branches': Branch.objects.all().order_by('branch_name'),
        'date_from': date_from,
        'date_to': date_to,
        'selected_branch': branch_id,
        'unit': Product.unit,
        'total_sales': total_sales,
        'sales_count': sales_summary['sales_count'],

        'total_returns': total_returns,
        'return_count': return_summary['return_count'],

        'net_sales': net_sales,
        'product_report': product_report,
    }

    return render(request, 'reports/sales_report.html', context)
