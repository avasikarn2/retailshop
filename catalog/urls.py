from django.urls import path
from . import views

urlpatterns = [
    path(
        'categories/', 
        views.category_list, 
        name='category_list'
    ),
    # Product
    path(
        'products/',
        views.product_list,
        name='product_list'
    ),

    path(
        'products/create/',
        views.product_create,
        name='product_create'
    ),

    path(
        'products/<int:pk>/edit/',
        views.product_update,
        name='product_update'
    ),

    path(
        'products/<int:pk>/deactivate/',
        views.product_deactivate,
        name='product_deactivate'
    ),
    # Barcode
    path(
        'barcodes/', views.barcode_list, name='barcode_list' ),

    path(
        'barcodes/create/',
        views.barcode_create,
        name='barcode_create'
    ),

    path(
        'barcodes/<int:pk>/edit/',
        views.barcode_update,
        name='barcode_update'
    ),

    path(
        'barcodes/<int:pk>/delete/',
        views.barcode_delete,
        name='barcode_delete'
    ),
]