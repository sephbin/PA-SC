import mimetypes
import pathlib

from django.contrib.auth.decorators import login_required
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.utils._os import safe_join
from django.views.decorators.http import require_GET, require_POST

from .models import Deliverable, DownloadLog, Issue, Project, ProjectAccess

mimetypes.add_type('text/javascript', '.js')
mimetypes.add_type('text/javascript', '.mjs')
mimetypes.add_type('model/gltf-binary', '.glb')


def _access(user, project):
    """Returns (allowed, can_view_restricted) for this user on this project."""
    if user.is_staff:
        return True, True
    row = ProjectAccess.objects.filter(user=user, project=project).first()
    return (row is not None), bool(row and row.can_view_restricted)


def _visible_issues(user, project):
    qs = project.issues.all()
    return qs if user.is_staff else qs.filter(published=True)


def _issue_or_404(user, issue_id):
    """Issue the user may see, plus whether they may see restricted files. 404 (not 403) so ids don't leak."""
    issue = get_object_or_404(Issue.objects.select_related('project'), pk=issue_id)
    allowed, restricted_ok = _access(user, issue.project)
    if not allowed or not (issue.published or user.is_staff):
        raise Http404
    return issue, restricted_ok


@login_required
@require_GET
def dashboard(request):
    if request.user.is_staff:
        projects = Project.objects.all()
    else:
        projects = Project.objects.filter(access__user=request.user)
    rows = [(p, list(_visible_issues(request.user, p))) for p in projects]
    return render(request, 'portal/dashboard.html', {'rows': rows})


@login_required
@require_GET
def project(request, code):
    project = get_object_or_404(Project, code=code)
    allowed, restricted_ok = _access(request.user, project)
    if not allowed:
        raise Http404
    issues = []
    for issue in _visible_issues(request.user, project):
        files = [d for d in issue.deliverables.all() if restricted_ok or not d.restricted]
        groups = {}
        for d in files:
            groups.setdefault(d.group, []).append(d)
        order = ['Drawings', 'Schedules', '3D preview', '3D models', 'Other']
        issues.append({'issue': issue, 'groups': [(g, groups[g]) for g in order if g in groups]})
    can_publish = request.user.has_perm('portal.change_issue')
    return render(request, 'portal/project.html', {
        'project': project, 'issues': issues, 'can_publish': can_publish,
        'n_clients': project.access.count() if can_publish else 0})


@login_required
@require_POST
def publish_issue(request, issue_id):
    """Publish (or hide again) an issue. Only for people allowed to change issues."""
    if not request.user.has_perm('portal.change_issue'):
        raise Http404
    issue = get_object_or_404(Issue.objects.select_related('project'), pk=issue_id)
    issue.published = request.POST.get('action') == 'publish'
    issue.save(update_fields=['published'])
    return redirect('portal:project', code=issue.project.code)


def _deliverable_or_404(user, pk):
    """Deliverable the user may see (same rules for download and preview)."""
    d = get_object_or_404(Deliverable.objects.select_related('issue__project'), pk=pk)
    issue, restricted_ok = _issue_or_404(user, d.issue_id)
    if d.restricted and not restricted_ok:
        raise Http404
    return d


@login_required
@require_GET
def preview(request, pk):
    """Page that shows a PDF in the browser, with a download button."""
    d = _deliverable_or_404(request.user, pk)
    if d.ext != '.pdf':
        raise Http404
    return render(request, 'portal/preview.html', {'d': d, 'project': d.issue.project})


@login_required
@require_GET
def preview_file(request, pk):
    """The PDF bytes, served inline (not as an attachment). Not logged as a download."""
    d = _deliverable_or_404(request.user, pk)
    if d.ext != '.pdf':
        raise Http404
    try:
        fh = d.file.open('rb')
    except (OSError, ValueError):
        raise Http404
    resp = FileResponse(fh, content_type='application/pdf')
    resp['Content-Disposition'] = 'inline; filename="%s"' % pathlib.PurePath(d.file.name).name.replace('"', '')
    resp['Cache-Control'] = 'private, no-store'
    return resp


@login_required
@require_GET
def download(request, pk):
    d = _deliverable_or_404(request.user, pk)
    try:
        fh = d.file.open('rb')
    except (OSError, ValueError):
        raise Http404
    DownloadLog.objects.create(user=request.user, deliverable=d)
    name = pathlib.PurePath(d.file.name).name
    ctype = mimetypes.guess_type(name)[0] or 'application/octet-stream'
    return FileResponse(fh, as_attachment=True, filename=name, content_type=ctype)


@login_required
@require_GET
def viewer(request, issue_id, rel='3d-model.html'):
    """Serves the interactive 3D page (and its scripts / model files) from the issue's private folder."""
    issue, _ = _issue_or_404(request.user, issue_id)
    base = str(issue.root / 'public')
    try:
        path = safe_join(base, rel)
    except Exception:
        raise Http404
    if not pathlib.Path(path).is_file():
        raise Http404
    ctype = mimetypes.guess_type(path)[0] or 'application/octet-stream'
    resp = FileResponse(open(path, 'rb'), content_type=ctype)
    resp['Cache-Control'] = 'private, max-age=300'
    return resp
