"""For hosting (PythonAnywhere, a VPS with gunicorn, and so on): point the host at this file's `application`."""
from app import app as application  # noqa: F401
