import json
import pathlib
import tempfile

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import TestCase, override_settings
from django.urls import reverse

from .models import Deliverable, DownloadLog, Issue, Project, ProjectAccess

User = get_user_model()


def make_build(root):
    """A minimal redback-cli style issue folder."""
    d = pathlib.Path(root) / 'PESP-X' / 'A'
    (d / 'public' / '3d').mkdir(parents=True)
    (d / 'restricted').mkdir()
    (d / 'models').mkdir()
    (d / 'issue.json').write_text(json.dumps({
        'project': {'code': 'PESP-X', 'name': 'Test roof', 'client': 'Acme'},
        'issue': {'id': 'A', 'date': '2026-12-20', 'note': 'first issue'}}))
    (d / 'public' / 'marking-plans.pdf').write_bytes(b'%PDF-pub')
    (d / 'public' / '3d-model.html').write_text('<html>viewer</html>')
    (d / 'public' / '3d' / 'roof.glb').write_bytes(b'glb')
    (d / 'restricted' / 'cutting-list.xlsx').write_bytes(b'xlsx-secret')
    (d / 'models' / 'roof.ifc').write_bytes(b'ifc')
    return d


class PortalTests(TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(self._tmp.cleanup)
        self.priv = pathlib.Path(self._tmp.name) / 'private'
        self.build = make_build(pathlib.Path(self._tmp.name) / 'build')
        self.override = override_settings(PORTAL_PRIVATE_ROOT=str(self.priv))
        self.override.enable()
        self.addCleanup(self.override.disable)
        call_command('import_issue', str(self.build), '--publish', verbosity=0)
        self.project = Project.objects.get(code='PESP-X')
        self.issue = Issue.objects.get(project=self.project, ref='A')
        self.client_user = User.objects.create_user('client', password='pw-test-123')
        self.other = User.objects.create_user('other', password='pw-test-123')
        self.staff = User.objects.create_user('staff', password='pw-test-123', is_staff=True)

    def dl(self, title):
        return self.issue.deliverables.get(title=title)

    def test_import_registers_downloads(self):
        titles = set(self.issue.deliverables.values_list('title', flat=True))
        self.assertEqual(titles, {'Marking plans', 'Cutting list', '3D model (web preview)', 'Roof'})
        self.assertTrue(self.dl('Cutting list').restricted)
        self.assertTrue(self.issue.has_viewer)
        self.assertTrue(self.issue.published)

    def test_login_required(self):
        for url in (reverse('portal:dashboard'), reverse('portal:project', args=['PESP-X']),
                    reverse('portal:download', args=[self.dl('Marking plans').pk]),
                    reverse('portal:viewer', args=[self.issue.pk])):
            r = self.client.get(url)
            self.assertEqual(r.status_code, 302, url)
            self.assertIn('/portal/login/', r['Location'])

    def test_user_without_access_gets_404(self):
        self.client.force_login(self.other)
        self.assertEqual(self.client.get(reverse('portal:project', args=['PESP-X'])).status_code, 404)
        self.assertEqual(self.client.get(reverse('portal:download', args=[self.dl('Marking plans').pk])).status_code, 404)
        self.assertEqual(self.client.get(reverse('portal:viewer', args=[self.issue.pk])).status_code, 404)
        self.assertNotContains(self.client.get(reverse('portal:dashboard')), 'Test roof')

    def test_client_downloads_public_not_restricted(self):
        ProjectAccess.objects.create(user=self.client_user, project=self.project)
        self.client.force_login(self.client_user)
        r = self.client.get(reverse('portal:download', args=[self.dl('Marking plans').pk]))
        self.assertEqual(r.status_code, 200)
        self.assertEqual(b''.join(r.streaming_content), b'%PDF-pub')
        self.assertIn('attachment', r['Content-Disposition'])
        self.assertEqual(self.client.get(reverse('portal:download', args=[self.dl('Cutting list').pk])).status_code, 404)
        self.assertNotContains(self.client.get(reverse('portal:project', args=['PESP-X'])), 'Cutting list')
        self.assertEqual(DownloadLog.objects.filter(user=self.client_user).count(), 1)

    def test_restricted_flag_unlocks_cutting_list(self):
        ProjectAccess.objects.create(user=self.client_user, project=self.project, can_view_restricted=True)
        self.client.force_login(self.client_user)
        r = self.client.get(reverse('portal:download', args=[self.dl('Cutting list').pk]))
        self.assertEqual(r.status_code, 200)
        self.assertEqual(b''.join(r.streaming_content), b'xlsx-secret')

    def test_unpublished_issue_hidden_from_client_but_not_staff(self):
        Issue.objects.filter(pk=self.issue.pk).update(published=False)
        ProjectAccess.objects.create(user=self.client_user, project=self.project, can_view_restricted=True)
        pk = self.dl('Marking plans').pk
        self.client.force_login(self.client_user)
        self.assertEqual(self.client.get(reverse('portal:download', args=[pk])).status_code, 404)
        self.assertEqual(self.client.get(reverse('portal:viewer', args=[self.issue.pk])).status_code, 404)
        self.client.force_login(self.staff)
        r = self.client.get(reverse('portal:download', args=[pk]))
        self.assertEqual(r.status_code, 200)
        r.close()

    def test_viewer_serves_page_and_blocks_traversal(self):
        ProjectAccess.objects.create(user=self.client_user, project=self.project)
        self.client.force_login(self.client_user)
        r = self.client.get(reverse('portal:viewer', args=[self.issue.pk]))
        self.assertEqual(r.status_code, 200)
        self.assertIn(b'viewer', b''.join(r.streaming_content))
        r2 = self.client.get(f'/portal/viewer/{self.issue.pk}/3d/roof.glb')
        self.assertEqual(r2.status_code, 200)
        r2.close()
        # restricted files are not reachable through the viewer route
        self.assertEqual(self.client.get(f'/portal/viewer/{self.issue.pk}/../restricted/cutting-list.xlsx').status_code, 404)
        self.assertEqual(self.client.get(f'/portal/viewer/{self.issue.pk}/%2e%2e/restricted/cutting-list.xlsx').status_code, 404)

    def test_login_form_works(self):
        r = self.client.post(reverse('portal:login'), {'username': 'client', 'password': 'pw-test-123'})
        self.assertEqual(r.status_code, 302)
        self.assertEqual(self.client.get(reverse('portal:dashboard')).status_code, 200)

    def test_reimport_is_idempotent(self):
        call_command('import_issue', str(self.build), verbosity=0)
        self.assertEqual(Issue.objects.count(), 1)
        self.assertEqual(self.issue.deliverables.count(), 4)
        self.assertTrue(Issue.objects.get(pk=self.issue.pk).published)


class SiteWiringTests(TestCase):
    def test_root_redirects_to_portal(self):
        r = self.client.get('/')
        self.assertEqual(r.status_code, 302)
        self.assertEqual(r['Location'], '/portal/')

    def test_missing_trailing_slash_redirects(self):
        for path in ('/portal', '/admin'):
            r = self.client.get(path)
            self.assertEqual(r.status_code, 301, path)
            self.assertEqual(r['Location'], path + '/')

    def test_login_post_requires_csrf_token(self):
        User.objects.create_user('someone', password='pw-test-123')
        strict = self.client_class(enforce_csrf_checks=True)
        r = strict.post(reverse('portal:login'), {'username': 'someone', 'password': 'pw-test-123'})
        self.assertEqual(r.status_code, 403)
        # with a token from the login page the same post succeeds
        token = strict.get(reverse('portal:login')).cookies['csrftoken'].value
        r = strict.post(reverse('portal:login'),
                        {'username': 'someone', 'password': 'pw-test-123', 'csrfmiddlewaretoken': token})
        self.assertEqual(r.status_code, 302)


class PreviewTests(TestCase):
    def setUp(self):
        import tempfile
        from django.test import override_settings
        self._tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self._ov = override_settings(PORTAL_PRIVATE_ROOT=self._tmp.name)
        self._ov.enable()
        self.addCleanup(self._ov.disable)
        self.addCleanup(self._tmp.cleanup)
        from django.core.files.base import ContentFile
        self.project = Project.objects.create(code='PRV', name='Preview test')
        self.issue = Issue.objects.create(project=self.project, ref='A', published=True)
        self.pdf = Deliverable(issue=self.issue, title='Plans')
        self.pdf.file.save('plans.pdf', ContentFile(b'%PDF-1.4 test'))
        self.xlsx = Deliverable(issue=self.issue, title='Schedule')
        self.xlsx.file.save('cut.xlsx', ContentFile(b'x'))
        self.restricted = Deliverable(issue=self.issue, title='Secret', restricted=True)
        self.restricted.file.save('secret.pdf', ContentFile(b'%PDF-1.4 secret'))
        self.client_user = User.objects.create_user('client', password='pw-test-123')
        ProjectAccess.objects.create(user=self.client_user, project=self.project)

    def test_requires_login(self):
        r = self.client.get(reverse('portal:preview_file', args=[self.pdf.pk]))
        self.assertEqual(r.status_code, 302)

    def test_inline_pdf_and_not_logged_as_download(self):
        self.client.force_login(self.client_user)
        page = self.client.get(reverse('portal:preview', args=[self.pdf.pk]))
        self.assertEqual(page.status_code, 200)
        r = self.client.get(reverse('portal:preview_file', args=[self.pdf.pk]))
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r['Content-Type'], 'application/pdf')
        self.assertTrue(r['Content-Disposition'].startswith('inline'))
        r.close()
        self.assertEqual(DownloadLog.objects.count(), 0)

    def test_non_pdf_and_restricted_are_404(self):
        self.client.force_login(self.client_user)
        self.assertEqual(self.client.get(reverse('portal:preview', args=[self.xlsx.pk])).status_code, 404)
        self.assertEqual(self.client.get(reverse('portal:preview_file', args=[self.restricted.pk])).status_code, 404)

    def test_other_users_get_404(self):
        stranger = User.objects.create_user('nobody', password='pw-test-123')
        self.client.force_login(stranger)
        self.assertEqual(self.client.get(reverse('portal:preview_file', args=[self.pdf.pk])).status_code, 404)

    def test_project_page_shows_preview_only_for_pdfs(self):
        self.client.force_login(self.client_user)
        html = self.client.get(reverse('portal:project', args=['PRV'])).content.decode()
        self.assertIn(reverse('portal:preview', args=[self.pdf.pk]), html)
        self.assertNotIn(reverse('portal:preview', args=[self.xlsx.pk]), html)
        self.assertNotIn(reverse('portal:preview', args=[self.restricted.pk]), html)


