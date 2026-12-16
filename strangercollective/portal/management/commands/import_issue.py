"""Load a redback-cli portal build into the delivery portal.

    python manage.py import_issue <site>/<PROJECT>/<ISSUE>            # e.g. portal/site/PESP-PAV/A
    python manage.py import_issue <dir> --publish --client "BlueScope / Fielders"

<dir> is the folder written by the roof build (build.py): issue.json, public/, restricted/.
Every file ends up as a download for anyone with access to the project (there is no per-file restriction).
Extra model files for the client can sit in <dir>/models/ (ifc, dxf, 3dm, 3ds ...); they are added as downloads.
Re-running replaces the files and keeps the same issue (and its published flag).
"""
import datetime
import json
import pathlib
import shutil

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from portal.models import Deliverable, Issue, KIND_BY_EXT, Project

TITLES = {
    'marking-plans.pdf': 'Marking plans',
    'cutting-list.pdf': 'Cutting list',
    'cutting-list.xlsx': 'Cutting list',
}


def title_for(path):
    t = TITLES.get(path.name)
    if t:
        return t
    if path.suffix.lower() == '.glb':
        return '3D model (web preview)'
    return path.stem.replace('-', ' ').replace('_', ' ').strip().capitalize()


class Command(BaseCommand):
    help = 'Import a roof issue folder (issue.json + public/ + restricted/) into the client portal.'

    def add_arguments(self, parser):
        parser.add_argument('issue_dir')
        parser.add_argument('--publish', action='store_true', help='Make the issue visible to clients now')
        parser.add_argument('--client', default='', help='Client name (only used when the project is created)')

    def handle(self, issue_dir, publish, client, **opts):
        src = pathlib.Path(issue_dir).resolve()
        meta_file = src / 'issue.json'
        if not meta_file.is_file():
            raise CommandError(f'{meta_file} not found: point at a built issue folder')
        meta = json.loads(meta_file.read_text(encoding='utf-8'))
        proj, iss = meta['project'], meta['issue']

        project, _ = Project.objects.get_or_create(
            code=proj['code'], defaults={'name': proj.get('name', proj['code']),
                                         'client': client or proj.get('client', '')})
        try:
            date = datetime.date.fromisoformat(iss.get('date', ''))
        except ValueError:
            date = datetime.date.today()
        issue, created = Issue.objects.get_or_create(
            project=project, ref=str(iss['id']), defaults={'date': date, 'note': iss.get('note', '')})
        if publish:
            issue.published = True
            issue.save(update_fields=['published'])

        dest = pathlib.Path(settings.PORTAL_PRIVATE_ROOT) / project.code / issue.ref
        for folder in ('public', 'restricted'):
            if (src / folder).is_dir():
                target = dest / folder
                if target.exists():
                    shutil.rmtree(target)
                shutil.copytree(src / folder, target)
        models_dir = src / 'models'
        if models_dir.is_dir():
            (dest / 'public').mkdir(parents=True, exist_ok=True)
            for f in models_dir.iterdir():
                if f.is_file():
                    shutil.copy2(f, dest / 'public' / f.name)

        # register the downloadable files (top level of public/ and restricted/, plus any 3D preview glb)
        issue.deliverables.all().delete()
        n = 0
        for folder in ('public', 'restricted'):
            base = dest / folder
            if not base.is_dir():
                continue
            files = [p for p in base.iterdir() if p.is_file()] + [p for p in (base / '3d').glob('*.glb')]
            for p in sorted(files):
                if p.suffix.lower() not in KIND_BY_EXT:
                    continue
                rel = p.relative_to(dest.parent.parent).as_posix()
                Deliverable.objects.create(issue=issue, title=title_for(p), file=rel)
                n += 1
        state = 'created' if created else 'updated'
        self.stdout.write(self.style.SUCCESS(
            f'{issue} {state}: {n} downloads, viewer {"yes" if issue.has_viewer else "no"}, '
            f'{"published" if issue.published else "NOT published (use admin or --publish)"}'))
