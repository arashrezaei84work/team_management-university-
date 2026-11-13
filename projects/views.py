from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse


@login_required
def dashboard_view(request):
    return HttpResponse(f"<h1>داشبورد مدیریت پروژه - خوش آمدید {request.user.first_name}</h1><a href='/accounts/logout/'>خروج</a>")