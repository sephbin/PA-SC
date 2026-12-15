#!/bin/bash
# Deploy on PythonAnywhere: run from a Bash console with `bash ~/PA-SC/strangercollective/auto.sh`
set -e
source ~/.virtualenvs/sc/bin/activate
cd ~/PA-SC
git pull --ff-only
cd strangercollective
pip install -r requirements.txt
python manage.py migrate --noinput
python manage.py collectstatic --noinput
touch /var/www/www_strangercollective_com_wsgi.py
