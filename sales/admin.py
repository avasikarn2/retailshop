
from django.contrib import admin
from .models import Sale, SaleItem, Payment


class SaleItemInline(admin.TabularInline):
    model = SaleItem
    extra = 0


class PaymentInline(admin.TabularInline):
    model = Payment
    extra = 0


@admin.register(Sale)
class SaleAdmin(admin.ModelAdmin):

    list_display = (
        'sale_number',
        'branch',
        'cashier',
        'status',
        'total_amount',
        'created_at',
    )

    list_filter = (
        'branch',
        'status',
        'created_at',
    )

    search_fields = (
        'sale_number',
        'cashier__username',
    )

    inlines = [
        SaleItemInline,
        PaymentInline,
    ]


@admin.register(SaleItem)
class SaleItemAdmin(admin.ModelAdmin):

    list_display = (
        'sale',
        'product_name',
        'sku',
        'quantity',
        'unit_price',
        'line_total',
    )

    search_fields = (
        'product_name',
        'sku',
        'sale__sale_number',
    )


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):

    list_display = (
        'sale',
        'payment_method',
        'amount',
        'reference',
        'created_at',
    )

    list_filter = (
        'payment_method',
        'created_at',
    )
