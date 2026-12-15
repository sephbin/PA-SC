"""
Deploy plumbing shared by the admin page (/admin/deploy/) and the `deploy` management command.

The admin page cannot deploy inline: the last step reloads the web app the page is served from. So the page only
starts a detached `manage.py deploy --from-admin` process, which writes progress to a log file the page tails.

Steps (in this order):
    1. stop background tasks      (PythonAnywhere always-on tasks, via the API; none by default)
    2. git pull --ff-only         each repo
    3. pip install -r requirements.txt
    4. migrate
    5. collectstatic
    6. start the background tasks again (always, even if an earlier step failed)
    7. reload the web app         (only if everything above succeeded)

Settings (all optional):
    SC_DEPLOY = {
        'repos':        [],      # git checkouts to pull, in order; default: the git root of this project
        'requirements': None,    # default: <project>/requirements.txt
        'wsgi_file':    '/var/www/www_strangercollective_com_wsgi.py',   # touched to reload the web app
        'always_on':    [],      # substrings of the command of the always-on tasks to stop/start, e.g. ['process_tasks']
        'api_host':     'www.pythonanywhere.com',   # 'eu.pythonanywhere.com' for EU accounts
        'log':          None,    # default: ~/deploy.log (outside the repo and the web root)
        'stale_after':  1800,    # seconds before a lock whose process vanished is ignored
    }
The PythonAnywhere API token for the always-on step is read from $PA_API_TOKEN or the file ~/.pa_api_token.
"""
import getpass
import os
import subprocess
import sys
import time

from django.conf import settings

_DEFAULTS = {
    'repos': [],
    'requirements': None,
    'wsgi_file': '/var/www/www_strangercollective_com_wsgi.py',
    'always_on': [],
    'api_host': 'www.pythonanywhere.com',
    'log': None,
    'stale_after': 1800,
}


def config():
    cfg = dict(_DEFAULTS)
    cfg.update(getattr(settings, 'SC_DEPLOY', {}) or {})
    if not cfg['repos']:
        root = git_root(project_dir())
        cfg['repos'] = [root] if root else []
    if not cfg['requirements']:
        cfg['requirements'] = os.path.join(project_dir(), 'requirements.txt')
    if not cfg['log']:
        cfg['log'] = os.path.join(os.path.dirname(settings.REPOSITORY_ROOT), 'deploy.log')
    return cfg


def project_dir():
    """The folder holding manage.py."""
    return os.path.abspath(str(settings.BASE_DIR))


def python_exe():
    """The interpreter of the project's virtualenv. Under uwsgi sys.executable is the uwsgi binary, so use sys.prefix."""
    sub = os.path.join('Scripts', 'python.exe') if os.name == 'nt' else os.path.join('bin', 'python')
    cand = os.path.join(sys.prefix, sub)
    return cand if os.path.isfile(cand) else sys.executable


def git_root(path):
    try:
        r = subprocess.run(['git', '-C', path, 'rev-parse', '--show-toplevel'], capture_output=True, text=True, timeout=10)
        return os.path.normpath(r.stdout.strip()) if r.returncode == 0 and r.stdout.strip() else None
    except Exception:
        return None


# ---- lock: one deploy at a time -------------------------------------------------------------------------------

def lock_path():
    return config()['log'] + '.lock'


def _read_lock():
    try:
        with open(lock_path()) as f:
            pid = int((f.read().strip() or '0').split()[0])
        return pid, os.path.getmtime(lock_path())
    except (OSError, ValueError):
        return None, None


def _pid_alive(pid):
    if os.name == 'nt':
        return True      # os.kill(pid, 0) sends Ctrl+C on Windows; the deploy only runs on the Linux server, so use lock age
    try:
        os.kill(pid, 0)
        return True
    except ProcessLookupError:
        return False
    except (PermissionError, OSError):
        return True


def is_running():
    """True while a deploy holds the lock. pid 0 means "just started, child not up yet" (good for 60 s)."""
    pid, mtime = _read_lock()
    if mtime is None:
        return False
    age = time.time() - mtime
    if pid == 0:
        return age < 60
    return age < config()['stale_after'] and _pid_alive(pid)


