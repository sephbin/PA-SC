from django.contrib.auth import views as auth_views
from django.urls import path

from . import views

app_name = 'portal'

urlpatterns = [
    path('', views.dashboard, name='dashboard'),
    path('login/', auth_views.LoginView.as_view(template_name='portal/login.html', redirect_authenticated_user=True),
         name='login'),
    path('logout/', auth_views.LogoutView.as_view(next_page='portal:login'), name='logout'),
    path('project/<slug:code>/', views.project, name='project'),
    path('project/<slug:code>/access/', views.project_access, name='project_access'),
    path('issue/<int:issue_id>/publish/', views.publish_issue, name='publish_issue'),
    path('download/<int:pk>/', views.download, name='download'),
    path('preview/<int:pk>/', views.preview, name='preview'),
    path('preview/<int:pk>/file/', views.preview_file, name='preview_file'),
    path('viewer/<int:issue_id>/', views.viewer, name='viewer'),
    path('viewer/<int:issue_id>/<path:rel>', views.viewer, name='viewer_file'),
]
