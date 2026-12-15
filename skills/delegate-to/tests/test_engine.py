import io
import json
import os
from pathlib import Path
import sys
import tempfile
from unittest import TestCase
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import engine


class EngineTests(TestCase):
    def test_final_stdout_arrives_after_select_timeout(self):
        for tail in (b"", b"\n   "):
            with self.subTest(tail=tail), tempfile.TemporaryDirectory() as temporary:
                directory = Path(temporary)
                assignment = {"mode": "question", "target": "neon", "brief": "fixture",
                              "request_limit": None, "deadline": None}
                (directory / "assignment.json").write_text(json.dumps(assignment))
                read_fd, write_fd = os.pipe()
                relay = Mock(port=1, token="fixture", requests=1, receipts=[{}], failure=None)
                relay.__enter__ = Mock(return_value=relay)
                relay.__exit__ = Mock(return_value=False)
                worker = Mock(stdin=io.BytesIO(), stdout=os.fdopen(read_fd, "rb"))
                worker.wait.return_value = 0

                def exit_after_timeout():
                    # The selector timed out just before the worker wrote and exited.
                    event = {"type": "text", "part": {"text": "last event"}}
                    os.write(write_fd, json.dumps(event).encode() + tail)
                    os.close(write_fd)
                    worker.poll.side_effect = None
                    return 0

                worker.poll.side_effect = exit_after_timeout
                worker.poll.return_value = 0
                with patch.object(engine.subprocess, "Popen", return_value=worker):
                    self.assertEqual(engine.execute(directory, relay_type=lambda *a, **kw: relay), 0)
                self.assertEqual(engine.read_json(directory / "progress.json")["answer"], "last event\n")
