import os
import subprocess
import sys
import time

from django.core.management.base import BaseCommand, CommandError

from deployer import core


class _Log:
    """Writes to the deploy log file and the console, flushing each line so the admin page can tail it."""

    def __init__(self, path, stdout):
        self._f = open(path, 'w', encoding='utf-8')
        self._stdout = stdout

    def write(self, text):
        if text:
            self._f.write(text)
            self._f.flush()
            self._stdout.write(text.rstrip('\n'))

    def line(self, text=''):
        self.write(text + '\n')

    def close(self):
        self._f.close()


class Command(BaseCommand):
    help = ('Deploy: stop background tasks, git pull --ff-only each repo, pip install, migrate, collectstatic, '
            'start the background tasks, reload the web app. Normally started from /admin/deploy/.')

    def add_arguments(self, parser):
        parser.add_argument('--from-admin', action='store_true',
                            help='Internal: the admin page already holds the lock.')
        parser.add_argument('--skip-pip', action='store_true')
        parser.add_argument('--no-reload', action='store_true', help='Do not reload the web app at the end.')

    def handle(self, *args, **options):
        cfg = core.config()
        if not cfg['repos']:
            raise CommandError('No repos to pull: SC_DEPLOY["repos"] is not set and no git checkout was found.')
        if options['from_admin']:
            core.set_lock_pid(os.getpid())
        elif not core.acquire(os.getpid()):
            raise CommandError('Another deploy is running.')

        log = _Log(cfg['log'], self.stdout)
        tasks = core.AlwaysOn(cfg['always_on'], log.line, host=cfg['api_host'])
        ok = False
        try:
            log.line(f'Deploy started {time.strftime("%Y-%m-%d %H:%M:%S")}  (python: {core.python_exe()})')
            try:
                log.line('\n== stop background tasks')
                tasks.stop()
                for repo in cfg['repos']:
                    self._pull(repo, log)
                if not options['skip_pip']:
                    self._step(log, [core.python_exe(), '-m', 'pip', 'install', '--disable-pip-version-check', '-q',
                                              '-r', cfg['requirements']], '== pip install -r requirements.txt', core.project_dir())
                self._manage(log, 'migrate', '--noinput')
                self._manage(log, 'collectstatic', '--noinput')
            finally:
                # Whatever happened above, do not leave the workers stopped.
                if tasks.stopped:
                    log.line('\n== start background tasks')
                try:
                    tasks.start()
                except Exception as e:
                    log.line(f'WARNING: {e}')
            if options['no_reload']:
                log.line('\nSkipping web app reload (--no-reload).')
            else:
                self._reload(cfg, log)
            ok = True
        except Exception as e:
            log.line(f'ERROR: {e}')
        finally:
            log.line(f'FINISHED {"OK" if ok else "FAILED"} {time.strftime("%Y-%m-%d %H:%M:%S")}')
            log.close()
            core.release()
            if ok and not options['no_reload']:
                self._touch_wsgi(cfg)      # last, so the log is complete before the web app restarts
        if not ok:
            raise CommandError('Deploy failed; see the log.')

    # -- steps --

    def _run(self, log, cmd, cwd, env=None):
        proc = subprocess.Popen(cmd, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                                stdin=subprocess.DEVNULL, env=env)
        for line in proc.stdout:
            log.write(line)
        return proc.wait()

    def _pull(self, repo, log):
        log.line(f'\n== git pull --ff-only  {repo}')
        env = dict(os.environ, GIT_TERMINAL_PROMPT='0', GIT_ASKPASS='', SSH_ASKPASS='')

        def git(*a):
            return subprocess.run(['git', '-C', repo, *a], capture_output=True, text=True, env=env, timeout=180,
                                  stdin=subprocess.DEVNULL)
        before = git('rev-parse', '--short', 'HEAD').stdout.strip()
        result = git('pull', '--ff-only')
        log.write(result.stdout + result.stderr)
        if result.returncode != 0:
            raise RuntimeError(f'git pull failed in {repo} (local changes or diverged history? fix on the server)')
        after = git('rev-parse', '--short', 'HEAD').stdout.strip()
        log.line(f'{before} -> {after}' if before != after else f'unchanged at {after}')

    def _manage(self, log, *args):
        # Fresh interpreter, so these see the just-pulled code rather than the modules this process loaded.
        self._step(log, [core.python_exe(), os.path.join(core.project_dir(), 'manage.py'), *args],
                            f'== manage.py {" ".join(args)}', core.project_dir())

    def _step(self, log, cmd, title, cwd):
        log.line('\n' + title)
        code = self._run(log, cmd, cwd)
        if code != 0:
            raise RuntimeError(f'{title.lstrip("= ")} failed with exit code {code}')

    def _reload(self, cfg, log):
        log.line(f'\n== reload web app (touch {cfg["wsgi_file"]})')
        if not os.path.isfile(cfg['wsgi_file']):
            raise RuntimeError(f'wsgi file not found: {cfg["wsgi_file"]} - set SC_DEPLOY["wsgi_file"]')

    def _touch_wsgi(self, cfg):
        try:
            os.utime(cfg['wsgi_file'], None)
        except OSError:
            pass