class PublishTests(TestCase):
    def setUp(self):
        self.project = Project.objects.create(code='PUB', name='Publish test')
        self.issue = Issue.objects.create(project=self.project, ref='A', published=False)
        self.url = reverse('portal:publish_issue', args=[self.issue.pk])
        self.boss = User.objects.create_superuser('boss', 'b@example.com', 'pw-test-123')
        self.client_user = User.objects.create_user('client', password='pw-test-123')
        ProjectAccess.objects.create(user=self.client_user, project=self.project)

    def test_superuser_publishes_and_unpublishes(self):
        self.client.force_login(self.boss)
        r = self.client.post(self.url, {'action': 'publish'})
        self.assertRedirects(r, reverse('portal:project', args=['PUB']))
        self.issue.refresh_from_db()
        self.assertTrue(self.issue.published)
        self.client.post(self.url, {'action': 'unpublish'})
        self.issue.refresh_from_db()
        self.assertFalse(self.issue.published)

    def test_missing_or_odd_action_never_publishes(self):
        self.client.force_login(self.boss)
        self.client.post(self.url, {})
        self.client.post(self.url, {'action': 'anything'})
        self.issue.refresh_from_db()
        self.assertFalse(self.issue.published)

    def test_client_cannot_publish(self):
        self.client.force_login(self.client_user)
        self.assertEqual(self.client.post(self.url, {'action': 'publish'}).status_code, 404)
        self.issue.refresh_from_db()
        self.assertFalse(self.issue.published)

    def test_staff_without_issue_permission_cannot_publish(self):
        staff = User.objects.create_user('staffer', password='pw-test-123', is_staff=True)
        self.client.force_login(staff)
        self.assertEqual(self.client.post(self.url, {'action': 'publish'}).status_code, 404)
        html = self.client.get(reverse('portal:project', args=['PUB'])).content.decode()
        self.assertNotIn(self.url, html)

    def test_anonymous_and_get_are_refused(self):
        self.assertEqual(self.client.post(self.url, {'action': 'publish'}).status_code, 302)
        self.client.force_login(self.boss)
        self.assertEqual(self.client.get(self.url).status_code, 405)
        self.issue.refresh_from_db()
        self.assertFalse(self.issue.published)

    def test_button_and_client_count_shown_to_publisher_only(self):
        self.client.force_login(self.boss)
        html = self.client.get(reverse('portal:project', args=['PUB'])).content.decode()
        self.assertIn(self.url, html)
        self.assertIn('Publish', html)
        self.assertIn('1 client user ', html)
        self.client.force_login(self.client_user)  # draft is hidden from clients entirely
        html = self.client.get(reverse('portal:project', args=['PUB'])).content.decode()
        self.assertNotIn(self.url, html)


