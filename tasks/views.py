from django.shortcuts import render
from django.shortcuts import redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from projects.models import Project
from .models import Task, TaskComment
from .forms import TaskForm, TaskCommentForm
import json
from django.http import JsonResponse
from django.views.decorators.http import require_POST
from django.utils import timezone
from django.core.exceptions import ValidationError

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




@login_required
def task_detail_api_view(request, task_pk):
    task = get_object_or_404(Task, pk=task_pk)
    project = task.project

    if request.user != project.owner and request.user not in project.members.all():
        return JsonResponse({'success': False, 'error': 'عدم دسترسی'}, status=403)

    comments_data = []
    for comment in task.comments.select_related('author').all():
        comments_data.append({
            'id': comment.id,
            'author': comment.author.get_full_name() or comment.author.username,
            'author_initial': comment.author.username[:1].upper(),
            'content': comment.content,
            'created_at': timezone.localtime(comment.created_at).strftime('%Y/%m/%d - %H:%M'),
            'is_me': comment.author == request.user,
        })

    return JsonResponse({
        'success': True,
        'task': {
            'id': task.id,
            'title': task.title,
            'description': task.description or 'توضیحاتی برای این وظیفه ثبت نشده است.',
            'raw_description': task.description or '',
            'status': task.get_status_display(),
            'status_code': task.status,
            'priority': task.priority,
            'priority_display': task.get_priority_display(),
            'assigned_to': (task.assigned_to.get_full_name() or task.assigned_to.username) if task.assigned_to else 'بدون مسئول',
            'assigned_to_id': task.assigned_to_id or '',
            'created_by': task.created_by.get_full_name() or task.created_by.username,
            'due_date': task.due_date.strftime('%Y/%m/%d') if task.due_date else 'تعیین نشده',
            'due_date_iso': task.due_date.strftime('%Y-%m-%d') if task.due_date else '',
            'attachment_url': task.attachment.url if task.attachment else None,
            'attachment_name': task.attachment.name.split('/')[-1] if task.attachment else None,
            'comments': comments_data,
        }
    })

@login_required
@require_POST
def add_comment_api_view(request, task_pk):
    task = get_object_or_404(Task, pk=task_pk)
    project = task.project

    if request.user != project.owner and request.user not in project.members.all():
        return JsonResponse({'success': False, 'error': 'عدم دسترسی'}, status=403)

    try:
        data = json.loads(request.body)
        content = data.get('content', '').strip()
        if not content:
            return JsonResponse({'success': False, 'error': 'متن نظر نمی‌تواند خالی باشد.'}, status=400)

        comment = TaskComment.objects.create(
            task=task,
            author=request.user,
            content=content
        )

        return JsonResponse({
            'success': True,
            'comments_count': task.comments.count(),
            'comment': {
                'id': comment.id,
                'author': comment.author.get_full_name() or comment.author.username,
                'author_initial': comment.author.username[:1].upper(),
                'content': comment.content,
                'created_at': timezone.localtime(comment.created_at).strftime('%Y/%m/%d - %H:%M'),
                'is_me': True,
            }
        })
    except json.JSONDecodeError:
        return JsonResponse({'success': False, 'error': 'فرمت داده نامعتبر است.'}, status=400)


@login_required
@require_POST
def upload_attachment_api_view(request, task_pk):
    task = get_object_or_404(Task, pk=task_pk)
    project = task.project

    if request.user != project.owner and request.user not in project.members.all():
        return JsonResponse({'success': False, 'error': 'عدم دسترسی'}, status=403)

    uploaded_file = request.FILES.get('attachment')
    if not uploaded_file:
        return JsonResponse({'success': False, 'error': 'فایلی انتخاب نشده است.'}, status=400)

    try:
        Task._meta.get_field('attachment').run_validators(uploaded_file)
    except ValidationError as e:
        return JsonResponse({'success': False, 'error': ' '.join(e.messages)}, status=400)

    task.attachment = uploaded_file
    task.save()

    return JsonResponse({
        'success': True,
        'attachment_url': task.attachment.url,
        'attachment_name': task.attachment.name.split('/')[-1],
    })

@login_required
def edit_task_view(request, task_pk):
    task = get_object_or_404(Task, pk=task_pk)
    project = task.project

    if request.user != project.owner and request.user not in project.members.all():
        return JsonResponse({'success': False, 'error': 'عدم دسترسی'}, status=403)

    if request.method == 'POST':
        form = TaskForm(request.POST, request.FILES, instance=task, project=project)
        if form.is_valid():
            form.save()
            messages.success(request, f'وظیفه «{task.title}» ویرایش شد.')
        else:
            messages.error(request, 'خطا در ویرایش وظیفه.')

    return redirect('projects:project_detail', pk=project.pk)


@login_required
@require_POST
def delete_comment_api_view(request, comment_pk):
    comment = get_object_or_404(TaskComment, pk=comment_pk)
    if request.user != comment.author:
        return JsonResponse({'success': False, 'error': 'فقط نویسنده کامنت می‌تواند آن را حذف کند.'}, status=403)

    task = comment.task
    comment.delete()
    return JsonResponse({
        'success': True,
        'comments_count': task.comments.count(),
    })