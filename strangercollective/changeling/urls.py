from django.urls import include, re_path as url
from rest_framework import routers
from django.urls import path
from . import views

urlpatterns = [
	path(r'clock', views.clock),
]