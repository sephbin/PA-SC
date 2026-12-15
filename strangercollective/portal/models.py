"""Client delivery portal: projects -> issues -> downloadable deliverables, with per-user access."""
import pathlib

from django.conf import settings
from django.core.files.storage import FileSystemStorage
from django.db import models
from django.utils import timezone


class PrivateStorage(FileSystemStorage):
    """Files live under settings.PORTAL_PRIVATE_ROOT, which is NOT served by the web server or /media/.
    They are only reachable through the login-checked views in portal.views."""

    @property
    def base_location(self):
        return settings.PORTAL_PRIVATE_ROOT

    @property
    def location(self):
        return str(pathlib.Path(self.base_location).resolve())

    @property
    def base_url(self):
        return None


def private_storage():
    return PrivateStorage()


MODEL_EXTS = {'.ifc', '.dxf', '.3dm', '.3ds', '.obj', '.dwg', '.step', '.stp'}
KIND_BY_EXT = {
    '.pdf': 'PDF', '.xlsx': 'Excel', '.xls': 'Excel', '.csv': 'CSV', '.glb': '3D preview', '.zip': 'ZIP',
    '.ifc': 'IFC', '.dxf': 'DXF', '.3dm': 'Rhino 3dm', '.3ds': '3DS', '.obj': 'OBJ', '.dwg': 'DWG',
    '.step': 'STEP', '.stp': 'STEP',
}


class Project(models.Model):
    code = models.SlugField(max_length=40, unique=True, help_text='Short id used in folder names, e.g. PESP-PAV')
    name = models.CharField(max_length=200)
    client = models.CharField(max_length=200, blank=True)
    created = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ['code']

    def __str__(self):
        return f'{self.code} - {self.name}'


class ProjectAccess(models.Model):
    """Gives a user access to a project. Staff can always see everything."""
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='portal_access')
    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name='access')
    can_view_restricted = models.BooleanField(
        default=False, help_text='Also see files marked restricted (e.g. the cutting list)')

    class Meta:
        unique_together = [('user', 'project')]
        verbose_name_plural = 'project access'

    def __str__(self):
        return f'{self.user} -> {self.project.code}'


class Issue(models.Model):
    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name='issues')
    ref = models.CharField('Issue', max_length=20, help_text='A, B, C ...')
    date = models.DateField(default=timezone.localdate)
    note = models.TextField(blank=True)
    published = models.BooleanField(default=False, help_text='Clients only see published issues')

    class Meta:
        ordering = ['project__code', '-ref']
        unique_together = [('project', 'ref')]

    def __str__(self):
        return f'{self.project.code} issue {self.ref}'

    @property
    def root(self):
        return pathlib.Path(settings.PORTAL_PRIVATE_ROOT) / self.project.code / self.ref

    @property
    def has_viewer(self):
        return (self.root / 'public' / '3d-model.html').is_file()


def deliverable_path(instance, filename):
    folder = 'restricted' if instance.restricted else 'public'
    return f'{instance.issue.project.code}/{instance.issue.ref}/{folder}/{pathlib.Path(filename).name}'


class Deliverable(models.Model):
    issue = models.ForeignKey(Issue, on_delete=models.CASCADE, related_name='deliverables')
    title = models.CharField(max_length=200)
    file = models.FileField(upload_to=deliverable_path, storage=private_storage, max_length=300)
    restricted = models.BooleanField(default=False, help_text='Only users with the restricted flag can download it')
    uploaded = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ['restricted', 'title']

    def __str__(self):
        return f'{self.issue} - {self.title}'

    @property
    def ext(self):
        return pathlib.PurePath(self.file.name).suffix.lower()

    @property
    def kind(self):
        return KIND_BY_EXT.get(self.ext, self.ext.lstrip('.').upper() or 'File')

    @property
    def group(self):
        if self.ext in MODEL_EXTS:
            return '3D models'
        if self.ext == '.glb':
            return '3D preview'
        if self.ext in ('.xlsx', '.xls', '.csv'):
            return 'Schedules'
        if self.ext == '.pdf':
            return 'Drawings'
        return 'Other'

    @property
    def size(self):
        try:
            return self.file.size
        except (OSError, ValueError):
            return None


class DownloadLog(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True)
    deliverable = models.ForeignKey(Deliverable, on_delete=models.CASCADE, related_name='downloads')
    when = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ['-when']

    def __str__(self):
        return f'{self.user} downloaded {self.deliverable} at {self.when:%Y-%m-%d %H:%M}'
