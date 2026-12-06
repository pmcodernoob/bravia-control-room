import base64
import hashlib
import unittest
from pathlib import Path
from unittest.mock import Mock

import appearance


class AppearanceTests(unittest.TestCase):
    def test_input_and_action_errors_do_not_contact_tv(self):
        adb = Mock()
        for action, payload in [('no-such-action', {}), ('wallpaper', {'image': '//9='}), ('wallpaper', {'image': '%%'}), ('wallpaper', {})]:
            with self.subTest(action=action, payload=payload), self.assertRaises(ValueError):
                appearance.handle(action, payload, adb)
        adb.assert_not_called()

    def test_missing_launcher(self):
        adb = Mock(return_value='')
        with self.assertRaisesRegex(ValueError, 'installed'):
            appearance.handle('launcher-settings', {}, adb)
        adb.assert_called_once_with('shell', 'pm', 'path', appearance.PACKAGE)

    def test_opens_display_when_picker_is_unavailable(self):
        adb = Mock(side_effect=['Error: Activity not started, unable to resolve Intent', 'Status: ok'])
        result = appearance.handle('screensaver', {}, adb)
        self.assertIn('Display settings', result['message'])
        self.assertEqual(adb.call_args.args[-1], 'android.settings.DISPLAY_SETTINGS')

    def test_falls_back_when_adb_exits_with_error(self):
        adb = Mock(side_effect=[ValueError('Activity not supported'), 'Status: ok'])
        self.assertIn('Display settings', appearance.handle('screensaver', {}, adb)['message'])

    def test_failed_picker_and_fallback_surface_error(self):
        with self.assertRaisesRegex(ValueError, 'Ambient mode'):
            appearance.handle('screensaver', {}, Mock(side_effect=RuntimeError('Android rejected activity')))

    def test_upload_and_repeat_use_verified_photo_without_modifying_theme(self):
        picture = b'\xff\xd8\xffimage\xff\xd9'
        payload = {'image': base64.b64encode(picture).decode()}
        digest = hashlib.sha256(picture).hexdigest()
        transferred = []
        garbage_collected = []
        hashes = iter(['empty', digest, digest])
        writes = []

        def adb(*args, **kwargs):
            if args[:3] == ('shell', 'pm', 'path'):
                return 'package:/data/app/example/base.apk'
            if args[0] == 'push':
                transferred.append((Path(args[1]).read_bytes(), args[2]))
                return ''
            if args[1].startswith('content read'):
                return next(hashes) + '  -'
            if args[1].startswith('content write'):
                writes.append(args[1])
                return ''
            if args[:3] == ('shell', 'rm', '-f'):
                garbage_collected.append(args[3])
                return ''
            self.fail('Unexpected ADB call: ' + repr(args))

        result = appearance.handle('wallpaper', payload, adb)
        repeat = appearance.handle('wallpaper', payload, adb)
        self.assertEqual(result['filename'], 'Control-Room-' + digest[:12] + '.jpg')
        self.assertEqual(result, repeat)
        self.assertEqual(len(writes), 1)
        self.assertEqual(len(transferred), 1)
        self.assertEqual(transferred[0], (picture, garbage_collected[0]))

    def test_incomplete_write_is_reported_and_temp_file_is_removed(self):
        adb = Mock(side_effect=['package:/data/app/example.apk', '', '', 'Error while accessing provider', ''])
        with self.assertRaisesRegex(ValueError, 'verify'):
            appearance.handle('wallpaper', {'image': base64.b64encode(b'\xff\xd8\xffx\xff\xd9').decode()}, adb)
        self.assertEqual(adb.call_args.args[:3], ('shell', 'rm', '-f'))
