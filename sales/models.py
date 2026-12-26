
from django.db import models
from django.db.models import Q
from django.conf import settings

from branches.models import Branch
from catalog.models import Product


# =====================================
# SALE
# ข้อมูลใบขาย
# =====================================
class Sale(models.Model):

    STATUS_CHOICES = [
        ('draft', 'ร่างรายการ'),
        ('completed', 'ขายสำเร็จ'),
        ('voided', 'ยกเลิกการขาย'),
    ]

    sale_number = models.CharField(
        max_length=30,
        unique=True,
        null=True,
        blank=True,
        verbose_name='เลขที่ใบขาย'
    )

    branch = models.ForeignKey(
        Branch,
        on_delete=models.PROTECT,
        related_name='sales',
        verbose_name='สาขา'
    )

    cashier = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='sales',
        verbose_name='พนักงานขาย'
    )

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='draft',
        verbose_name='สถานะการขาย'
    )

    subtotal = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0,
        verbose_name='ยอดรวมก่อนส่วนลด'
    )

    discount_amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0,
        verbose_name='ส่วนลด'
    )

    total_amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0,
        verbose_name='ยอดสุทธิ'
    )

    note = models.TextField(
        blank=True,
        verbose_name='หมายเหตุ'
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name='วันที่สร้างใบขาย'
    )

    completed_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name='วันที่ขายสำเร็จ'
    )

    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name='ปรับปรุงล่าสุด'
    )

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['branch', 'status']),
            models.Index(fields=['created_at']),
        ]
        verbose_name = 'รายการขาย'
        verbose_name_plural = 'รายการขาย'

    def __str__(self):
        return self.sale_number or f'Sale #{self.pk}'


# =====================================
# SALE ITEM
# รายการสินค้าในใบขาย
# =====================================
class SaleItem(models.Model):
    
    UNIT_CHOICES = [
        ('piece', 'ชิ้น'),
        ('pack', 'Pack'),
        ('box', 'กล่อง'),
        ('bottle', 'ขวด'),
        ('kg', 'กิโลกรัม'),
        ('g', 'กรัม'),
        ('dozen', 'โหล(12ชิ้น)'),
    ]

    sale = models.ForeignKey(
        Sale,
        on_delete=models.CASCADE,
        related_name='items',
        verbose_name='ใบขาย'
    )

    product = models.ForeignKey(
        Product,
        on_delete=models.PROTECT,
        related_name='sale_items',
        verbose_name='สินค้า'
    )

    # เก็บข้อมูลสินค้า ณ เวลาขาย
    product_name = models.CharField(
        max_length=200,
        verbose_name='ชื่อสินค้า'
    )

    sku = models.CharField(
        max_length=50,
        verbose_name='รหัสสินค้า'
    )

    barcode = models.CharField(
        max_length=100,
        blank=True,
        verbose_name='บาร์โค้ดที่ใช้ขาย'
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
        verbose_name='จำนวน'
    )

    cost_price = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        verbose_name='ราคาทุน ณ เวลาขาย'
    )

    unit_price = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        verbose_name='ราคาขายต่อหน่วย'
    )

    discount_amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0,
        verbose_name='ส่วนลดรายการ'
    )

    line_total = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        verbose_name='ยอดรวมรายการ'
    )

    class Meta:
        ordering = ['id']
        constraints = [
            models.CheckConstraint(
                condition=Q(quantity__gt=0),
                name='sale_item_quantity_positive'
            ),
            models.CheckConstraint(
                condition=Q(cost_price__gte=0),
                name='sale_item_cost_nonnegative'
            ),
            models.CheckConstraint(
                condition=Q(unit_price__gte=0),
                name='sale_item_price_nonnegative'
            ),
            models.CheckConstraint(
                condition=Q(discount_amount__gte=0),
                name='sale_item_discount_nonnegative'
            ),
            models.CheckConstraint(
                condition=Q(line_total__gte=0),
                name='sale_item_total_nonnegative'
            ),
        ]
        verbose_name = 'รายการสินค้าในใบขาย'
        verbose_name_plural = 'รายการสินค้าในใบขาย'

    def __str__(self):
        return f'{self.product_name} x {self.quantity}'


