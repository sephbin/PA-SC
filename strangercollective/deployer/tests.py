import os
import tempfile
import unittest
from unittest import mock

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase, override_settings
from django.urls import reverse

from deployer import core
from deployer.management.commands import deploy as deploy_cmd

User = get_user_model()


class TempDeployMixin:
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(self._tmp.cleanup)
        self.wsgi = os.path.join(self._tmp.name, 'site_wsgi.py')
        open(self.wsgi, 'w').close()
        os.utime(self.wsgi, (1, 1))
        self._ov = override_settings(SC_DEPLOY={
            'repos': [self._tmp.name], 'log': os.path.join(self._tmp.name, 'deploy.log'),
            'wsgi_file': self.wsgi, 'always_on': ['process_tasks'], 'requirements': 'r.txt'})
        self._ov.enable()
        self.addCleanup(self._ov.disable)


class AdminPageTests(TempDeployMixin, TestCase):
    def setUp(self):
        super().setUp()
        self.root = User.objects.create_superuser('root', 'r@example.com', 'pw-test-123')
        self.staff = User.objects.create_user('staffer', password='pw-test-123', is_staff=True)

    def test_anonymous_is_sent_to_admin_login(self):
        r = self.client.get('/admin/deploy/')
        self.assertEqual(r.status_code, 302)
        self.assertIn('/admin/login/', r['Location'])
        self.assertEqual(self.client.post('/admin/deploy/').status_code, 302)

    def test_staff_who_is_not_superuser_is_forbidden(self):
        self.client.force_login(self.staff)
        self.assertEqual(self.client.get('/admin/deploy/').status_code, 403)
        with mock.patch('subprocess.Popen') as popen:
            self.assertEqual(self.client.post('/admin/deploy/').status_code, 403)
        popen.assert_not_called()

    def test_superuser_sees_page(self):
        self.client.force_login(self.root)
        r = self.client.get('/admin/deploy/')
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, 'Deploy now')
        self.assertContains(r, 'process_tasks')

    def test_post_starts_one_detached_deploy_and_blocks_a_second(self):
        self.client.force_login(self.root)
        with mock.patch('subprocess.Popen') as popen:
            r1 = self.client.post('/admin/deploy/')
            r2 = self.client.post('/admin/deploy/')
        self.assertContains(r1, 'Deploy started.')
        self.assertContains(r2, 'already running')
        self.assertEqual(popen.call_count, 1)
        args = popen.call_args[0][0]
        self.assertEqual(args[-2:], ['deploy', '--from-admin'])
        self.assertTrue(core.is_running())

    def test_failed_spawn_releases_lock(self):
        self.client.force_login(self.root)
        with mock.patch('subprocess.Popen', side_effect=OSError('nope')):
            r = self.client.post('/admin/deploy/')
        self.assertContains(r, 'Could not start')
        self.assertFalse(core.is_running())

    def test_post_requires_csrf(self):
        strict = self.client_class(enforce_csrf_checks=True)
        strict.force_login(self.root)
        with mock.patch('subprocess.Popen') as popen:
            self.assertEqual(strict.post('/admin/deploy/').status_code, 403)
        popen.assert_not_called()

    def test_status_endpoint(self):
        self.client.force_login(self.root)
        with open(core.config()['log'], 'w') as f:
            f.write('Deploy started\nFINISHED OK now\n')
        d = self.client.get('/admin/deploy/?status=1').json()
        self.assertFalse(d['running'])
        self.assertIn('FINISHED OK', d['log'])

    @unittest.skipIf(os.name == 'nt', 'pid liveness is only checked on Linux')
    def test_lock_of_dead_process_is_ignored(self):
        core.set_lock_pid(2 ** 22 + 12345)       # no such process
        self.assertFalse(core.is_running())
        self.assertTrue(core.acquire(0))

    def test_old_lock_is_ignored(self):
        core.set_lock_pid(os.getpid())
        self.assertTrue(core.is_running())
        os.utime(core.lock_path(), (1, 1))
        self.assertFalse(core.is_running())


class FakeTasks:
    def __init__(self, events, fail_start=False):
        self.events, self.stopped, self.fail_start = events, [], fail_start

    def stop(self):
        self.events.append('stop-tasks')
        self.stopped = [1]

    def start(self):
        self.events.append('start-tasks')
        self.stopped = []
        if self.fail_start:
            raise RuntimeError('api down')


