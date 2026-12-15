from django.shortcuts import render
from django.views.decorators.http import require_GET


@require_GET
def splash(request):
    return render(request, 'landing/splash.html')
