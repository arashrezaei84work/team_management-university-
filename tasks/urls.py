from django.urls import path
from . import views

app_name = 'tasks'

urlpatterns = [
    path('create/<int:project_pk>/', views.create_task_view, name='create_task'),
    path('delete/<int:task_pk>/', views.delete_task_view, name='delete_task'),
    path('update-status/<int:task_pk>/', views.update_task_status_view, name='update_task_status'),
    path('detail/<int:task_pk>/', views.task_detail_api_view, name='task_detail_api'),
    path('comment/<int:task_pk>/', views.add_comment_api_view, name='add_comment_api'),
    path('attachment/<int:task_pk>/', views.upload_attachment_api_view, name='upload_attachment_api'),
    
    path('edit/<int:task_pk>/', views.edit_task_view, name='edit_task'),
    path('comment/delete/<int:comment_pk>/', views.delete_comment_api_view, name='delete_comment_api'),
]