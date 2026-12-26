from django.db import models


class Category(models.Model):

    name = models.CharField(
        max_length=100,
        unique=True
    )

    description = models.TextField(
        blank=True
    )

    is_active = models.BooleanField(
        default=True
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    def __str__(self):
        return self.name

    class Meta:
        ordering = ['name']


class Product(models.Model):

    UNIT_CHOICES = [
        ('piece', 'ชิ้น'),
        ('pack', 'Pack'),
        ('box', 'กล่อง'),
        ('bottle', 'ขวด'),
        ('kg', 'กิโลกรัม'),
        ('g', 'กรัม'),
        ('dozen', 'โหล(12ชิ้น)'),
    ]

    sku = models.CharField(
        max_length=50,
        unique=True
    )

    name = models.CharField(
        max_length=200
    )

    category = models.ForeignKey(
        Category,
        on_delete=models.PROTECT,
        related_name='products'
    )

    cost_price = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0
    )
    
    selling_price = models.DecimalField(
        max_digits=12,
        decimal_places=2
    )
    
    vat = models.DecimalField(
        max_digits=4,
        decimal_places=2,
        default=7
    )

    unit = models.CharField(
        max_length=20,
        choices=UNIT_CHOICES,
        default='piece'
    )

    description = models.TextField(
        blank=True
    )

    is_active = models.BooleanField(
        default=True
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    updated_at = models.DateTimeField(
        auto_now=True
    )

    def __str__(self):
        return f"{self.sku} - {self.name}"

    class Meta:
        ordering = ['name']


class ProductBarcode(models.Model):

    BARCODE_CHOICES = [
        ('EAN13', 'EAN-13'),
        ('EAN8', 'EAN-8'),
        ('UPC', 'UPC'),
        ('CODE128', 'Code 128'),
        ('OTHER', 'Other'),
    ]

    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name='barcodes'
    )

    barcode = models.CharField(
        max_length=50,
        unique=True
    )

    barcode_type = models.CharField(
        max_length=20,
        choices=BARCODE_CHOICES,
        default='EAN13'
    )

    is_primary = models.BooleanField(
        default=False
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    def __str__(self):
        return f"{self.barcode} - {self.product.name}"

    class Meta:
        ordering = ['barcode']