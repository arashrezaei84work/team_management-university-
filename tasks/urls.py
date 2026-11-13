from django.urls import path
from . import views

app_name = 'tasks'

urlpatterns = [
    path('create/<int:project_pk>/', views.create_task_view, name='create_task'),
    path('delete/<int:task_pk>/', views.delete_task_view, name='delete_task'),
]