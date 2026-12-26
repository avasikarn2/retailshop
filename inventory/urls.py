from django.urls import path
from . import views

urlpatterns = [
    path('receipts/', views.stock_receipt_list, name='stock_receipt_list'),
    path('receipts/create/', views.stock_receipt_create, name='stock_receipt_create'),
    path('receipts/<int:pk>/', views.stock_receipt_detail, name='stock_receipt_detail'),

    path('receipts/<int:pk>/confirm/', views.stock_receipt_confirm, name='stock_receipt_confirm'),
    
    path('stock/', views.stock_overview, name='stock_overview'),
    path('stock/movements/', views.stock_movement_list, name='stock_movement_list'),
    
    # =====================================
    # STOCK ADJUSTMENT URLS
    # =====================================

    path(
        'adjustments/',
        views.stock_adjustment_list,
        name='stock_adjustment_list'
    ),

    path(
        'adjustments/create/',
        views.stock_adjustment_create,
        name='stock_adjustment_create'
    ),

    path(
        'adjustments/<int:pk>/',
        views.stock_adjustment_detail,
        name='stock_adjustment_detail'
    ),

    path(
        'adjustments/<int:pk>/confirm/',
        views.stock_adjustment_confirm,
        name='stock_adjustment_confirm'
    ),

    path(
    'adjustments/product-stock/',
    views.stock_adjustment_product_stock,
    name='stock_adjustment_product_stock'
    ),
    
    path(
        'adjustments/product-unit/',
        views.stock_adjustment_product_unit,
        name='stock_adjustment_product_unit'
    ),
    path(
        'transfers/',
        views.stock_transfer_list,
        name='stock_transfer_list'
    ),

    path(
        'transfers/create/',
        views.stock_transfer_create,
        name='stock_transfer_create'
    ),

    path(
        'transfers/<int:pk>/',
        views.stock_transfer_detail,
        name='stock_transfer_detail'
    ),

    path(
        'transfers/<int:pk>/ship/',
        views.stock_transfer_ship,
        name='stock_transfer_ship'
    ),

    path(
        'transfers/<int:pk>/receive/',
        views.stock_transfer_receive,
        name='stock_transfer_receive'
    ),
    path(
        'transfers/product-stock/',
        views.stock_transfer_product_stock,
        name='stock_transfer_product_stock'
    ),
    path(
    'transfers/report/',
    views.stock_transfer_report,
    name='stock_transfer_report'
    ),
    
    path('tempreceipts/create/', views.stock_tempreceipt_create, name='stock_tempreceipt_create'),
    
  
]