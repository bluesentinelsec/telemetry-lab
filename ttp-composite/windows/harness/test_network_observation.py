"""The local echo waits a fixed interval before releasing the measured client."""
from contextlib import ExitStack
from pathlib import Path
import socket
import unittest
from unittest.mock import MagicMock, patch

import system_cases


class NetworkObservationTests(unittest.TestCase):
    def test_validated_challenge_precedes_fixed_wait_and_reply(self):
        nonce = "0123456789ab0123456789ab"
        listener = MagicMock()
        listener.__enter__.return_value = listener
        client = MagicMock()
        client.__enter__.return_value = client
        listener.accept.return_value = (client, ("127.0.0.1", 1234))
        actions = []
        stream = client.makefile.return_value.__enter__.return_value
        stream.read.side_effect = lambda n: actions.append(("read", n)) or nonce.encode()
        client.sendall.side_effect = lambda data: actions.append(("echo", data))
        client.recv.return_value = b""
        receipt = {}

        def execute(*args):
            receipt["stdout"] = nonce

        with ExitStack() as stack:
            stack.enter_context(patch.object(socket, "SO_EXCLUSIVEADDRUSE", 4, create=True))
            stack.enter_context(patch.object(socket, "socket", return_value=listener))
            stack.enter_context(patch.object(system_cases.secrets, "token_hex", return_value=nonce))
            stack.enter_context(patch.object(system_cases.time, "sleep", side_effect=lambda n: actions.append(("wait", n))))
            stack.enter_context(patch.object(system_cases.time, "monotonic", side_effect=[10, 13]))
            system_cases.check_system("uncommon_port", "active", Path("client.exe"), stack, Path("."), receipt, execute)
        self.assertEqual([("read", 24), ("wait", 3), ("echo", nonce.encode())], actions)
        self.assertEqual(3, receipt["listener_hold_seconds"])
