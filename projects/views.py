from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.contrib import messages
from django.db.models import Q
from .models import Project
from .forms import ProjectForm
from tasks.models import Task
from tasks.forms import TaskForm
import calendar
from django.utils import timezone
from django.db.models import Count
from .models import Project, ProjectMembership


@login_required
def dashboard_view(request):
    user_projects = Project.objects.filter(
        Q(owner=request.user) | Q(members=request.user)
    ).distinct().with_progress()

    my_tasks = Task.objects.filter(assigned_to=request.user)
    todo_count = my_tasks.filter(status='todo').count()
    in_progress_count = my_tasks.filter(status='in_progress').count()
    done_count = my_tasks.filter(status='done').count()

    if request.method == 'POST':
        form = ProjectForm(request.POST)
        if form.is_valid():
            project = form.save(commit=False)
            project.owner = request.user
            project.save()
            form.save_m2m()
            project.members.add(request.user)
            ProjectMembership.objects.get_or_create(
                project=project,
                user=request.user,
                defaults={'role': 'owner'}
            )
            for member in project.members.exclude(pk=request.user.pk):
                ProjectMembership.objects.get_or_create(
                    project=project,
                    user=member,
                    defaults={'role': 'member'}
                )
            messages.success(request, f'پروژه «{project.title}» با موفقیت ایجاد شد.')
            return redirect('projects:project_detail', pk=project.pk)
    else:
        form = ProjectForm()

    context = {
        'projects': user_projects,
        'my_tasks': my_tasks[:6],
        'todo_count': todo_count,
        'in_progress_count': in_progress_count,
        'done_count': done_count,
        'form': form,
    }
    return render(request, 'projects/dashboard.html', context)


@login_required
def edit_project_view(request, pk):
    project = get_object_or_404(Project, pk=pk)
    if request.user != project.owner:
        messages.error(request, 'فقط مدیر پروژه می‌تواند پروژه را ویرایش کند.')
        return redirect('projects:project_detail', pk=pk)

    if request.method == 'POST':
        form = ProjectForm(request.POST, instance=project)
        if form.is_valid():
            form.save()
            messages.success(request, 'پروژه با موفقیت ویرایش شد.')

    return redirect('projects:project_detail', pk=pk)


@login_required
def project_detail_view(request, pk):
    project = get_object_or_404(Project, pk=pk)

    if request.user != project.owner and request.user not in project.members.all():
        messages.error(request, 'شما به این پروژه دسترسی ندارید.')
        return redirect('projects:dashboard')

    todo_tasks = project.tasks.filter(status='todo')
    in_progress_tasks = project.tasks.filter(status='in_progress')
    review_tasks = project.tasks.filter(status='review')
    done_tasks = project.tasks.filter(status='done')

    task_form = TaskForm(project=project)
    project_edit_form = ProjectForm(instance=project)

    context = {
        'project': project,
        'todo_tasks': todo_tasks,
        'in_progress_tasks': in_progress_tasks,
        'review_tasks': review_tasks,
        'done_tasks': done_tasks,
        'task_form': task_form,
        'project_edit_form': project_edit_form,
    }
    return render(request, 'projects/project_detail.html', context)

@login_required
def add_member_view(request, pk):
    project = get_object_or_404(Project, pk=pk)
    if request.user != project.owner:
        messages.error(request, 'فقط مدیر پروژه می‌تواند عضو جدید اضافه کند.')
        return redirect('projects:project_detail', pk=pk)

    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        role = request.POST.get('role', 'member')
        valid_roles = [choice[0] for choice in ProjectMembership.ROLE_CHOICES]
        if role not in valid_roles:
            role = 'member'

        try:
            user_to_add = User.objects.get(username=username)
            project.members.add(user_to_add)
            membership, created = ProjectMembership.objects.update_or_create(
                project=project,
                user=user_to_add,
                defaults={'role': role}
            )
            action_text = 'اضافه شد' if created else 'بروزرسانی شد'
            messages.success(request, f'نقش کاربر {username} ({membership.get_role_display()}) در تیم پروژه {action_text}.')
        except User.DoesNotExist:
            messages.error(request, 'کاربری با این نام کاربری یافت نشد.')

    return redirect('projects:project_detail', pk=pk)


