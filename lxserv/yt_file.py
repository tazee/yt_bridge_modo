#python

'''

YT-Bridge for Modo

Copyright (C) 2026 Yoshiaki Tazaki All Rights Reserved

This program is free software: you can redistribute it and/or modify
it under the terms of the GNU General Public License as published by
the Free Software Foundation, either version 3 of the License, or
(at your option) any later version.

This program is distributed in the hope that it will be useful,
but WITHOUT ANY WARRANTY; without even the implied warranty of
MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
GNU General Public License for more details.

You should have received a copy of the GNU General Public License
along with this program.  If not, see <http://www.gnu.org/licenses/>.
'''

import json
import os
import pathlib
from pydoc import cli
import subprocess
import sys
import tempfile

use_msgpack = False
try:
    from ..python import msgpack
    use_msgpack = True
except ImportError:
    msgpack = None

# ---------- Clipboard helpers ----------
try:
    import pyperclip

    def clipboard_copy(text):
        pyperclip.copy(text)

    def clipboard_paste():
        return pyperclip.paste()
except Exception:
    def clipboard_copy(text):
        if sys.platform == 'darwin':
            p = subprocess.Popen(['pbcopy'], stdin=subprocess.PIPE)
            p.communicate(text.encode('utf-8'))
        elif sys.platform.startswith('linux'):
            p = subprocess.Popen(
                ['xclip', '-selection', 'clipboard'],
                stdin=subprocess.PIPE
            )
            p.communicate(text.encode('utf-8'))
        elif sys.platform.startswith('win'):
            cmd = [
                'powershell', '-NoProfile', '-Command',
                'Set-Clipboard -Value ([Text.Encoding]::Utf8.GetString('
                '[Text.Encoding]::Utf8.GetBytes($input))))'
            ]
            p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
            p.communicate(text.encode('utf-8'))
        else:
            raise RuntimeError('No clipboard method')

    def clipboard_paste():
        if sys.platform == 'darwin':
            return subprocess.check_output(['pbpaste']).decode('utf-8')
        elif sys.platform.startswith('linux'):
            return subprocess.check_output(
                ['xclip', '-selection', 'clipboard', '-o']
            ).decode('utf-8')
        elif sys.platform.startswith('win'):
            return subprocess.check_output(
                ['powershell', '-NoProfile', '-Command', 'Get-Clipboard']
            ).decode('utf-8')
        else:
            raise RuntimeError('No clipboard method')

# Return path for clipboard
def get_cpmf_tempfile_path(use_bin=False):
    temp_dir = tempfile.gettempdir()
    if use_bin:
        path = os.path.join(temp_dir, "cpmf_clipboard.bin")
    else:
        path = os.path.join(temp_dir, "cpmf_clipboard.json")
    return path


# Write all data to the tempfile with the given path
def write_tempfile(data, path, use_bin):
    """
    Write binary data to path if provided; otherwise create in OS tempdir
    and return path.
    """
    if path is None:
        path = get_cpmf_tempfile_path(use_bin=use_bin)
    suffixes = [s.lower() for s in pathlib.Path(path).suffixes]
    use_binary = '.bin' in suffixes and use_bin
    d = os.path.dirname(path)
    if d and not os.path.exists(d):
        try:
            os.makedirs(d, exist_ok=True)
        except Exception:
            pass
    if use_binary:
        with open(path, 'wb') as f:
            f.write(data)
    else:
        with open(path, 'w', encoding='utf-8') as f:
            f.write(data)
    return os.path.abspath(path)


# Read all data from the tempfile with the given path
def read_tempfile(path, use_bin):
    if path is None:
        path = get_cpmf_tempfile_path(use_bin=use_bin)
    suffixes = [s.lower() for s in pathlib.Path(path).suffixes]
    use_binary = '.bin' in suffixes and use_bin
    # try binary first
    if use_binary:
        if os.path.exists(path):
            with open(path, 'rb') as f:
                return f.read()
        else:
            return None
    # then json
    elif '.json' in suffixes:
        with open(path, 'r', encoding='utf-8') as f:
            return f.read()
    else:
        raise RuntimeError('Unsupported file format')