class DeployCommandTests(TempDeployMixin, TestCase):
    def run_deploy(self, fail_on=None, fail_start=False):
        events = []
        Cmd = deploy_cmd.Command
        def fake_step(cmd_self, log, cmd, title, cwd):
            events.append(title.lstrip('= '))
            if fail_on and fail_on in title:
                raise RuntimeError(f'{fail_on} failed')
        with mock.patch.object(core, 'AlwaysOn', lambda patterns, log, host: FakeTasks(events, fail_start)), \
             mock.patch.object(Cmd, '_pull', lambda s, repo, log: events.append('pull')), \
             mock.patch.object(Cmd, '_step', fake_step):
            try:
                call_command('deploy', '--skip-pip', stdout=open(os.devnull, 'w'))
                err = None
            except CommandError as e:
                err = e
        return events, err

    def test_happy_path_order_and_reload(self):
        events, err = self.run_deploy()
        self.assertIsNone(err)
        self.assertEqual(events, ['stop-tasks', 'pull', 'manage.py migrate --noinput',
                                  'manage.py collectstatic --noinput', 'start-tasks'])
        self.assertGreater(os.path.getmtime(self.wsgi), 1000)         # reloaded (touched)
        self.assertFalse(core.is_running())
        self.assertIn('FINISHED OK', core.read_log())

    def test_failure_restarts_tasks_and_does_not_reload(self):
        events, err = self.run_deploy(fail_on='migrate')
        self.assertIsNotNone(err)
        self.assertEqual(events[-1], 'start-tasks')
        self.assertNotIn('manage.py collectstatic --noinput', events)
        self.assertEqual(os.path.getmtime(self.wsgi), 1)              # untouched
        self.assertFalse(core.is_running())
        self.assertIn('FINISHED FAILED', core.read_log())

    def test_task_restart_failure_is_logged_not_fatal(self):
        events, err = self.run_deploy(fail_start=True)
        self.assertIsNone(err)
        self.assertIn('WARNING: api down', core.read_log())

    def test_refuses_when_another_deploy_holds_the_lock(self):
        self.assertTrue(core.acquire(os.getpid()))
        with self.assertRaises(CommandError):
            call_command('deploy', stdout=open(os.devnull, 'w'))


class FakeResponse:
    def __init__(self, data, status=200):
        self._d, self.status_code, self.text = data, status, str(data)

    def json(self):
        return self._d


class FakeHttp:
    def __init__(self, tasks):
        self.tasks, self.calls = tasks, []

    def request(self, method, url, **kw):
        self.calls.append((method, url.split('/always_on/')[1], kw.get('json')))
        if method == 'GET' and url.endswith('/always_on/'):
            return FakeResponse(self.tasks)
        if method == 'GET':
            return FakeResponse({'state': 'stopped'})
        return FakeResponse({})


class AlwaysOnTests(TestCase):
    def setUp(self):
        p = mock.patch.object(core, '_api_token', return_value='tok')
        p.start()
        self.addCleanup(p.stop)

    def test_nothing_configured_is_a_noop(self):
        logs = []
        http = FakeHttp([])
        t = core.AlwaysOn([], logs.append, requests_module=http)
        t.stop(); t.start()
        self.assertEqual(http.calls, [])
        self.assertIn('nothing to stop', logs[0])

    def test_stops_matching_enabled_tasks_and_restarts_only_those(self):
        http = FakeHttp([
            {'id': 1, 'command': 'python manage.py process_tasks', 'enabled': True},
            {'id': 2, 'command': 'python manage.py process_tasks --x', 'enabled': False},   # user had it off
            {'id': 3, 'command': 'python other.py', 'enabled': True},
        ])
        t = core.AlwaysOn(['process_tasks'], lambda m: None, requests_module=http)
        t.stop(); t.start()
        patches = [(m, p, j) for m, p, j in http.calls if m == 'PATCH']
        self.assertEqual(patches, [('PATCH', '1/', {'enabled': False}), ('PATCH', '1/', {'enabled': True})])

    def test_missing_token_is_an_error(self):
        with mock.patch.object(core, '_api_token', return_value=None):
            with self.assertRaises(RuntimeError):
                core.AlwaysOn(['x'], lambda m: None, requests_module=FakeHttp([])).stop()
