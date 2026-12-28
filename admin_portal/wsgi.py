import os

from django.core.wsgi import get_wsgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "admin_portal.settings")
application = get_wsgi_application()

# Imported here because it needs the applications that the line above loads.
from admin_portal.operations.public_db import keep_connection

keep_connection()
