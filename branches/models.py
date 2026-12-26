from django.db import models
from django.conf import settings
from django.core.exceptions import ValidationError
from django.utils import timezone
from django.contrib.auth.models import User

class Branch(models.Model):

    branch_code = models.CharField(
        max_length=20,
        unique=True
    )

    branch_name = models.CharField(
        max_length=150
    )

    address = models.TextField(
        blank=True,
        null=True
    )

    phone = models.CharField(
        max_length=30,
        blank=True
    )

    is_active = models.BooleanField(
        default=True
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    def __str__(self):
        return f"{self.branch_code} - {self.branch_name}"

    class Meta:
        ordering = ['branch_code']
        
class Profile(models.Model):
    ROLE_CHOICES = [
        ('user', 'User'),
        ('staff', 'Staff'),
        ('director', 'Director'),
    ]
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    your_name = models.CharField(max_length=50, unique=True, null=True, blank=True )
    user_code = models.CharField(max_length=20, unique=True, null=True, blank=True)
    branch_name = models.ForeignKey(Branch, on_delete=models.SET_NULL, null=True, blank=True, related_name="profiles")
    role = models.CharField(
        max_length=20,
        choices=ROLE_CHOICES,
        default='user')
   
    def __str__(self):
        return f"{self.user.username} Profile -{self.user_code}"