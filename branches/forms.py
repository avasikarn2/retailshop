from django.conf import settings
from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from branches.models import Profile

class SignUpForm(UserCreationForm):
    
    your_name = forms.CharField(label="ชื่อ นามสกุลของผู้ใช้ / your name", max_length=150, required=True, help_text='Required.')
    branch_name = forms.CharField(label="สาขา / branch_name", max_length=150, required=True, help_text='Required.')
    user_code = forms.CharField(label="เลขที่บัตรพนักงาน / user_code", max_length=20, required=True, help_text='Required.')
            
    class Meta:
        model = User
        fields = ('username', 'your_name', 'branch_name', 'user_code', 'password1', 'password2')

    def __init__(self, *args, **kwargs):
        super(SignUpForm, self).__init__(*args, **kwargs)
        for fieldname in ['username', 'your_name', 'branch_name', 'user_code', 'password1', 'password2']:
            self.fields[fieldname].widget.attrs.update({'class': 'form-control'})
            
         