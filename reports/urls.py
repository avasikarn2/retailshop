
from django.urls import path
from . import views

urlpatterns = [
    path(
        'sales/', views.sales_report, name='sales_report'
    ),
]
