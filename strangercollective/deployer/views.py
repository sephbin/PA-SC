from django.http import HttpResponseForbidden, JsonResponse
from django.shortcuts import render
from django.views.decorators.cache import never_cache

from . import core


@never_cache
def deploy_page(request):
    """/admin/deploy/ - superusers only. GET shows the page; ?status=1 is polled for the log; POST starts a deploy."""
    if not request.user.is_superuser:
        return HttpResponseForbidden('Superusers only.')

    if request.GET.get('status'):
        return JsonResponse({'running': core.is_running(), 'log': core.read_log(), 'console': core.read_console()})

    message, ok = '', None
    if request.method == 'POST':
        ok, message = core.trigger()
    cfg = core.config()
    return render(request, 'deployer/deploy.html', {
        'title': 'Deploy', 'repos': cfg['repos'], 'always_on': cfg['always_on'],
        'message': message, 'ok': ok, 'started': ok is True,
        'running': core.is_running(), 'site_title': 'Deploy',
    })
