from django.db import models
from django.conf import settings
from catalog.models import Product

class Supplier(models.Model):

    supplier_code = models.CharField(
        max_length=20,
        unique=True,
        verbose_name='รหัสผู้จำหน่าย'
    )

    supplier_name = models.CharField(
        max_length=200,
        verbose_name='ชื่อผู้จำหน่าย'
    )

    contact_person = models.CharField(
        max_length=150,
        blank=True,
        verbose_name='ชื่อผู้ติดต่อ'
    )

    phone = models.CharField(
        max_length=30,
        blank=True,
        verbose_name='เบอร์โทรศัพท์'
    )

    email = models.EmailField(
        blank=True,
        verbose_name='อีเมล'
    )

    tax_id = models.CharField(
        max_length=20,
        blank=True,
        verbose_name='เลขประจำตัวผู้เสียภาษี'
    )

    address = models.TextField(
        blank=True,
        verbose_name='ที่อยู่'
    )

    note = models.TextField(
        blank=True,
        verbose_name='หมายเหตุ'
    )

    is_active = models.BooleanField(
        default=True,
        verbose_name='เปิดใช้งาน'
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    updated_at = models.DateTimeField(
        auto_now=True
    )

    def __str__(self):
        return f"{self.supplier_code} - {self.supplier_name}"

    class Meta:
        ordering = ['supplier_code']
        verbose_name = 'ผู้จำหน่าย'
        verbose_name_plural = 'ผู้จำหน่าย'

class PurchaseOrder(models.Model):

    STATUS_CHOICES = [
        ('draft', 'ฉบับร่าง'),
        ('submitted', 'รออนุมัติ'),
        ('approved', 'อนุมัติแล้ว'),
        ('cancelled', 'ยกเลิก'),
    ]

    po_number = models.CharField(
        max_length=30,
        unique=True,
        verbose_name='เลขที่ใบสั่งซื้อ'
    )

    supplier = models.ForeignKey(
        'purchasing.Supplier',
        on_delete=models.PROTECT,
        related_name='purchase_orders',
        verbose_name='ผู้จำหน่าย'
    )

    branch = models.ForeignKey(
        'branches.Branch',
        on_delete=models.PROTECT,
        related_name='purchase_orders',
        verbose_name='สาขาที่รับสินค้า'
    )

    order_date = models.DateField(
        verbose_name='วันที่สั่งซื้อ'
    )

    expected_date = models.DateField(
        null=True,
        blank=True,
        verbose_name='วันที่คาดว่าจะได้รับ'
    )

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='draft',
        verbose_name='สถานะ'
    )

    note = models.TextField(
        blank=True,
        verbose_name='หมายเหตุ'
    )

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='created_purchase_orders',
        verbose_name='ผู้สร้าง'
    )

    approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='approved_purchase_orders',
        null=True,
        blank=True,
        verbose_name='ผู้อนุมัติ'
    )

    approved_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name='วันที่อนุมัติ'
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.po_number

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'ใบสั่งซื้อ'
        verbose_name_plural = 'ใบสั่งซื้อ'
        
        permissions = [
            ('approve_purchaseorder', 'Can approve purchase order'),
            ('view_purchaseorder_report', 'Can view purchase order report'),
        ]

class PurchaseOrderItem(models.Model):
    
    purchase_order = models.ForeignKey(
        PurchaseOrder,
        on_delete=models.CASCADE,
        related_name='items',
        verbose_name='ใบสั่งซื้อ'
    )

    product = models.ForeignKey(
        'catalog.Product',
        on_delete=models.PROTECT,
        related_name='purchase_order_items',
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

    unit = models.CharField(
        max_length=20,
        choices=Product.UNIT_CHOICES,
        default='piece'
    )

    quantity = models.DecimalField(
        max_digits=12,
        decimal_places=3,
        verbose_name='จำนวนสั่งซื้อ'
    )

    unit_price = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        verbose_name='ราคาต่อหน่วย'
    )

    line_total = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        verbose_name='มูลค่ารวม'
    )

    def __str__(self):
        return f"{self.sku} - {self.product_name}"

    class Meta:
        ordering = ['id']
        constraints = [
            models.UniqueConstraint(
                fields=['purchase_order', 'product'],
                name='unique_product_per_purchase_order'
            ),
            models.CheckConstraint(
                condition=models.Q(quantity__gt=0),
                name='po_item_quantity_gt_zero'
            ),
            models.CheckConstraint(
                condition=models.Q(unit_price__gte=0),
                name='po_item_unit_price_gte_zero'
            ),
            models.CheckConstraint(
                condition=models.Q(line_total__gte=0),
                name='po_item_line_total_gte_zero'
            ),
        ]
        verbose_name = 'รายการสินค้าในใบสั่งซื้อ'
        verbose_name_plural = 'รายการสินค้าในใบสั่งซื้อ'