@login_required
def delete_project_view(request, pk):
    project = get_object_or_404(Project, pk=pk)

    if request.user != project.owner:
        messages.error(request, 'فقط مدیر پروژه می‌تواند پروژه را حذف کند.')
        return redirect('projects:project_detail', pk=pk)

    if request.method == 'POST':
        project_title = project.title
        project.delete()
        messages.info(request, f'پروژه «{project_title}» با موفقیت حذف شد.')
        return redirect('projects:dashboard')

    return redirect('projects:project_detail', pk=pk)



@login_required
def my_projects_view(request):
    status_filter = request.GET.get('status', 'all')
    search_query = request.GET.get('q', '').strip()

    projects = Project.objects.filter(
        Q(owner=request.user) | Q(members=request.user)
    ).distinct().with_progress()

    if status_filter in ['active', 'completed', 'archived']:
        projects = projects.filter(status=status_filter)

    if search_query:
        projects = projects.filter(
            Q(title__icontains=search_query) | Q(description__icontains=search_query)
        )

    context = {
        'projects': projects,
        'status_filter': status_filter,
        'search_query': search_query,
        'form': ProjectForm(),
    }
    return render(request, 'projects/my_projects.html', context)


@login_required
def my_tasks_view(request):
    scope = request.GET.get('scope', 'mine')
    status_filter = request.GET.get('status', 'all')
    priority_filter = request.GET.get('priority', 'all')

    user_projects = Project.objects.filter(
        Q(owner=request.user) | Q(members=request.user)
    ).distinct()

    if scope == 'all':
        tasks = Task.objects.filter(project__in=user_projects)
    else:
        tasks = Task.objects.filter(assigned_to=request.user)

    tasks = tasks.select_related('project', 'assigned_to')

    if status_filter in ['todo', 'in_progress', 'review', 'done']:
        tasks = tasks.filter(status=status_filter)

    if priority_filter in ['low', 'medium', 'high']:
        tasks = tasks.filter(priority=priority_filter)

    context = {
        'tasks': tasks,
        'scope': scope,
        'status_filter': status_filter,
        'priority_filter': priority_filter,
        'today': timezone.localdate(),
    }
    return render(request, 'projects/my_tasks.html', context)


@login_required
def calendar_view(request):
    today = timezone.localdate()
    try:
        year = int(request.GET.get('year', today.year))
        month = int(request.GET.get('month', today.month))
        if not (1 <= month <= 12):
            month = today.month
    except ValueError:
        year, month = today.year, today.month

    prev_month, prev_year = (12, year - 1) if month == 1 else (month - 1, year)
    next_month, next_year = (1, year + 1) if month == 12 else (month + 1, year)

    user_projects = Project.objects.filter(
        Q(owner=request.user) | Q(members=request.user)
    ).distinct()

    month_tasks = Task.objects.filter(
        project__in=user_projects,
        due_date__year=year,
        due_date__month=month
    ).select_related('project', 'assigned_to')

    tasks_by_day = {}
    for task in month_tasks:
        tasks_by_day.setdefault(task.due_date.day, []).append(task)

    cal = calendar.Calendar(firstweekday=5)  # شروع هفته از شنبه
    weeks = []
    for week in cal.monthdayscalendar(year, month):
        week_data = []
        for day in week:
            week_data.append({
                'day': day,
                'is_today': (day == today.day and month == today.month and year == today.year),
                'tasks': tasks_by_day.get(day, []) if day != 0 else [],
            })
        weeks.append(week_data)

    overdue_tasks = Task.objects.filter(
        project__in=user_projects,
        due_date__lt=today
    ).exclude(status='done').select_related('project')[:6]

    upcoming_tasks = Task.objects.filter(
        project__in=user_projects,
        due_date__gte=today
    ).exclude(status='done').select_related('project').order_by('due_date')[:6]

    month_names = [
        '', 'ژانویه', 'فوریه', 'مارس', 'آوریل', 'مه', 'ژوئن',
        'جولای', 'آگوست', 'سپتامبر', 'اکتبر', 'نوامبر', 'دسامبر'
    ]

    context = {
        'year': year,
        'month': month,
        'month_name': month_names[month],
        'prev_year': prev_year,
        'prev_month': prev_month,
        'next_year': next_year,
        'next_month': next_month,
        'weeks': weeks,
        'overdue_tasks': overdue_tasks,
        'upcoming_tasks': upcoming_tasks,
    }
    return render(request, 'projects/calendar.html', context)


