
from django.db import models
from django.conf import settings
from django.db.models import Q

from branches.models import Branch 
from catalog.models import Product
from purchasing.models import Supplier

# =====================================
# STOCK
# ยอดสินค้าคงเหลือแยกตามสาขา
# =====================================
class Stock(models.Model):

    branch = models.ForeignKey(
        Branch,
        on_delete=models.PROTECT,
        related_name='stocks',
        verbose_name='สาขา'
    )

    product = models.ForeignKey(
        Product,
        on_delete=models.PROTECT,
        related_name='stocks',
        verbose_name='สินค้า'
    )

    quantity = models.DecimalField(
        max_digits=12,
        decimal_places=3,
        default=0,
        verbose_name='จำนวนคงเหลือ'
    )

    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name='ปรับปรุงล่าสุด'
    )

    class Meta:
        ordering = ['branch', 'product']
        constraints = [
            models.UniqueConstraint(
                fields=['branch', 'product'],
                name='unique_stock_per_branch_product'
            ),
            models.CheckConstraint(
                condition=Q(quantity__gte=0),
                name='stock_quantity_nonnegative'
            ),
        ]
        verbose_name = 'สินค้าคงเหลือ'
        verbose_name_plural = 'สินค้าคงเหลือ'

    def __str__(self):
        return f'{self.branch} - {self.product} ({self.quantity})'


# =====================================
# STOCK MOVEMENT
# ประวัติการเคลื่อนไหวของสินค้า
# =====================================
class StockMovement(models.Model):

    MOVEMENT_CHOICES = [
        ('purchase', 'รับสินค้าจากการซื้อ'),
        ('sale', 'ตัดสินค้าจากการขาย'),
        ('adjustment_in', 'ปรับเพิ่มสินค้า'),
        ('adjustment_out', 'ปรับลดสินค้า'),
        ('transfer_in', 'รับโอนสินค้าระหว่างสาขา'),
        ('transfer_out', 'โอนสินค้าไปสาขาอื่น'),
        ('return_in', 'รับคืนสินค้าจากลูกค้า'),
    ]

    branch = models.ForeignKey(
        Branch,
        on_delete=models.PROTECT,
        related_name='stock_movements',
        verbose_name='สาขา'
    )

    product = models.ForeignKey(
        Product,
        on_delete=models.PROTECT,
        related_name='stock_movements',
        verbose_name='สินค้า'
    )

    movement_type = models.CharField(
        max_length=20,
        choices=MOVEMENT_CHOICES,
        verbose_name='ประเภทรายการ'
    )

    quantity = models.DecimalField(
        max_digits=12,
        decimal_places=3,
        verbose_name='จำนวนสินค้า'
    )

    reference = models.CharField(
        max_length=100,
        blank=True,
        null=True,
        verbose_name='เลขที่เอกสารอ้างอิง'
    )

    note = models.TextField(
        blank=True,
        verbose_name='หมายเหตุ'
    )

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name='ผู้บันทึก'
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name='วันที่บันทึก'
    )

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'ประวัติการเคลื่อนไหวสินค้า'
        verbose_name_plural = 'ประวัติการเคลื่อนไหวสินค้า'

    def __str__(self):
        return (
            f'{self.product} - '
            f'{self.get_movement_type_display()} - '
            f'{self.quantity}'
        )

# =====================================
# STOCK RECEIPT
# เอกสารรับสินค้าเข้าคลัง
# =====================================
class StockReceipt(models.Model):

    STATUS_CHOICES = [
        ('draft', 'ฉบับร่าง'),
        ('received', 'ยืนยันรับสินค้าแล้ว'),
        ('cancelled', 'ยกเลิก'),
    ]

    receipt_number = models.CharField(
        max_length=30,
        unique=True,
        null=True,
        blank=True,
        verbose_name='เลขที่เอกสารรับสินค้าชั่วคราว'
    )

    po_receipt_number = models.CharField(
        max_length=30,
        unique=True,
        null=True,
        blank=True,
        verbose_name='เลขที่ใบรับสินค้าจริง'
    )

    branch = models.ForeignKey(
        Branch,
        on_delete=models.PROTECT,
        related_name='stock_receipts',
        verbose_name='สาขา'
    )
    supplier = models.ForeignKey(
        'purchasing.Supplier',
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='stock_receipts',
        verbose_name='ผู้จำหน่าย'
    )
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='draft',
        verbose_name='สถานะเอกสาร'
    )

    note = models.TextField(
        blank=True,
        verbose_name='หมายเหตุ'
    )
    
    purchase_order = models.ForeignKey(
        'purchasing.PurchaseOrder',
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='stock_receipts',
        verbose_name='ใบสั่งซื้ออ้างอิง'
    )


    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='created_stock_receipts',
        verbose_name='ผู้สร้างเอกสาร'
    )

    received_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='received_stock_receipts',
        verbose_name='ผู้ยืนยันรับสินค้า'
    )
    
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name='วันที่สร้าง'
    )

    received_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name='วันที่ยืนยันรับสินค้า'
    )

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['branch', 'status']),
            models.Index(fields=['created_at']),
        ]
        verbose_name = 'เอกสารรับสินค้า'
        verbose_name_plural = 'เอกสารรับสินค้า'

    def __str__(self):
        return self.receipt_number or f'Receipt #{self.pk}'


