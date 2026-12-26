from django.contrib.auth.decorators import login_required
from django.shortcuts import render
from django.contrib import messages


from branches.models import Branch, Profile
from catalog.models import Category, Product
from django.contrib.auth.models import User
from django.contrib.auth import authenticate, login, logout
from .forms import  SignUpForm
from django.views.decorators.csrf import csrf_exempt, csrf_protect
from django.views.decorators.csrf import csrf_exempt, csrf_protect
from django.shortcuts import render, redirect, get_object_or_404
from django.views.decorators.http import require_POST, require_GET
from django.db import transaction


@csrf_protect
def login_view(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')

        user = authenticate(request, username=username, password=password)
        
        if user is not None:
            login(request, user)
    
            # Get profile
            try:
                profile = Profile.objects.get(user=user)
            except Profile.DoesNotExist:
                messages.error(request, "Profile not found.")
                return redirect("login")

            # Role-based redirect
            if user.is_superuser:
                messages.success(request, f'🎉 ยินดีต้อนรับกลับบ้าน {user.username}' )
                return redirect("admin")#หน้าที่เข้าไปจัดการ ของ  django

            elif profile.role == "staff":
                messages.success(request, f'🎉 ยินดีต้อนรับกลับบ้าน {user.username}' )
                return redirect("dashboard")

            elif profile.role == "user":
                messages.success(request, f'🎉 ยินดีต้อนรับกลับบ้าน {user.username}' )
                return redirect("sales_list")

            else:
                messages.error(request, "Unknown role.")
                return redirect("login")
        
        else:
            messages.error(request, "ข้อมูลผู้ใช้งานไม่ถูกต้อง ลองใหม่")
            return redirect('login')

    return render(request, 'login.html')
    

@require_POST
def logout_view(request):
        logout(request)
        messages.success(request, 'ท่านออกจากระบบงานแล้ว You have been logged out.')
        
        return redirect('login')

@csrf_protect
def signup_view(request):

    branchs = Branch.objects.filter(
        is_active=True
    ).order_by('branch_name')

    if request.method == 'POST':

        username = request.POST.get('username', '').strip()
        password = request.POST.get('password')
        user_code = request.POST.get('user_code', '').strip()
        your_name = request.POST.get('your_name', '').strip()
        branch_id = request.POST.get('branch_name')

        if User.objects.filter(username=username).exists():
            messages.error(request, 'บัญชีผู้ใช้งานมีอยู่แล้ว Username already exists.')
            return redirect('signup')

        branch = Branch.objects.filter(
            pk=branch_id,
            is_active=True
        ).first()

        if not branch:
            messages.error(request, 'กรุณาเลือกสาขาที่ทำงาน Please select a valid branch.')
            return redirect('signup')

        try:
            with transaction.atomic():

                user = User.objects.create_user(
                    username=username,
                    password=password,
                )

                Profile.objects.create(
                    user=user,
                    user_code=user_code,
                    your_name=your_name,
                    branch_name=branch,
                    role='user'
                )

            messages.success(request, 'ท่านลงทะเบียนสำเร็จแล้ว.')
            return redirect('login')

        except Exception as e:
            messages.error(request, str(e))

    return render(request, 'signup.html', {
        'branchs': branchs
    })
    

@login_required
def dashboard(request):

    context = {
        'branch_count': Branch.objects.filter(
            is_active=True
        ).count(),

        'category_count': Category.objects.filter(
            is_active=True
        ).count(),

        'product_count': Product.objects.filter(
            is_active=True
        ).count(),
    }

    return render(
        request,
            'dashboard.html',
            context
    )
    
