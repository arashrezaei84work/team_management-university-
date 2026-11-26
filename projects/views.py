from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.contrib import messages
from django.db.models import Q
from .models import Project
from .forms import ProjectForm
from tasks.models import Task
from tasks.forms import TaskForm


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

    context = {
        'project': project,
        'todo_tasks': todo_tasks,
        'in_progress_tasks': in_progress_tasks,
        'review_tasks': review_tasks,
        'done_tasks': done_tasks,
        'task_form': task_form,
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
        try:
            user_to_add = User.objects.get(username=username)
            project.members.add(user_to_add)
            messages.success(request, f'کاربر {username} به تیم پروژه اضافه شد.')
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