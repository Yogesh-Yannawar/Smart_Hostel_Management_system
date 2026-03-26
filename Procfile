web: gunicorn srtmu_project.wsgi --workers 2 --bind 0.0.0.0:$PORT --timeout 120
release: python manage.py migrate --noinput && python manage.py collectstatic --noinput && python manage.py ensure_superuser
