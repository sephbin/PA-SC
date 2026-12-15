from django.urls import include, re_path as url
from rest_framework import routers
from django.urls import path
from . import views

# router = routers.DefaultRouter()
# router.register(r'characters', views.CharacterViewSet)

urlpatterns = [
	path(r'<str:root>/', views.index),
	path(r'<str:root>/<path:path>', views.index),


]


