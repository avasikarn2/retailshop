
from decimal import Decimal
from django.db import transaction
from django.db.models import Sum
from django.utils import timezone
from django.core.exceptions import ValidationError

from .models import Sale, SaleItem
from inventory.models import Stock, StockMovement

from .models import SalesReturn, SalesReturnItem


@transaction.atomic
def complete_sales_return(return_id, user):
    """
    ยืนยันเอกสารรับคืนสินค้า

    รองรับ:
    - รับคืนเฉพาะใบขายที่ completed
    - ตรวจสอบจำนวนคืนสะสม
    - เพิ่ม Stock กลับเข้าสาขาเดิม
    - สร้าง StockMovement ประเภท return_in
    - ป้องกันการยืนยันซ้ำ
    """

    # 1. Lock เอกสารรับคืน
    sales_return = (
        SalesReturn.objects
        .select_for_update()
        .select_related('sale', 'branch')
        .get(pk=return_id)
    )

    if sales_return.status != 'draft':
        raise ValidationError(
            'เอกสารรับคืนนี้ไม่อยู่ในสถานะร่างเอกสาร'
        )

    sale = sales_return.sale

    if sale.status != 'completed':
        raise ValidationError(
            'สามารถรับคืนได้เฉพาะใบขายที่สำเร็จแล้ว'
        )

    # 2. ดึงรายการสินค้า
    return_items = list(
        SalesReturnItem.objects
        .filter(sales_return=sales_return)
        .select_related('sale_item')
        .order_by('sale_item_id', 'id')
    )

    if not return_items:
        raise ValidationError(
            'ไม่สามารถยืนยันเอกสารที่ไม่มีรายการสินค้าได้'
        )

    # 3. รวมจำนวนคืนตาม SaleItem
    return_quantities = {}

    for item in return_items:

        if item.quantity <= 0:
            raise ValidationError(
                f'จำนวนคืนของสินค้า {item.product_name} ต้องมากกว่า 0'
            )

        sale_item = item.sale_item

        if sale_item.sale_id != sale.pk:
            raise ValidationError(
                'พบรายการสินค้าที่ไม่ได้อยู่ในใบขายอ้างอิง'
            )

        return_quantities[sale_item.pk] = (
            return_quantities.get(
                sale_item.pk,
                Decimal('0')
            ) + item.quantity
        )

    # 4. ตรวจสอบจำนวนคืนสะสม
    for sale_item_id, quantity in return_quantities.items():

        sale_item = (
            SaleItem.objects
            .select_for_update()
            .get(pk=sale_item_id)
        )

        already_returned = (
            SalesReturnItem.objects
            .filter(
                sale_item=sale_item,
                sales_return__status='completed'
            )
            .aggregate(total=Sum('quantity'))['total']
            or Decimal('0')
        )

        available = sale_item.quantity - already_returned

        if quantity > available:
            raise ValidationError(
                f'สินค้า {sale_item.product_name} '
                f'คืนได้อีกเพียง {available}'
            )

    # 5. รวมจำนวนตาม Product
    product_quantities = {}

    for item in return_items:

        product_id = item.sale_item.product_id

        if product_id not in product_quantities:
            product_quantities[product_id] = {
                'quantity': Decimal('0'),
                'items': [],
            }

        product_quantities[product_id]['quantity'] += item.quantity
        product_quantities[product_id]['items'].append(item)

    # 6. Lock Stock ตามลำดับ Product ID
    stocks = {}

    for product_id in sorted(product_quantities.keys()):

        stock = (
            Stock.objects
            .select_for_update()
            .filter(
                branch=sales_return.branch,
                product_id=product_id
            )
            .first()
        )

        if stock is None:
            stock = Stock.objects.create(
                branch=sales_return.branch,
                product_id=product_id,
                quantity=Decimal('0')
            )

        stocks[product_id] = stock

    # 7. เพิ่ม Stock และสร้าง StockMovement
    for product_id, data in product_quantities.items():

        stock = stocks[product_id]
        quantity = data['quantity']

        stock.quantity += quantity
        stock.save(update_fields=['quantity', 'updated_at'])

        StockMovement.objects.create(
            branch=sales_return.branch,
            product_id=product_id,
            movement_type='return_in',
            quantity=quantity,
            reference=sales_return.return_number or str(sales_return.pk),
            note=f'รับคืนจากใบขาย {sale.sale_number}',
            created_by=user,
        )

    # 8. คำนวณมูลค่ารับคืน
    total = sum(
        (item.line_total for item in return_items),
        Decimal('0')
    )

    sales_return.total_amount = total
    sales_return.status = 'completed'
    sales_return.received_by = user
    sales_return.completed_at = timezone.now()

    sales_return.save(update_fields=[
        'total_amount',
        'status',
        'received_by',
        'completed_at',
    ])

    return sales_return

