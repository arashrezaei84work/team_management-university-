from django.urls import path
from . import views

app_name = 'projects'

urlpatterns = [
    path('', views.dashboard_view, name='dashboard'),
    path('project/<int:pk>/', views.project_detail_view, name='project_detail'),
    path('project/<int:pk>/edit/', views.edit_project_view, name='edit_project'),
    path('project/<int:pk>/add-member/', views.add_member_view, name='add_member'),
    path('project/<int:pk>/delete/', views.delete_project_view, name='delete_project'),
]