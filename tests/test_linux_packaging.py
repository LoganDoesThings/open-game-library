import os
from pathlib import Path
import subprocess
import sys
import unittest


class LinuxPackageLaunchTests(unittest.TestCase):
    @unittest.skipUnless(sys.platform.startswith('linux'), 'Linux launch script')
    def test_system_crypto_preference_preserves_existing_preload(self):
        script = Path(__file__).resolve().parents[1] / 'packaging/linux-system-libraries.sh'
        candidates = [Path(p) for p in (
            '/usr/lib/x86_64-linux-gnu/libcrypto.so.3', '/lib/x86_64-linux-gnu/libcrypto.so.3',
            '/usr/lib64/libcrypto.so.3', '/lib64/libcrypto.so.3', '/usr/lib/libcrypto.so.3')]
        host_crypto = next((p for p in candidates if os.access(p, os.R_OK)), None)
        result = subprocess.run(
            ['/bin/sh', '-c', 'LD_PRELOAD=existing-marker; . "$1"; printf "%s" "$LD_PRELOAD"',
             'test', str(script)], check=True, capture_output=True, text=True,
            env={k: v for k, v in os.environ.items() if k != 'LD_PRELOAD'})
        expected = f'{host_crypto}:existing-marker' if host_crypto else 'existing-marker'
        self.assertEqual(result.stdout, expected)


if __name__ == '__main__':
    unittest.main()
