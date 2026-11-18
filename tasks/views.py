from django.shortcuts import render

# Create your views here.
from django.shortcuts import redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from projects.models import Project
from .models import Task
from .forms import TaskForm
import json
from django.http import JsonResponse
from django.views.decorators.http import require_POST

@login_required
def create_task_view(request, project_pk):
    project = get_object_or_404(Project, pk=project_pk)

    if request.user != project.owner and request.user not in project.members.all():
        messages.error(request, 'شما مجوز ثبت تسک در این پروژه را ندارید.')
        return redirect('projects:dashboard')

    if request.method == 'POST':
        form = TaskForm(request.POST, request.FILES, project=project)
        if form.is_valid():
            task = form.save(commit=False)
            task.project = project
            task.created_by = request.user
            task.save()
            messages.success(request, f'وظیفه «{task.title}» با موفقیت ثبت شد.')
        else:
            messages.error(request, 'خطا در ثبت اطلاعات وظیفه.')

    return redirect('projects:project_detail', pk=project.pk)


@login_required
def delete_task_view(request, task_pk):
    task = get_object_or_404(Task, pk=task_pk)
    project_pk = task.project.pk

    if request.user == task.project.owner or request.user == task.created_by:
        task.delete()
        messages.info(request, 'وظیفه مورد نظر حذف شد.')
    else:
        messages.error(request, 'شما اجازه حذف این وظیفه را ندارید.')

    return redirect('projects:project_detail', pk=project_pk)

@login_required
@require_POST
def update_task_status_view(request, task_pk):
    task = get_object_or_404(Task, pk=task_pk)
    project = task.project

    # بررسی دسترسی کاربر به پروژه
    if request.user != project.owner and request.user not in project.members.all():
        return JsonResponse({'success': False, 'error': 'عدم دسترسی'}, status=403)

    try:
        data = json.loads(request.body)
        new_status = data.get('status')
        valid_statuses = [choice[0] for choice in Task.STATUS_CHOICES]

        if new_status not in valid_statuses:
            return JsonResponse({'success': False, 'error': 'وضعیت نامعتبر است'}, status=400)

        task.status = new_status
        task.save()

        return JsonResponse({
            'success': True,
            'new_status': task.status,
            'progress': project.progress_percentage,
        })
    except json.JSONDecodeError:
        return JsonResponse({'success': False, 'error': 'فرمت داده نامعتبر است'}, status=400)