# =====================================
# STOCK RECEIPT ITEM
# รายการสินค้าในเอกสารรับสินค้า
# =====================================
class StockReceiptItem(models.Model):
    
    receipt = models.ForeignKey(
        StockReceipt,
        on_delete=models.CASCADE,
        related_name='items',
        verbose_name='เอกสารรับสินค้า'
    )

    product = models.ForeignKey(
        Product,
        on_delete=models.PROTECT,
        related_name='stock_receipt_items',
        verbose_name='สินค้า'
    )

    product_name = models.CharField(
        max_length=200,
        verbose_name='ชื่อสินค้า'
    )

    sku = models.CharField(
        max_length=50,
        verbose_name='รหัสสินค้า'
    )

     # important for othet models
    unit = models.CharField(
        max_length=20,
        choices=Product.UNIT_CHOICES,
        default='piece'
    )

    quantity = models.DecimalField(
        max_digits=12,
        decimal_places=3,
        verbose_name='จำนวนรับเข้า'
    )

    unit_cost = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0,
        verbose_name='ราคาทุนต่อหน่วย'
    )

    line_total = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0,
        verbose_name='รวมมูลค่าสินค้า'
    )
    
    purchase_order_item = models.ForeignKey(
        'purchasing.PurchaseOrderItem',
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='stock_receipt_items',
        verbose_name='รายการใบสั่งซื้ออ้างอิง'
    )

    class Meta:
        ordering = ['id']
        constraints = [
            models.UniqueConstraint(
                fields=['receipt', 'product'],
                name='unique_product_per_stock_receipt'
            ),
            models.CheckConstraint(
                condition=Q(quantity__gt=0),
                name='receipt_item_quantity_positive'
            ),
            models.CheckConstraint(
                condition=Q(unit_cost__gte=0),
                name='receipt_item_cost_nonnegative'
            ),
            models.CheckConstraint(
                condition=Q(line_total__gte=0),
                name='receipt_item_total_nonnegative'
            ),
        ]
        verbose_name = 'รายการสินค้าในเอกสารรับ'
        verbose_name_plural = 'รายการสินค้าในเอกสารรับ'

    def __str__(self):
        return f'{self.product_name} x {self.quantity}'
        

class StockAdjustment(models.Model):

    STATUS_CHOICES = [
        ('draft', 'Draft'),
        ('adjusted', 'Adjusted'),
        ('cancelled', 'Cancelled'),
    ]

    adjustment_number = models.CharField(
        max_length=30,
        unique=True,
        null=True,
        blank=True
    )

    branch = models.ForeignKey(
        'branches.Branch',
        on_delete=models.PROTECT,
        related_name='stock_adjustments'
    )

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='draft'
    )

    reason = models.TextField(
        blank=True,
        verbose_name='เหตุผลในการปรับปรุง'
    )

    note = models.TextField(
        blank=True,
        verbose_name='หมายเหตุ'
    )

    created_by = models.ForeignKey(
        'auth.User',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='created_stock_adjustments'
    )

    adjusted_by = models.ForeignKey(
        'auth.User',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='confirmed_stock_adjustments'
    )

    created_at = models.DateTimeField(auto_now_add=True)

    adjusted_at = models.DateTimeField(
        null=True,
        blank=True
    )

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'เอกสารปรับปรุงสต็อก'
        verbose_name_plural = 'เอกสารปรับปรุงสต็อก'

        indexes = [
            models.Index(fields=['branch', 'status']),
            models.Index(fields=['created_at']),
        ]

    def __str__(self):
        return self.adjustment_number or f'Adjustment #{self.pk}'


