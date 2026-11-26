from django.db import models
from django.contrib.auth.models import User
from django.db.models import Count, Q


class ProjectQuerySet(models.QuerySet):
    def with_progress(self):
        return self.annotate(
            total_tasks=Count('tasks', distinct=True),
            done_tasks=Count('tasks', filter=Q(tasks__status='done'), distinct=True)
        )


class Project(models.Model):
    STATUS_CHOICES = [
        ('active', 'در حال اجرا'),
        ('completed', 'تکمیل شده'),
        ('archived', 'آرشیو شده'),
    ]

    title = models.CharField(max_length=200, verbose_name='عنوان پروژه')
    description = models.TextField(blank=True, verbose_name='توضیحات پروژه')
    owner = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='owned_projects',
        verbose_name='مدیر پروژه'
    )
    members = models.ManyToManyField(
        User,
        related_name='joined_projects',
        blank=True,
        verbose_name='اعضای تیم'
    )
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='active',
        verbose_name='وضعیت'
    )
    deadline = models.DateField(null=True, blank=True, verbose_name='مهلت تحویل')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاریخ ایجاد')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='آخرین بروزرسانی')

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'پروژه'
        verbose_name_plural = 'پروژه‌ها'

    def __str__(self):
        return self.title

    @property
    def progress_percentage(self):
        if hasattr(self, 'total_tasks') and hasattr(self, 'done_tasks'):
            total_tasks = self.total_tasks
            done_tasks = self.done_tasks
        else:
            total_tasks = self.tasks.count()
            done_tasks = self.tasks.filter(status='done').count()

        if total_tasks == 0:
            return 0
        return int((done_tasks / total_tasks) * 100)

    objects = ProjectQuerySet.as_manager()