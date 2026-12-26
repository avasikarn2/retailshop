
from django.db import transaction
from django.core.exceptions import ValidationError
from django.utils import timezone

from .models import StockReceipt, StockAdjustment
from decimal import Decimal
from django.db.models import Sum
from inventory.models import StockReceiptItem

from .models import (
    Stock,
    StockMovement,
    StockTransfer,
    StockTransferItem,
    )
from purchasing.models import PurchaseOrder 


@transaction.atomic
def confirm_stock_receipt(receipt_id, user):
    """
    ยืนยันการรับสินค้าเข้าสต็อก

    รองรับ:
    - Stock Receipt แบบ Manual
    - Stock Receipt ที่อ้างอิง Purchase Order
    - ป้องกันการรับสินค้าเกินจำนวนที่สั่ง
    - ป้องกันการยืนยันซ้ำ
    - เพิ่ม Stock และบันทึก StockMovement
    """

    # 1. Lock ใบรับสินค้า
    receipt = (
        StockReceipt.objects
        .select_for_update()
        .select_related('branch', 'purchase_order')
        .get(pk=receipt_id)
    )

    if receipt.status != 'draft':
        raise ValidationError(
            'ใบรับสินค้านี้ไม่อยู่ในสถานะรอยืนยัน'
        )

    # 2. กรณีรับสินค้าจาก PO
    purchase_order = receipt.purchase_order

    if purchase_order:

        # Lock PO เพื่อป้องกันการรับสินค้าพร้อมกัน
        purchase_order = (
            PurchaseOrder.objects
            .select_for_update()
            .get(pk=purchase_order.pk)
        )

        if purchase_order.status != 'approved':
            raise ValidationError(
                'ใบสั่งซื้อต้องอยู่ในสถานะอนุมัติแล้ว'
            )

        if receipt.branch_id != purchase_order.branch_id:
            raise ValidationError(
                'สาขาของใบรับสินค้าไม่ตรงกับสาขาในใบสั่งซื้อ'
            )

    # 3. Lock สาขา
    receipt.branch.__class__.objects.select_for_update().get(
        pk=receipt.branch_id
    )

    # 4. อ่านรายการสินค้า
    items = list(
        receipt.items
        .select_for_update()
        .select_related('product', 'purchase_order_item')
        .order_by('pk')
    )

    if not items:
        raise ValidationError(
            'ไม่สามารถยืนยันใบรับสินค้าได้ เนื่องจากไม่มีรายการสินค้า'
        )

    # 5. ตรวจสอบยอดรับสะสมจาก PO
    if purchase_order:

        for item in items:

            po_item = item.purchase_order_item

            if not po_item:
                raise ValidationError(
                    f'สินค้า {item.product_name} '
                    'ไม่มีรายการอ้างอิงในใบสั่งซื้อ'
                )

            if po_item.purchase_order_id != purchase_order.pk:
                raise ValidationError(
                    f'สินค้า {item.product_name} '
                    'ไม่ได้อยู่ในใบสั่งซื้อที่อ้างอิง'
                )

            if po_item.product_id != item.product_id:
                raise ValidationError(
                    f'สินค้า {item.product_name} '
                    'ไม่ตรงกับรายการสินค้าในใบสั่งซื้อ'
                )

            summary = get_purchase_order_item_receiving_summary(
                po_item
            )

            remaining_quantity = summary['remaining_quantity']

            if item.quantity > remaining_quantity:
                raise ValidationError(
                    f'สินค้า {item.product_name} รับเกินจำนวนที่สั่ง '
                    f'(จำนวนสั่ง {summary["ordered_quantity"]}, '
                    f'รับสะสมแล้ว {summary["received_quantity"]}, '
                    f'คงเหลือ {remaining_quantity}, '
                    f'รับครั้งนี้ {item.quantity})'
                )

    # 6. เพิ่มสินค้าเข้าสต็อกและบันทึก Movement
    for item in items:

        stock, created = Stock.objects.get_or_create(
            branch=receipt.branch,
            product=item.product,
            defaults={'quantity': Decimal('0.000')}
        )

        stock = Stock.objects.select_for_update().get(
            pk=stock.pk
        )

        stock.quantity += item.quantity

        stock.save(
            update_fields=['quantity', 'updated_at']
        )

       # เลือกเลขเอกสารอ้างอิงตามประเภทใบรับสินค้า
        reference_number = (
            receipt.po_receipt_number
            if receipt.purchase_order_id
            else receipt.receipt_number
        )

        StockMovement.objects.create(
            branch=receipt.branch,
            product=item.product,
            movement_type='purchase',
            quantity=item.quantity,
            reference=reference_number or str(receipt.pk),
            note=f'รับสินค้าจากใบรับสินค้า {reference_number or receipt.pk}',
            created_by=user
        )

    # 7. เปลี่ยนสถานะใบรับสินค้า
    receipt.status = 'received'
    receipt.received_by = user
    receipt.received_at = timezone.now()

    receipt.save(
        update_fields=[
            'status', 
            'received_by',
            'received_at'
        ]
    )

    return receipt