# Return true if clipboard tempfile is not exist
def is_empty(context):
    format = lx.eval("yt_bridge.settings format:?")
    use_bin = True if format == 'BINARY' else False
    use_tempfile = True
    # File
    if use_tempfile:
        try:
            path = get_cpmf_tempfile_path(use_bin=use_bin)
            if use_msgpack and not os.path.exists(path):
                path = get_cpmf_tempfile_path(use_bin=False)
            if os.path.exists(path):
                return False
            else:
                return True
        except Exception as e:
            print(f'Failed to write file: {e}')
            return True
    # Clipboard
    else:
        return False
        # text = clipboard_paste()
        # return text is None or text == ""


# Write raw data into tempfile
def write_raw_data(clip, raw_data, use_bin):
    use_tempfile = True
    # File
    if clip.filename:
        try:
            write_tempfile(raw_data, clip.filename, use_bin)
        except Exception as e:
            clip.error = f'Failed to write file: {e}'
            return False
    elif use_tempfile:
        try:
            path = get_cpmf_tempfile_path(use_bin=use_bin)
            clip.filename = path
            write_tempfile(raw_data, path, use_bin)
        except Exception as e:
            clip.error = f'Failed to write file: {e}'
            return False
    # Clipboard
    else:
        try:
            clipboard_copy(raw_data)
        except Exception as e:
            clip.error = f'Clipboard copy failed: {e}'
            # continue: maybe file write still possible
            return False
    return True

# Write scene to clipboard file
def write(clip, format='BINARY', filename=None):
    clip.error = None
    clip.filename = filename
    use_bin = True if format == 'BINARY' else False
    if clip.filename:
        suffixes = [s.lower() for s in pathlib.Path(clip.filename).suffixes]
        if '.bin' in suffixes:
            use_bin = True
        elif '.json' in suffixes:
            use_bin = False
    if use_bin:
        raw_data = msgpack.packb(clip.data)
    else:
        raw_data = json.dumps(clip.data, indent=4)
    # Export text to clipboard or tempfile
    success = write_raw_data(clip, raw_data, use_bin)
    return success


# Read raw data from tempfile
def read_raw_data(clip, use_bin):
    use_tempfile = True
    # File
    if clip.filename:
        try:
            return read_tempfile(clip.filename, use_bin)
        except Exception as e:
            clip.error = f'Failed to read file: {e}'
            return None
    elif use_tempfile:
        path = get_cpmf_tempfile_path(use_bin=use_bin)
        if use_bin and not os.path.exists(path):
            path = get_cpmf_tempfile_path(use_bin=False)
        if not path:
            clip.error = 'No file path specified for import'
            return None
        try:
            clip.filename = path
            return read_tempfile(path, use_bin)
        except Exception as e:
            clip.error = f'Failed to read file: {e}'
            return None
    # Clipboard
    else:
        try:
            return clipboard_paste()
        except Exception as e:
            clip.error = f'Failed to read clipboard: {e}'
            return None
    return None


# Read scene from clipboard file
def read(clip, format='BINARY', filename=None):
    clip.error = None
    use_bin = True if format == 'BINARY' else False
    clip.filename = filename
    if clip.filename:
        suffixes = [s.lower() for s in pathlib.Path(clip.filename).suffixes]
        if '.bin' in suffixes:
            use_bin = True
        elif '.json' in suffixes:
            use_bin = False
    raw_data = read_raw_data(clip, use_bin)
    if not raw_data:
        clip.error = 'No data to import'
        return False
    # parse
    try:
        if use_bin:
            clip.data = msgpack.unpackb(raw_data)
        else:
            clip.data = json.loads(raw_data)
    except Exception as e:
        clip.error = f'Invalid Data Format: {e}'
        return False

    data_type = clip.data.get('type')
    version = clip.data.get('version', '')
    cpmf_version = clip.data.get('cpmf_version', '')

    if data_type != 'CPMF':
        clip.error = 'Clipboard/file JSON is not CPMF format'
        return False

    if not (version.startswith('1.') or cpmf_version.startswith('1.')):
        clip.error = 'Clipboard/file JSON is not CPMF v1.x'
        return False

    return True
