# Production database: PythonAnywhere Postgres (new database; the old MySQL data is left untouched).
# No password lives in this file: libpq reads it from ~/.pgpass on the server.
import os

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': os.environ.get('SC_DB_NAME', 'strangercollective'),
        'USER': os.environ.get('SC_DB_USER', 'super'),
        'HOST': os.environ.get('SC_DB_HOST', 'sephbin-4853.postgres.pythonanywhere-services.com'),
        'PORT': os.environ.get('SC_DB_PORT', '14853'),
        'OPTIONS': {'passfile': os.path.expanduser('~/.pgpass')},
    }
}