class AccessManageTests(TestCase):
    def setUp(self):
        self.project = Project.objects.create(code='ACC', name='Access test')
        self.other = Project.objects.create(code='OTH', name='Other')
        self.issue = Issue.objects.create(project=self.project, ref='A', published=True)
        self.url = reverse('portal:project_access', args=['ACC'])
        self.boss = User.objects.create_superuser('boss', 'b@example.com', 'pw-test-123')
        self.fred = User.objects.create_user('fred', 'fred@example.com', 'pw-test-123')
        self.ann = User.objects.create_user('ann', password='pw-test-123')
        self.staffer = User.objects.create_user('staffer', password='pw-test-123', is_staff=True)
        self.client.force_login(self.boss)

    def row(self, user):
        return ProjectAccess.objects.filter(project=self.project, user=user).first()

    def test_add_user_with_and_without_restricted(self):
        r = self.client.post(self.url, {'action': 'add', 'user': self.fred.pk})
        self.assertRedirects(r, reverse('portal:project', args=['ACC']))
        self.assertFalse(self.row(self.fred).can_view_restricted)
        self.client.post(self.url, {'action': 'add', 'user': self.ann.pk, 'restricted': 'on'})
        self.assertTrue(self.row(self.ann).can_view_restricted)

    def test_adding_twice_updates_not_duplicates(self):
        self.client.post(self.url, {'action': 'add', 'user': self.fred.pk})
        self.client.post(self.url, {'action': 'add', 'user': self.fred.pk, 'restricted': 'on'})
        self.assertEqual(ProjectAccess.objects.filter(project=self.project, user=self.fred).count(), 1)
        self.assertTrue(self.row(self.fred).can_view_restricted)

    def test_toggle_restricted_and_remove(self):
        ProjectAccess.objects.create(project=self.project, user=self.fred)
        self.client.post(self.url, {'action': 'unrestrict', 'user': self.fred.pk})
        self.assertTrue(self.row(self.fred).can_view_restricted)
        self.client.post(self.url, {'action': 'restrict', 'user': self.fred.pk})
        self.assertFalse(self.row(self.fred).can_view_restricted)
        self.client.post(self.url, {'action': 'remove', 'user': self.fred.pk})
        self.assertIsNone(self.row(self.fred))

    def test_only_touches_this_project(self):
        ProjectAccess.objects.create(project=self.other, user=self.fred)
        self.client.post(self.url, {'action': 'remove', 'user': self.fred.pk})
        self.assertTrue(ProjectAccess.objects.filter(project=self.other, user=self.fred).exists())

    def test_bad_input_is_ignored(self):
        for data in ({'action': 'add', 'user': 'abc'}, {'action': 'add', 'user': '99999'}, {'action': 'add'},
                     {'action': 'add', 'user': self.staffer.pk}, {'action': 'bogus', 'user': self.fred.pk}):
            self.assertEqual(self.client.post(self.url, data).status_code, 302)
        self.assertEqual(ProjectAccess.objects.count(), 0)

    def test_inactive_user_cannot_be_added(self):
        self.fred.is_active = False
        self.fred.save()
        self.client.post(self.url, {'action': 'add', 'user': self.fred.pk})
        self.assertIsNone(self.row(self.fred))

    def test_clients_and_plain_staff_cannot_manage(self):
        ProjectAccess.objects.create(project=self.project, user=self.fred)
        for who in (self.fred, self.staffer):
            self.client.force_login(who)
            self.assertEqual(self.client.post(self.url, {'action': 'add', 'user': self.ann.pk}).status_code, 404)
            self.assertEqual(self.client.post(self.url, {'action': 'remove', 'user': self.fred.pk}).status_code, 404)
            html = self.client.get(reverse('portal:project', args=['ACC'])).content.decode()
            self.assertNotIn('Who can see this project', html)
            self.assertNotIn(self.url, html)
        self.assertIsNone(self.row(self.ann))
        self.assertIsNotNone(self.row(self.fred))

    def test_anonymous_and_get_refused(self):
        self.assertEqual(self.client.get(self.url).status_code, 405)
        self.client.logout()
        self.assertEqual(self.client.post(self.url, {'action': 'add', 'user': self.fred.pk}).status_code, 302)
        self.assertEqual(ProjectAccess.objects.count(), 0)

    def test_page_lists_access_and_addable_users(self):
        ProjectAccess.objects.create(project=self.project, user=self.fred, can_view_restricted=True)
        html = self.client.get(reverse('portal:project', args=['ACC'])).content.decode()
        self.assertIn('Who can see this project', html)
        self.assertIn('fred@example.com', html)
        self.assertIn('value="%d">ann' % self.ann.pk, html)       # ann is in the add list
        self.assertNotIn('value="%d">fred' % self.fred.pk, html)  # fred already has access
        self.assertNotIn('value="%d">staffer' % self.staffer.pk, html)
        self.assertIn(reverse('admin:auth_user_add'), html)

    def test_warns_when_published_but_nobody_has_access(self):
        html = self.client.get(reverse('portal:project', args=['ACC'])).content.decode()
        self.assertIn('no client has been given access', html)
        ProjectAccess.objects.create(project=self.project, user=self.fred)
        html = self.client.get(reverse('portal:project', args=['ACC'])).content.decode()
        self.assertNotIn('no client has been given access', html)

    def test_added_client_can_then_see_the_published_issue(self):
        self.client.post(self.url, {'action': 'add', 'user': self.fred.pk})
        self.client.force_login(self.fred)
        self.assertContains(self.client.get(reverse('portal:project', args=['ACC'])), 'Issue A')
