import os
from pathlib import Path
import shlex
import socket
import subprocess
import sys
import tempfile
import time
import unittest


SCRIPT = Path(__file__).with_name('with_server.py')


def free_port():
    with socket.socket() as sock:
        sock.bind(('127.0.0.1', 0))
        return sock.getsockname()[1]


def command_string(args):
    if os.name == 'nt':
        return subprocess.list2cmdline(args)
    return shlex.join(args)


class WithServerTest(unittest.TestCase):
    def test_stops_server_child_after_command_finishes(self):
        port = free_port()
        with tempfile.TemporaryDirectory() as directory:
            server_command = command_string([
                sys.executable,
                '-m',
                'http.server',
                str(port),
                '--bind',
                '127.0.0.1',
                '--directory',
                directory,
            ])
            result = subprocess.run(
                [
                    sys.executable,
                    str(SCRIPT),
                    '--server',
                    server_command,
                    '--port',
                    str(port),
                    '--',
                    sys.executable,
                    '-c',
                    'pass',
                ],
                capture_output=True,
                text=True,
                timeout=20,
                check=False,
            )

        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

        deadline = time.monotonic() + 3
        while time.monotonic() < deadline:
            try:
                with socket.create_connection(('127.0.0.1', port), timeout=0.1):
                    time.sleep(0.05)
            except OSError:
                break
        else:
            self.fail('server child still has its port open after with_server.py exits')


if __name__ == '__main__':
    unittest.main()
