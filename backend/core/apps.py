import os
import sys

from django.apps import AppConfig


class CoreConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'core'

    def ready(self):
        # Only for the web server (not migrate, shell, ...). With runserver's auto-reload,
        # only the child process that actually serves requests (RUN_MAIN=true).
        is_runserver = 'runserver' in sys.argv
        is_gunicorn = 'gunicorn' in os.path.basename(sys.argv[0])
        if is_runserver and '--noreload' not in sys.argv and os.environ.get('RUN_MAIN') != 'true':
            return
        if is_runserver or is_gunicorn:
            from .services.llm_service import warm_up
            warm_up()
