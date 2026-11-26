from django.db import models
from django.contrib.auth.models import User
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.core.validators import FileExtensionValidator


class Profile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile', verbose_name='کاربر')
    role_title = models.CharField(max_length=100, blank=True, verbose_name='عنوان تخصصی')
    avatar = models.ImageField(
        upload_to='avatars/',
        blank=True, null=True,
        validators=[FileExtensionValidator(allowed_extensions=['png', 'jpg', 'jpeg'])],
        verbose_name='تصویر پروفایل'
    )
    bio = models.TextField(blank=True, verbose_name='بیوگرافی کوتاه')

    class Meta:
        verbose_name = 'پروفایل کاربری'
        verbose_name_plural = 'پروفایل‌های کاربری'

    def __str__(self):
        return f"{self.user.username} ({self.role_title or 'عضو تیم'})"


@receiver(post_save, sender=User)
def create_or_update_user_profile(sender, instance, created, **kwargs):
    if created:
        Profile.objects.create(user=instance)
    else:
        Profile.objects.get_or_create(user=instance)
        instance.profile.save()