@transaction.atomic
def confirm_stock_adjustment(adjustment_id, user):

    # 1. Lock เอกสารปรับปรุงสต็อก
    adjustment = (
        StockAdjustment.objects
        .select_for_update()
        .get(pk=adjustment_id)
    )

    # 2. ตรวจสอบสถานะเอกสาร
    if adjustment.status != 'draft':
        raise ValidationError(
            'เอกสารนี้ไม่อยู่ในสถานะรอยืนยัน'
        )

    # 3. Lock สาขา ป้องกันการปรับ Stock พร้อมกัน
    adjustment.branch.__class__.objects.select_for_update().get(
        pk=adjustment.branch_id
    )

    # 4. Lock รายการสินค้า
    items = list(
        adjustment.items
        .select_for_update()
        .select_related('product')
        .order_by('product_id')
    )

    if not items:
        raise ValidationError(
            'ไม่พบรายการสินค้าในเอกสาร'
        )

    # 5. ประมวลผลสินค้าแต่ละรายการ
    for item in items:

        product = item.product

        # ตรวจสอบจำนวนตรวจนับ
        counted_quantity = item.counted_quantity

        if counted_quantity < 0:
            raise ValidationError(
                f'จำนวนสินค้าของ {product.name} ต้องไม่ติดลบ'
            )

        # 6. ค้นหา Stock ของสาขาและสินค้า
        stock, created = Stock.objects.get_or_create(
            branch=adjustment.branch,
            product=product,
            defaults={
                'quantity': Decimal('0.000')
            }
        )

        # Lock Stock ก่อนปรับปรุง
        stock = Stock.objects.select_for_update().get(
            pk=stock.pk
        )

        # 7. อ่านยอดปัจจุบันจากฐานข้อมูล
        quantity_before = stock.quantity

        # 8. คำนวณผลต่าง
        difference = counted_quantity - quantity_before

        # ใช้ราคาทุนจาก Product ในฐานข้อมูล
        unit_cost = product.cost_price or Decimal('0.00')

        line_total = difference * unit_cost

        # 9. บันทึกข้อมูลการตรวจนับและผลต่าง
        item.quantity_before = quantity_before
        item.difference = difference
        item.unit_cost = unit_cost
        item.line_total = line_total

        item.product_name = product.name
        item.sku = product.sku
        item.unit = product.unit

        item.save(update_fields=[
            'quantity_before',
            'difference',
            'unit_cost',
            'line_total',
            'product_name',
            'sku',
            'unit',
        ])

        # 10. ถ้าไม่มีผลต่าง ไม่ต้องสร้าง Movement
        if difference == 0:
            continue

        # 11. ปรับปรุงยอด Stock
        stock.quantity = counted_quantity

        stock.save(update_fields=[
            'quantity',
            'updated_at',
        ])

        # 12. กำหนดประเภท Movement
        if difference > 0:
            movement_type = 'adjustment_in'
        else:
            movement_type = 'adjustment_out'

        # 13. บันทึกประวัติการปรับปรุง
        StockMovement.objects.create(
            branch=adjustment.branch,
            product=product,
            movement_type=movement_type,
            quantity=abs(difference),
            reference=(
                adjustment.adjustment_number
                or str(adjustment.pk)
            ),
            note=(
                f'ปรับปรุงสต็อก: {adjustment.reason}'
            ),
            created_by=user,
        )

    # 14. เปลี่ยนสถานะเอกสาร
    adjustment.status = 'adjusted'
    adjustment.adjusted_by = user
    adjustment.adjusted_at = timezone.now()

    adjustment.save(update_fields=[
        'status',
        'adjusted_by',
        'adjusted_at',
    ])

    return adjustment


