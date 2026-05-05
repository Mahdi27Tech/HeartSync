# WSGI configuration for PythonAnywhere
# Place this file at: /var/www/yourusername_pythonanywhere_com_wsgi.py
# (PythonAnywhere creates this file — just replace its content)
#
# IMPORTANT: Replace /home/yourusername/dating_app with your actual path.

import sys
import os

# Add your project folder to the path
project_home = '/home/yourusername/dating_app'
if project_home not in sys.path:
    sys.path.insert(0, project_home)

os.environ['FLASK_ENV'] = 'production'

from app import app as application, db, socketio

# Create DB tables on first load
with application.app_context():
    db.create_all()
    os.makedirs(application.config['UPLOAD_FOLDER'], exist_ok=True)
