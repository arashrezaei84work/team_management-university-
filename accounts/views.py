from django.shortcuts import render, redirect
from django.contrib.auth import login, logout
from django.contrib import messages
from .forms import UserRegistrationForm, UserLoginForm
from django.contrib.auth.decorators import login_required
from django.db.models import Q
from .forms import UserRegistrationForm, UserLoginForm, UserUpdateForm, ProfileUpdateForm
from projects.models import Project, ProjectMembership
from tasks.models import Task
from django.shortcuts import get_object_or_404
from django.contrib.auth.models import User
from django.views.decorators.http import require_POST


def register_view(request):
    if request.user.is_authenticated:
        return redirect('projects:dashboard')

    if request.method == 'POST':
        form = UserRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save()
            user.profile.role_title = 'عضو تیم'
            user.profile.save()
            login(request, user)
            messages.success(request, f'خوش آمدی {user.first_name} عزیز! حساب کاربری شما با موفقیت ساخته شد.')
            return redirect('projects:dashboard')
    else:
        form = UserRegistrationForm()

    return render(request, 'accounts/register.html', {'form': form})


def login_view(request):
    if request.user.is_authenticated:
        return redirect('projects:dashboard')

    if request.method == 'POST':
        form = UserLoginForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            return redirect('projects:dashboard')
        else:
            messages.error(request, 'نام کاربری یا رمز عبور اشتباه است.')
    else:
        form = UserLoginForm()

    return render(request, 'accounts/login.html', {'form': form})


def logout_view(request):
    logout(request)
    messages.info(request, 'با موفقیت از حساب کاربری خود خارج شدید.')
    return redirect('accounts:login')



@login_required
def profile_view(request):
    profile = request.user.profile

    if request.method == 'POST':
        user_form = UserUpdateForm(request.POST, instance=request.user)
        profile_form = ProfileUpdateForm(request.POST, request.FILES, instance=profile, user=request.user)
        if user_form.is_valid() and profile_form.is_valid():
            user_form.save()
            profile_form.save()
            messages.success(request, 'اطلاعات پروفایل شما با موفقیت بروزرسانی شد.')
            return redirect('accounts:profile')
        else:
            messages.error(request, 'لطفاً خطاهای فرم را بررسی کنید (پسوند مجاز تصویر: png, jpg, jpeg).')
    else:
        user_form = UserUpdateForm(instance=request.user)
        profile_form = ProfileUpdateForm(instance=profile, user=request.user)

    user_projects = Project.objects.filter(
        Q(owner=request.user) | Q(members=request.user)
    ).distinct().with_progress()

    memberships_map = {
        m.project_id: m
        for m in ProjectMembership.objects.filter(user=request.user, project__in=user_projects)
    }

    project_roles = []
    for project in user_projects:
        membership = memberships_map.get(project.id)
        if membership:
            role_code = membership.role
            role_label = membership.get_role_display()
            joined_at = membership.joined_at
        elif project.owner_id == request.user.id:
            role_code = 'owner'
            role_label = 'مدیر پروژه'
            joined_at = project.created_at
        else:
            role_code = 'member'
            role_label = 'عضو تیم'
            joined_at = project.created_at

        project_roles.append({
            'project': project,
            'role_code': role_code,
            'role_label': role_label,
            'joined_at': joined_at,
            'my_tasks_count': project.tasks.filter(assigned_to=request.user).count(),
        })

    my_tasks = Task.objects.filter(assigned_to=request.user)
    total_tasks = my_tasks.count()
    done_tasks = my_tasks.filter(status='done').count()
    active_tasks = total_tasks - done_tasks
    completion_rate = int((done_tasks / total_tasks) * 100) if total_tasks > 0 else 0

    context = {
        'user_form': user_form,
        'profile_form': profile_form,
        'project_roles': project_roles,
        'projects_count': user_projects.count(),
        'active_tasks': active_tasks,
        'done_tasks': done_tasks,
        'completion_rate': completion_rate,
    }
    return render(request, 'accounts/profile.html', context)




@login_required
@require_POST
def update_user_role_view(request, user_id):
    if not (request.user.is_superuser or request.user.is_staff):
        messages.error(request, 'فقط مدیر سیستم می‌تواند نقش سازمانی افراد را تغییر دهد.')
        return redirect('projects:team_members')

    target_user = get_object_or_404(User, pk=user_id)
    new_role = request.POST.get('role_title', '').strip()
    target_user.profile.role_title = new_role
    target_user.profile.save()
    messages.success(request, f'نقش سازمانی {target_user.username} به «{new_role or "عضو تیم"}» تغییر یافت.')
    return redirect('projects:team_members')