class StockAdjustmentItem(models.Model):

    adjustment = models.ForeignKey(
        StockAdjustment,
        on_delete=models.CASCADE,
        related_name='items'
    )

    product = models.ForeignKey(
        'catalog.Product',
        on_delete=models.PROTECT,
        related_name='stock_adjustment_items'
    )

    product_name = models.CharField(max_length=200)

    sku = models.CharField(max_length=50)

     # important for othet models
    unit = models.CharField(
        max_length=20,
        choices=Product.UNIT_CHOICES,
        default='piece'
    )

    quantity_before = models.DecimalField(
        max_digits=12,
        decimal_places=3,
        default=0
    )

    counted_quantity = models.DecimalField(
        max_digits=12,
        decimal_places=3
    )

    difference = models.DecimalField(
        max_digits=12,
        decimal_places=3
    )

    unit_cost = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0
    )

    line_total = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0
    )

    class Meta:
        ordering = ['id']
        verbose_name = 'รายการปรับปรุงสต็อก'
        verbose_name_plural = 'รายการปรับปรุงสต็อก'

        constraints = [
            models.UniqueConstraint(
                fields=['adjustment', 'product'],
                name='unique_product_per_stock_adjustment'
            ),
            models.CheckConstraint(
                condition=models.Q(counted_quantity__gte=0),
                name='adjustment_counted_quantity_nonnegative'
            ),
        ]

    def __str__(self):
        return f'{self.sku} - {self.product_name}'


class StockTransfer(models.Model):

    STATUS_CHOICES = [
        ('draft', 'ร่างเอกสาร'),
        ('shipped', 'ส่งสินค้าแล้ว'),
        ('received', 'รับสินค้าแล้ว'),
        ('cancelled', 'ยกเลิก'),
    ]

    transfer_number = models.CharField(
        max_length=30,
        unique=True,
        null=True,
        blank=True
    )

    from_branch = models.ForeignKey(
        'branches.Branch',
        on_delete=models.PROTECT,
        related_name='transfers_out',
        verbose_name='สาขาต้นทาง'
    )

    to_branch = models.ForeignKey(
        'branches.Branch',
        on_delete=models.PROTECT,
        related_name='transfers_in',
        verbose_name='สาขาปลายทาง'
    )

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='draft'
    )

    note = models.TextField(
        blank=True,
        verbose_name='หมายเหตุ'
    )

    created_by = models.ForeignKey(
        'auth.User',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='created_stock_transfers'
    )

    shipped_by = models.ForeignKey(
        'auth.User',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='shipped_stock_transfers'
    )

    received_by = models.ForeignKey(
        'auth.User',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='received_stock_transfers'
    )

    created_at = models.DateTimeField(auto_now_add=True)
    shipped_at = models.DateTimeField(null=True, blank=True)
    received_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'เอกสารโอนสินค้า'
        verbose_name_plural = 'เอกสารโอนสินค้า'

        indexes = [
            models.Index(
                fields=['from_branch', 'status'],
                name='transfer_from_status_idx'
            ),
            models.Index(
                fields=['to_branch', 'status'],
                name='transfer_to_status_idx'
            ),
            models.Index(
                fields=['created_at'],
                name='transfer_created_idx'
            ),
        ]

        constraints = [
            models.CheckConstraint(
                condition=~models.Q(from_branch=models.F('to_branch')),
                name='transfer_different_branches'
            ),
        ]

    def __str__(self):
        return self.transfer_number or f'Transfer #{self.pk}'

class StockTransferItem(models.Model):

    transfer = models.ForeignKey(
        StockTransfer,
        on_delete=models.CASCADE,
        related_name='items'
    )

    product = models.ForeignKey(
        'catalog.Product',
        on_delete=models.PROTECT,
        related_name='stock_transfer_items'
    )

    product_name = models.CharField(max_length=200)
    sku = models.CharField(max_length=50)
     # important for othet models
    unit = models.CharField(
        max_length=20,
        choices=Product.UNIT_CHOICES,
        default='piece'
    )

    quantity = models.DecimalField(
        max_digits=12,
        decimal_places=3
    )

    unit_cost = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0
    )

    line_total = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0
    )

    class Meta:
        verbose_name = 'รายการสินค้าโอน'
        verbose_name_plural = 'รายการสินค้าโอน'

        constraints = [
            models.UniqueConstraint(
                fields=['transfer', 'product'],
                name='unique_product_per_stock_transfer'
            ),
            models.CheckConstraint(
                condition=models.Q(quantity__gt=0),
                name='transfer_item_quantity_positive'
            ),
            models.CheckConstraint(
                condition=models.Q(unit_cost__gte=0),
                name='transfer_item_cost_nonnegative'
            ),
            models.CheckConstraint(
                condition=models.Q(line_total__gte=0),
                name='transfer_item_total_nonnegative'
            ),
        ]

    def __str__(self):
        return f'{self.product_name} - {self.quantity}'
