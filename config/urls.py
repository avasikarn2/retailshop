from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from django.shortcuts import render, redirect # ✅ Add this line
from . import views

urlpatterns = [

    path('admin/', admin.site.urls),
    
    path('', include('catalog.urls')),
    
    path('', include('branches.urls')),
    
    path('', include('sales.urls')),
    
    # Reports
    path('reports/', include('reports.urls')),
    
    # Inventory
    path('inventory/', include('inventory.urls')),
    # purchasing
    path('purchasing/', include('purchasing.urls')),
       
] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)