@transaction.atomic
def complete_sale(sale_id, user):

    # 1. Lock ใบขาย
    sale = (
        Sale.objects
        .select_for_update()
        .select_related('branch')
        .get(pk=sale_id)
    )

    # 2. ตรวจสอบสถานะใบขาย
    if sale.status != 'draft':
        raise ValidationError(
            'ใบขายนี้ไม่อยู่ในสถานะรอยืนยัน'
        )

    # 3. Lock สาขา
    sale.branch.__class__.objects.select_for_update().get(
        pk=sale.branch_id
    )

    # ขั้นตอนตรวจสอบการชำระเงินและตัด Stock จะเพิ่มต่อไป
    
    # 4. คำนวณยอดชำระเงิน
    total_paid = (
        sale.payments.aggregate(
            total=Sum('amount')
        )['total']
        or Decimal('0.00')
    )

    # 5. ตรวจสอบยอดชำระครบ
    if total_paid < sale.total_amount:
        raise ValidationError(
            f'ไม่สามารถยืนยันการขายได้ '
            f'เนื่องจากยังชำระเงินไม่ครบ '
            f'(ยอดขาย {sale.total_amount:.2f}, '
            f'ชำระแล้ว {total_paid:.2f}, '
            f'คงเหลือ {sale.total_amount - total_paid:.2f})'
        )

    if total_paid > sale.total_amount:
        raise ValidationError(
            'ยอดชำระเงินเกินยอดขาย ไม่สามารถยืนยันการขายได้'
        )

    # 6. Lock รายการสินค้าในใบขาย
    items = list(
        sale.items
        .select_for_update()
        .select_related('product')
        .order_by('product_id', 'pk')
    )

    if not items:
        raise ValidationError(
            'ไม่สามารถยืนยันการขายได้ เนื่องจากไม่มีรายการสินค้า'
        )

    # 7. Lock Stock ของสาขาและสินค้า
    stocks = {}

    product_ids = sorted({
        item.product_id for item in items
    })

    for product_id in product_ids:

        stock = (
            Stock.objects
            .select_for_update()
            .filter(
                branch=sale.branch,
                product_id=product_id
            )
            .first()
        )

        if not stock:
            product_name = next(
                item.product_name
                for item in items
                if item.product_id == product_id
            )

            raise ValidationError(
                f'สินค้า {product_name} ไม่มีข้อมูล Stock ในสาขานี้'
            )

        stocks[product_id] = stock

    # 8. รวมจำนวนสินค้าที่ขาย แยกตาม Product
    required_quantities = {}

    for item in items:
        product_id = item.product_id

        required_quantities[product_id] = (
            required_quantities.get(
                product_id,
                Decimal('0.000')
            ) + item.quantity
        )

    # 9. ตรวจสอบ Stock คงเหลือ
    for product_id, required_quantity in required_quantities.items():

        stock = stocks[product_id]

        if stock.quantity < required_quantity:
            product_name = next(
                item.product_name
                for item in items
                if item.product_id == product_id
            )

            raise ValidationError(
                f'สินค้า {product_name} มี Stock ไม่เพียงพอ '
                f'(คงเหลือ {stock.quantity}, '
                f'ต้องการ {required_quantity})'
            )

    # 10. ตัด Stock และบันทึก Movement
    for product_id, required_quantity in required_quantities.items():

        stock = stocks[product_id]

        # ตัดสินค้าออกจาก Stock
        stock.quantity -= required_quantity

        stock.save(
            update_fields=[
                'quantity',
                'updated_at',
            ]
        )

        # บันทึกประวัติการขาย
        StockMovement.objects.create(
            branch=sale.branch,
            product_id=product_id,
            movement_type='sale',
            quantity=required_quantity,
            reference=(
                sale.sale_number or str(sale.pk)
            ),
            note=f'ตัดสินค้าจากใบขาย {sale.sale_number}',
            created_by=user,
        )

    # 11. เปลี่ยนสถานะใบขาย
    sale.status = 'completed'
    sale.completed_at = timezone.now()

    sale.save(
        update_fields=[
            'status',
            'completed_at',
            'updated_at',
        ]
    )

    return sale
