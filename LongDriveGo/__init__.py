import os
from pathlib import Path

# Ensure user-local PostgreSQL binaries (libpq.dll) are discoverable on Windows
# when running inside environments where User PATH has not refreshed yet.
if os.name == 'nt':
    local_app_data = os.environ.get('LOCALAPPDATA')
    if local_app_data:
        pg_bin = Path(local_app_data) / 'PostgreSQL' / 'pgsql' / 'bin'
        if pg_bin.is_dir():
            pg_bin_str = str(pg_bin)
            if pg_bin_str not in os.environ.get('PATH', ''):
                os.environ['PATH'] = f'{pg_bin_str}{os.pathsep}{os.environ.get("PATH", "")}'
            if hasattr(os, 'add_dll_directory'):
                os.add_dll_directory(pg_bin_str)