# =====================================
# PAYMENT
# ประวัติการชำระเงิน
# =====================================
class Payment(models.Model):

    PAYMENT_METHOD_CHOICES = [
        ('cash', 'เงินสด'),
        ('card', 'บัตร'),
        ('transfer', 'โอนเงิน'),
        ('other', 'อื่น ๆ'),
    ]

    sale = models.ForeignKey(
        Sale,
        on_delete=models.CASCADE,
        related_name='payments',
        verbose_name='ใบขาย'
    )

    payment_method = models.CharField(
        max_length=20,
        choices=PAYMENT_METHOD_CHOICES,
        verbose_name='วิธีชำระเงิน'
    )

    amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        verbose_name='จำนวนเงินที่ชำระ'
    )

    reference = models.CharField(
        max_length=100,
        blank=True,
        verbose_name='เลขที่อ้างอิง'
    )

    note = models.CharField(
        max_length=255,
        blank=True,
        verbose_name='หมายเหตุ'
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name='วันที่ชำระเงิน'
    )

    class Meta:
        ordering = ['created_at']
        constraints = [
            models.CheckConstraint(
                condition=Q(amount__gt=0),
                name='payment_amount_positive'
            ),
        ]
        verbose_name = 'การชำระเงิน'
        verbose_name_plural = 'การชำระเงิน'

    def __str__(self):
        return f'{self.sale} - {self.amount}'

class SalesReturn(models.Model):

    STATUS_CHOICES = [
        ('draft', 'ร่างเอกสาร'),
        ('completed', 'รับคืนสำเร็จ'),
        ('cancelled', 'ยกเลิก'),
    ]

    return_number = models.CharField(
        max_length=30,
        unique=True,
        null=True,
        blank=True,
        verbose_name='เลขที่เอกสารรับคืน',
    )

    sale = models.ForeignKey(
        Sale,
        on_delete=models.PROTECT,
        related_name='returns',
        verbose_name='ใบขายอ้างอิง',
    )

    branch = models.ForeignKey(
        'branches.Branch',
        on_delete=models.PROTECT,
        related_name='sales_returns',
        verbose_name='สาขา',
    )

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='draft',
        verbose_name='สถานะเอกสาร',
    )

    reason = models.TextField(
        blank=True,
        verbose_name='เหตุผลในการคืนสินค้า',
    )

    total_amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0,
        verbose_name='มูลค่ารับคืน',
    )

    created_by = models.ForeignKey(
        'auth.User',
        on_delete=models.PROTECT,
        related_name='created_sales_returns',
        verbose_name='ผู้สร้างเอกสาร',
    )

    received_by = models.ForeignKey(
        'auth.User',
        on_delete=models.PROTECT,
        related_name='completed_sales_returns',
        null=True,
        blank=True,
        verbose_name='ผู้รับคืนสินค้า',
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name='วันที่สร้าง',
    )

    completed_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name='วันที่รับคืนสำเร็จ',
    )

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'เอกสารรับคืนสินค้า'
        verbose_name_plural = 'เอกสารรับคืนสินค้า'

    def __str__(self):
        return self.return_number or f'SR-{self.pk}'
        
# =====================================
# SALES RETURN ITEM
# =====================================

class SalesReturnItem(models.Model):

    sales_return = models.ForeignKey(
        SalesReturn,
        on_delete=models.CASCADE,
        related_name='items'
    )

    sale_item = models.ForeignKey(
        SaleItem,
        on_delete=models.PROTECT,
        related_name='sales_return_items'
    )

    product_name = models.CharField(
        max_length=255
    )

    sku = models.CharField(
        max_length=50
    )
    # สำคัญมากๆๆๆ ใช้หลาย  model
    unit = models.CharField(
        max_length=20,
        choices=Product.UNIT_CHOICES,
        default='piece'
    )

    quantity = models.DecimalField(
        max_digits=12,
        decimal_places=3
    )

    unit_price = models.DecimalField(
        max_digits=12,
        decimal_places=2
    )

    line_total = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    class Meta:
        ordering = ['id']
        verbose_name = 'Sales Return Item'
        verbose_name_plural = 'Sales Return Items'

    def __str__(self):
        return f"{self.product_name} - {self.quantity}"