from django.db import models
from django.contrib.auth.models import User
from projects.models import Project
from django.core.validators import FileExtensionValidator


class Task(models.Model):
    STATUS_CHOICES = [
        ('todo', 'برای انجام'),
        ('in_progress', 'در حال انجام'),
        ('review', 'در انتظار بررسی'),
        ('done', 'انجام شده'),
    ]

    PRIORITY_CHOICES = [
        ('low', 'کم'),
        ('medium', 'متوسط'),
        ('high', 'فوری'),
    ]

    project = models.ForeignKey(
        Project,
        on_delete=models.CASCADE,
        related_name='tasks',
        verbose_name='پروژه مربوطه'
    )
    title = models.CharField(max_length=255, verbose_name='عنوان وظیفه')
    description = models.TextField(blank=True, verbose_name='توضیحات')
    assigned_to = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='assigned_tasks',
        verbose_name='مسئول انجام'
    )
    created_by = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='created_tasks',
        verbose_name='ایجاد کننده'
    )
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='todo',
        verbose_name='وضعیت'
    )
    priority = models.CharField(
        max_length=15,
        choices=PRIORITY_CHOICES,
        default='medium',
        verbose_name='اولویت'
    )
    due_date = models.DateField(null=True, blank=True, verbose_name='مهلت انجام')
    attachment = models.FileField(
        upload_to='task_attachments/',
        null=True, blank=True,
        validators=[FileExtensionValidator(
            allowed_extensions=['pdf', 'png', 'jpg', 'jpeg', 'docx', 'xlsx', 'zip']
        )],
        verbose_name='فایل پیوست'
    )
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاریخ ثبت')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='آخرین ویرایش')

    class Meta:
        ordering = ['-priority', 'due_date', '-created_at']
        verbose_name = 'وظیفه'
        verbose_name_plural = 'وظایف'

    def __str__(self):
        return f"{self.title} - {self.project.title}"


class TaskComment(models.Model):
    task = models.ForeignKey(
        Task,
        on_delete=models.CASCADE,
        related_name='comments',
        verbose_name='وظیفه'
    )
    author = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        verbose_name='نویسنده'
    )
    content = models.TextField(verbose_name='متن نظر')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاریخ ثبت')

    class Meta:
        ordering = ['created_at']
        verbose_name = 'نظر'
        verbose_name_plural = 'نظرات'

    def __str__(self):
        return f"نظر {self.author.username} روی {self.task.title}"