@transaction.atomic
def ship_stock_transfer(transfer_id, user):

    transfer = (
        StockTransfer.objects
        .select_for_update()
        .select_related('from_branch', 'to_branch')
        .get(pk=transfer_id)
    )

    if transfer.status != 'draft':
        raise ValueError('เอกสารนี้ไม่สามารถส่งสินค้าได้')

    if transfer.from_branch_id == transfer.to_branch_id:
        raise ValueError('สาขาต้นทางและปลายทางต้องไม่เป็นสาขาเดียวกัน')

    items = list(
        StockTransferItem.objects
        .filter(transfer=transfer)
        .select_related('product')
        .order_by('product_id')
    )

    if not items:
        raise ValueError('ไม่พบรายการสินค้าในเอกสาร')

    # Lock สาขาต้นทาง
    from_branch = (
        transfer.from_branch.__class__.objects
        .select_for_update()
        .get(pk=transfer.from_branch_id)
    )

    # ตรวจสอบสต็อกทั้งหมดก่อนตัดสินค้า
    stock_rows = {}

    for item in items:

        stock = (
            Stock.objects
            .select_for_update()
            .filter(
                branch=from_branch,
                product=item.product
            )
            .first()
        )

        if not stock:
            raise ValueError(
                f'สินค้า {item.product_name} ไม่มีสต็อกในสาขาต้นทาง'
            )

        if stock.quantity < item.quantity:
            raise ValueError(
                f'สินค้า {item.product_name} มีสต็อกไม่เพียงพอ '
                f'(คงเหลือ {stock.quantity}, ต้องการ {item.quantity})'
            )

        stock_rows[item.product_id] = stock

    # ตัดสต็อกต้นทาง
    for item in items:

        stock = stock_rows[item.product_id]

        stock.quantity -= item.quantity
        stock.save(update_fields=['quantity', 'updated_at'])

        StockMovement.objects.create(
            branch=from_branch,
            product=item.product,
            movement_type='transfer_out',
            quantity=item.quantity,
            reference=transfer.transfer_number or str(transfer.pk),
            note=f'โอนไปยัง {transfer.to_branch.branch_name}',
            created_by=user
        )

        item.product_name = item.product.name
        item.sku = item.product.sku
        item.unit = item.product.get_unit_display()
        item.unit_cost = item.product.cost_price or Decimal('0.00')
        item.line_total = item.quantity * item.unit_cost

        item.save(update_fields=[
            'product_name',
            'sku',
            'unit',
            'unit_cost',
            'line_total'
        ])

    transfer.status = 'shipped'
    transfer.shipped_by = user
    transfer.shipped_at = timezone.now()

    transfer.save(update_fields=[
        'status',
        'shipped_by',
        'shipped_at'
    ])

    return transfer

@transaction.atomic
def receive_stock_transfer(transfer_id, user):

    transfer = (
        StockTransfer.objects
        .select_for_update()
        .select_related('from_branch', 'to_branch')
        .get(pk=transfer_id)
    )

    if transfer.status != 'shipped':
        raise ValueError('เอกสารนี้ยังไม่สามารถรับสินค้าได้')

    items = list(
        StockTransferItem.objects
        .filter(transfer=transfer)
        .select_related('product')
        .order_by('product_id')
    )

    if not items:
        raise ValueError('ไม่พบรายการสินค้าในเอกสาร')

    # Lock สาขาปลายทาง
    to_branch = (
        transfer.to_branch.__class__.objects
        .select_for_update()
        .get(pk=transfer.to_branch_id)
    )

    # Lock และเตรียม Stock ปลายทาง
    stock_rows = {}

    for item in items:

        stock, created = Stock.objects.get_or_create(
            branch=to_branch,
            product=item.product,
            defaults={'quantity': Decimal('0.000')}
        )

        stock = (
            Stock.objects
            .select_for_update()
            .get(pk=stock.pk)
        )

        stock_rows[item.product_id] = stock

    # เพิ่มสต็อกปลายทาง
    for item in items:

        stock = stock_rows[item.product_id]

        stock.quantity += item.quantity
        stock.save(update_fields=['quantity', 'updated_at'])

        StockMovement.objects.create(
            branch=to_branch,
            product=item.product,
            movement_type='transfer_in',
            quantity=item.quantity,
            reference=transfer.transfer_number or str(transfer.pk),
            note=f'รับโอนจาก {transfer.from_branch.branch_name}',
            created_by=user
        )

    transfer.status = 'received'
    transfer.received_by = user
    transfer.received_at = timezone.now()

    transfer.save(update_fields=[
        'status',
        'received_by',
        'received_at'
    ])

    return transfer
  
def get_purchase_order_item_receiving_summary(
    purchase_order_item
    ):
    """
    คำนวณยอดรับสะสมและยอดคงเหลือของรายการสินค้าใน PO
    """

    ordered_quantity = purchase_order_item.quantity

    received_quantity = (
        StockReceiptItem.objects
        .filter(
            purchase_order_item=purchase_order_item,
            receipt__status='received',
        )
        .aggregate(
            total=Sum('quantity')
        )['total']
        or Decimal('0.000')
    )

    remaining_quantity = (
        ordered_quantity - received_quantity
    )

    return {
        'ordered_quantity': ordered_quantity,
        'received_quantity': received_quantity,
        'remaining_quantity': remaining_quantity,
    }