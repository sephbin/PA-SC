from django.urls import include, re_path as url
from rest_framework import routers
from django.urls import path
from . import views

# router = routers.DefaultRouter()
# router.register(r'characters', views.CharacterViewSet)

urlpatterns = [
	path(r'gallery/', views.gallery),
	path(r'galleryGet/', views.galleryGet),
	path(r'galleryPost/', views.galleryPost),
	path(r'character/<int:charID>/<str:page>', views.charContent),
	path(r'mcharactercreation/<str:left>/<str:right>/<str:center>/', views.splitPage),
	path(r'mcharactercreation/<str:left>/<str:right>/', views.splitPage),
	path(r'mcharactercreation/<str:left>/', views.splitPage),
	path(r'fvtt/<str:char>/', views.fvttCharPage),
	path(r'c/<str:char>/', views.charPage),
	path(r'p/<str:pformat>/<str:char>/<str:left>/<str:right>/<str:center>/', views.splitPage),
	path(r'p/<str:pformat>/<str:left>/<str:right>/<str:center>/', views.splitPage),
	path(r'p/<str:pformat>/<str:left>/<str:right>/', views.splitPage),
	path(r'p/<str:pformat>/<str:left>/', views.splitPage),
	path(r'p/<str:pformat>/', views.splitPage),

	# url(r'api/', include(router.urls)),
    # url(r'^api-auth/', include('rest_framework.urls', namespace='rpgapi')),

]