def acquire(pid=0):
    """Creates the lock atomically; returns False if a deploy is already running."""
    if is_running():
        return False
    try:
        os.remove(lock_path())          # stale leftover
    except OSError:
        pass
    try:
        fd = os.open(lock_path(), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    except FileExistsError:
        return False
    with os.fdopen(fd, 'w') as f:
        f.write(str(pid))
    return True


def set_lock_pid(pid):
    with open(lock_path(), 'w') as f:
        f.write(str(pid))


def release():
    try:
        os.remove(lock_path())
    except OSError:
        pass


# ---- log ------------------------------------------------------------------------------------------------------

def console_path():
    return config()['log'] + '.console.txt'


def read_log(max_chars=30000):
    return _read(config()['log'], max_chars)


def read_console(max_chars=8000):
    return _read(console_path(), max_chars)


def _read(path, max_chars):
    try:
        with open(path, 'r', encoding='utf-8', errors='replace') as f:
            return f.read()[-max_chars:]
    except FileNotFoundError:
        return ''
    except OSError as e:
        return f'(cannot read {path}: {e})'


# ---- start ----------------------------------------------------------------------------------------------------

def trigger():
    """Starts a detached deploy process. Returns (ok, message)."""
    if not acquire(0):
        return False, 'A deploy is already running.'
    try:
        os.makedirs(os.path.dirname(config()['log']) or '.', exist_ok=True)
        console = open(console_path(), 'w')
        kwargs = {'start_new_session': True} if os.name != 'nt' else {}
        subprocess.Popen([python_exe(), os.path.join(project_dir(), 'manage.py'), 'deploy', '--from-admin'],
                         cwd=project_dir(), stdin=subprocess.DEVNULL, stdout=console, stderr=subprocess.STDOUT, **kwargs)
        console.close()
    except Exception as e:
        release()
        return False, f'Could not start the deploy: {e}'
    return True, 'Deploy started.'


# ---- PythonAnywhere always-on tasks ---------------------------------------------------------------------------

def _api_token():
    token = os.environ.get('PA_API_TOKEN')
    if token:
        return token.strip()
    try:
        with open(os.path.expanduser('~/.pa_api_token')) as f:
            return f.read().strip()
    except OSError:
        return None


class AlwaysOn:
    """Stops matching always-on tasks and later re-enables the ones that were enabled before."""

    def __init__(self, patterns, log, host='www.pythonanywhere.com', requests_module=None):
        self.patterns, self.log, self.host = patterns, log, host
        self.stopped = []          # task dicts we disabled
        if requests_module is None:
            import requests as requests_module
        self.http = requests_module

    def _url(self, suffix=''):
        return f'https://{self.host}/api/v0/user/{getpass.getuser()}/always_on/{suffix}'

    def _call(self, method, url, **kw):
        r = self.http.request(method, url, headers={'Authorization': f'Token {_api_token()}'}, timeout=30, **kw)
        if r.status_code >= 300:
            raise RuntimeError(f'PythonAnywhere API {method} {url} -> {r.status_code} {r.text[:200]}')
        return r

    def stop(self):
        if not self.patterns:
            self.log('No background tasks configured (SC_DEPLOY["always_on"] is empty) - nothing to stop.')
            return
        if not _api_token():
            raise RuntimeError('Background tasks are configured but there is no PythonAnywhere API token '
                               '(set $PA_API_TOKEN or put it in ~/.pa_api_token).')
        tasks = self._call('GET', self._url()).json()
        matching = [t for t in tasks if any(p in (t.get('command') or '') for p in self.patterns)]
        if not matching:
            self.log('No always-on task matches ' + ', '.join(self.patterns) + ' - nothing to stop.')
        for t in matching:
            if not t.get('enabled', True):
                self.log(f"always-on task {t['id']} ({t.get('command')}) is already disabled; leaving it off.")
                continue
            self.log(f"stopping always-on task {t['id']}: {t.get('command')}")
            self._call('PATCH', self._url(f"{t['id']}/"), json={'enabled': False})
            self.stopped.append(t)
        self._wait_stopped()

    def _wait_stopped(self, seconds=45):
        deadline = time.time() + seconds
        while self.stopped and time.time() < deadline:
            states = [self._call('GET', self._url(f"{t['id']}/")).json().get('state') for t in self.stopped]
            if all(s not in ('running', 'starting') for s in states):
                return
            time.sleep(2)

    def start(self):
        failures = []
        for t in self.stopped:
            self.log(f"starting always-on task {t['id']}: {t.get('command')}")
            try:
                self._call('PATCH', self._url(f"{t['id']}/"), json={'enabled': True})
            except Exception as e:
                failures.append(f"task {t['id']}: {e}")
        self.stopped = []
        if failures:
            raise RuntimeError('Could not restart: ' + '; '.join(failures))
