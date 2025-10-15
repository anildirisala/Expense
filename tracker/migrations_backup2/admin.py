"""
Backup of admin.py that was accidentally placed in tracker/migrations.
Moved to migrations_backup2 to avoid Django migration loader errors.
"""

from .. import admin as original_admin


def info():
    return "backup of migrations/admin.py"