@login_required
def team_members_view(request):
    user_projects = Project.objects.filter(
        Q(owner=request.user) | Q(members=request.user)
    ).distinct()

    members = User.objects.filter(
        Q(owned_projects__in=user_projects) | Q(joined_projects__in=user_projects)
    ).select_related('profile').distinct().annotate(
        active_tasks_count=Count(
            'assigned_tasks',
            filter=Q(assigned_tasks__project__in=user_projects) & ~Q(assigned_tasks__status='done'),
            distinct=True
        ),
        done_tasks_count=Count(
            'assigned_tasks',
            filter=Q(assigned_tasks__project__in=user_projects, assigned_tasks__status='done'),
            distinct=True
        ),
    )

    context = {
        'members': members,
        'projects_count': user_projects.count(),
    }
    return render(request, 'projects/team_members.html', context)


@login_required
def reports_view(request):
    today = timezone.localdate()
    user_projects = Project.objects.filter(
        Q(owner=request.user) | Q(members=request.user)
    ).distinct().with_progress()

    all_tasks = Task.objects.filter(project__in=user_projects)
    total_tasks = all_tasks.count()

    todo_count = all_tasks.filter(status='todo').count()
    in_progress_count = all_tasks.filter(status='in_progress').count()
    review_count = all_tasks.filter(status='review').count()
    done_count = all_tasks.filter(status='done').count()
    overdue_count = all_tasks.filter(due_date__lt=today).exclude(status='done').count()

    high_count = all_tasks.filter(priority='high').count()
    medium_count = all_tasks.filter(priority='medium').count()
    low_count = all_tasks.filter(priority='low').count()

    def pct(part):
        return int((part / total_tasks) * 100) if total_tasks > 0 else 0

    context = {
        'projects': user_projects,
        'total_tasks': total_tasks,
        'done_count': done_count,
        'overdue_count': overdue_count,
        'completion_rate': pct(done_count),
        'status_stats': [
            {'label': 'برای انجام', 'count': todo_count, 'pct': pct(todo_count), 'color': 'bar-purple'},
            {'label': 'در حال انجام', 'count': in_progress_count, 'pct': pct(in_progress_count), 'color': 'bar-blue'},
            {'label': 'در انتظار بررسی', 'count': review_count, 'pct': pct(review_count), 'color': 'bar-amber'},
            {'label': 'تکمیل شده', 'count': done_count, 'pct': pct(done_count), 'color': 'bar-green'},
        ],
        'priority_stats': [
            {'label': 'فوری (High)', 'count': high_count, 'pct': pct(high_count), 'color': 'bar-danger'},
            {'label': 'متوسط (Medium)', 'count': medium_count, 'pct': pct(medium_count), 'color': 'bar-amber'},
            {'label': 'کم (Low)', 'count': low_count, 'pct': pct(low_count), 'color': 'bar-green'},
        ],
    }
    return render(request, 'projects/reports.html', context)