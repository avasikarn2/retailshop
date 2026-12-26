from django.contrib import admin
from .models import Stock, StockMovement
from .models import (
    Stock,
    StockMovement,
    StockReceipt,
    StockReceiptItem,
    )

@admin.register(Stock)
class StockAdmin(admin.ModelAdmin):
    list_display = (
        'branch',
        'product',
        'quantity',
        'updated_at',
    )

    list_filter = ('branch',)
    search_fields = (
        'product__name',
        'product__sku',
    )


@admin.register(StockMovement)
class StockMovementAdmin(admin.ModelAdmin):
    list_display = (
        'branch',
        'product',
        'movement_type',
        'quantity',
        'created_by',
        'created_at',
    )

    list_filter = (
        'branch',
        'movement_type',
        'created_at',
    )

    search_fields = (
        'product__name',
        'product__sku',
        'reference',
    )

    readonly_fields = ('created_at',)

class StockReceiptItemInline(admin.TabularInline):
    model = StockReceiptItem
    extra = 0


@admin.register(StockReceipt)
class StockReceiptAdmin(admin.ModelAdmin):

    list_display = (
        'receipt_number',
        'branch',
        'status',
        'created_by',
        'received_by',
        'created_at',
        'received_at',
    )

    list_filter = (
        'branch',
        'status',
        'created_at',
    )

    search_fields = (
        'receipt_number',
        'branch__branch_name',
    )

    readonly_fields = (
        'status',
        'created_at',
        'received_at',
    )

    inlines = [
        StockReceiptItemInline,
    ]


@admin.register(StockReceiptItem)
class StockReceiptItemAdmin(admin.ModelAdmin):

    list_display = (
        'receipt',
        'product_name',
        'sku',
        'quantity',
        'unit_cost',
        'line_total',
    )

    search_fields = (
        'product_name',
        'sku',
        'receipt__receipt_number',
    )
