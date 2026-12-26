
from django.contrib import admin
from .models import Company


@admin.register(Company)
class CompanyAdmin(admin.ModelAdmin):

    list_display = (
        'company_code',
        'company_name',
        'database_name',
        'status',
        'created_at',
        'expires_at',
    )

    list_filter = (
        'status',
        'created_at',
    )

    search_fields = (
        'company_code',
        'company_name',
        'database_name',
    )

    ordering = (
        'company_name',
    )

    readonly_fields = (
        'created_at',
    )
