
from django.urls import path
from . import views

urlpatterns = [
    # Supplier Management
    path('suppliers/', views.supplier_list, name='supplier_list'),
    path('suppliers/create/', views.supplier_create, name='supplier_create'),
    path('suppliers/<int:pk>/edit/', views.supplier_edit, name='supplier_edit'),
    path('suppliers/<int:pk>/', views.supplier_detail, name='supplier_detail'),

    # Purchase Order
    path('purchase-orders/', views.purchase_order_list, name='purchase_order_list'),
    path('purchase-orders/create/', views.purchase_order_create, name='purchase_order_create'),
    path('purchase-orders/<int:pk>/', views.purchase_order_detail, name='purchase_order_detail'),
    path('purchase-orders/<int:pk>/items/add/', views.purchase_order_add_item, name='purchase_order_add_item'),
    path('purchase-orders/<int:pk>/items/<int:item_id>/delete/', views.purchase_order_delete_item, name='purchase_order_delete_item'),
    path('purchase-orders/<int:pk>/submit/', views.purchase_order_submit, name='purchase_order_submit'),
    path('purchase-orders/<int:pk>/approve/', views.purchase_order_approve, name='purchase_order_approve'),
    path('purchase-orders/<int:pk>/cancel/', views.purchase_order_cancel, name='purchase_order_cancel'),
    
        # Purchase Receiving
    path(
        'receiving/',
        views.purchase_receiving_list,
        name='purchase_receiving_list'
    ),
    path(
        'receiving/create/',
        views.purchase_receiving_create,
        name='purchase_receiving_create'
    ),
    path(
        'receiving/<int:pk>/',
        views.purchase_receiving_detail,
        name='purchase_receiving_detail'
    ),
    path(
    'receiving/<int:pk>/confirm/',
    views.purchase_receiving_confirm,
    name='purchase_receiving_confirm'
    ),
]
