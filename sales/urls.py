
from . import views
from django.contrib import admin
from django.urls import path, include


urlpatterns = [

    # Sales Management
    path('sales/', views.sales_list, name='sales_list'),
    path('sales/create/', views.sales_create, name='sales_create'),
    path('sales/<int:pk>/', views.sales_detail, name='sales_detail'),
    
    path('<int:pk>/payment/',
        views.sales_payment_create,
        name='sales_payment_create'
    ),
    
    path('<int:pk>/complete/',
        views.sales_complete,
        name='sales_complete'
    ),
    path('returns/create/',
        views.sales_return_create,
        name='sales_return_create'
    ),
    path('returns/<int:pk>/',
        views.sales_return_detail,
        name='sales_return_detail'
    ),
    path(
        'returns/<int:pk>/complete/',
        views.sales_return_complete,
        name='sales_return_complete'
    ),
    path(
        'returns/',
        views.sales_return_list,
        name='sales_return_list'
    ),
]
