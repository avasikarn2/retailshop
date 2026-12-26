
from django.db import models
from django.utils import timezone


class Company(models.Model):

    STATUS_CHOICES = [
        ('active', 'ใช้งาน'),
        ('inactive', 'ระงับการใช้งาน'),
        ('trial', 'ทดลองใช้งาน'),
    ]

    company_code = models.CharField(
        max_length=20,
        unique=True,
        verbose_name='รหัสบริษัท'
    )

    company_name = models.CharField(
        max_length=255,
        verbose_name='ชื่อบริษัท'
    )

    database_name = models.CharField(
        max_length=100,
        unique=True,
        verbose_name='ชื่อฐานข้อมูล'
    )

    database_host = models.CharField(
        max_length=100,
        default='localhost',
        verbose_name='Database Host'
    )

    database_port = models.CharField(
        max_length=10,
        default='3306',
        verbose_name='Database Port'
    )

    status = models.CharField(
        max_length=10,
        choices=STATUS_CHOICES,
        default='trial',
        verbose_name='สถานะบริษัท'
    )

    created_at = models.DateTimeField(
        default=timezone.now,
        verbose_name='วันที่สร้าง'
    )

    expires_at = models.DateField(
        null=True,
        blank=True,
        verbose_name='วันหมดอายุ'
    )

    note = models.TextField(
        blank=True,
        verbose_name='หมายเหตุ'
    )

    class Meta:
        ordering = ['company_name']
        verbose_name = 'บริษัท'
        verbose_name_plural = 'บริษัท'

    def __str__(self):
        return f'{self.company_code} - {self.company_name}'
