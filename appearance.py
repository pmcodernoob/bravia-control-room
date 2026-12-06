"""Local appearance controls for the stock CleanYourTV launcher."""

import base64
import binascii
import hashlib
import secrets
import tempfile
from pathlib import Path

PACKAGE = 'com.gathin.tvhome'
THEME_URI = 'content://' + PACKAGE + '.theme/wallpapers/'
MAX_BYTES = 8 * 1024 * 1024


def _launcher(adb):
    try:
        path = adb('shell', 'pm', 'path', PACKAGE)
    except (RuntimeError, ValueError) as error:
        if getattr(error, 'status', 502) != 502:
            raise
        path = ''
    if 'package:' not in path:
        raise ValueError('Wallpaper and launcher settings need the CleanYourTV launcher (com.gathin.tvhome) installed on this TV.')


def _open(adb, action, component=None):
    args = ['shell', 'am', 'start', '-W', '-a', action]
    if component:
        args += ['-n', component]
    try:
        output = adb(*args).lower()
    except (RuntimeError, ValueError) as error:
        if getattr(error, 'status', 502) != 502:
            raise
        return False
    return ('error' not in output and 'exception' not in output and 'unable to resolve' not in output
            and ('status: ok' in output or 'warning: activity not started' in output))


def _picture(encoded):
    if not isinstance(encoded, str) or len(encoded) > 4 * ((MAX_BYTES + 2) // 3):
        raise ValueError('Choose a smaller picture (up to 8 MB after conversion).')
    try:
        data = base64.b64decode(encoded, validate=True)
    except (ValueError, binascii.Error):
        raise ValueError('The picture could not be read. Select it again.') from None
    if len(data) > MAX_BYTES or not data.startswith(b'\xff\xd8\xff') or not data.endswith(b'\xff\xd9'):
        raise ValueError('The TV needs a JPEG picture. Select a JPEG, PNG or WebP in the dashboard.')
    return data


def _save(adb, data):
    digest = hashlib.sha256(data).hexdigest()
    name = 'Control-Room-' + digest[:12] + '.jpg'
    uri = THEME_URI + name
    check = 'content read --uri ' + uri + ' 2>/dev/null | toybox sha256sum'
    if adb('shell', check).split()[:1] == [digest]:
        return name
    # Only generated names enter a shell command. The original filename stays in the browser.
    stage = '/data/local/tmp/control-room-' + secrets.token_hex(12) + '.jpg'
    with tempfile.TemporaryDirectory() as tmp:
        src = Path(tmp) / 'picture.jpg'
        src.write_bytes(data)
        try:
            adb('push', str(src), stage, timeout=45)
            result = adb('shell', 'content write --uri ' + uri + ' < ' + stage).lower()
            if 'error' in result or 'exception' in result or adb('shell', check).split()[:1] != [digest]:
                raise ValueError('The launcher could not save and verify this wallpaper. Use Android TV 10 or newer with a CleanYourTV launcher that supports theme uploads.')
        finally:
            try:
                adb('shell', 'rm', '-f', stage)
            except (RuntimeError, ValueError):
                pass
    return name


def handle(action, payload, adb):
    """Handle one authenticated Mac request, using ADB bound to this request's TV."""
    if action == 'screensaver':
        if _open(adb, 'android.settings.DREAM_SETTINGS'):
            return {'ok': True, 'message': 'Screensaver settings are open on your TV.'}
        if _open(adb, 'android.settings.DISPLAY_SETTINGS'):
            return {'ok': True, 'message': 'Your TV opened Display settings. Look for Screensaver or Ambient mode.'}
        raise ValueError('This TV does not expose a screensaver shortcut. On the TV, look in Settings → Device Preferences or System → Ambient mode.')
    if action == 'launcher-settings':
        _launcher(adb)
        if _open(adb, PACKAGE + '.action.LAUNCHER_SETTINGS', PACKAGE + '/.MainActivity'):
            return {'ok': True, 'message': 'On your TV, select Wallpaper in Launcher settings.'}
        raise ValueError('Open Home and use the CleanYourTV Settings button to reach the wallpaper picker.')
    if action != 'wallpaper':
        raise ValueError('Unknown appearance action.')
    data = _picture(payload.get('image'))
    _launcher(adb)
    try:
        name = _save(adb, data)
    except RuntimeError as error:
        raise ValueError('The TV could not finish the wallpaper transfer. Check the connection and the CleanYourTV theme provider, then retry.') from error
    return {'ok': True, 'filename': name, 'message': 'Added to the TV. In Launcher settings → Wallpaper, select ' + name + '.'}
