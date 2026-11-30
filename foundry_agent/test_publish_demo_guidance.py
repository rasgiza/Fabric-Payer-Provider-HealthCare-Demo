from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import Mock

from azure.core import MatchConditions
from azure.core.exceptions import ResourceNotFoundError

from publish_demo_guidance import publish_file


class PublishDemoGuidanceTests(unittest.TestCase):
    def client(self, old: bytes) -> Mock:
        client = Mock(path_name="lakehouse/Files/healthcare_knowledge/document.md")
        client.get_file_properties.return_value = SimpleNamespace(etag="original-etag")
        client.download_file.return_value.readall.side_effect = [old, b"revised"]
        return client

    def test_validation_and_unchanged_sources_do_not_write(self) -> None:
        for old, apply in [(b"old", False), (b"revised", True)]:
            with self.subTest(old=old, apply=apply), TemporaryDirectory() as directory:
                client = self.client(old)
                publish_file(client, b"revised", Path(directory), apply=apply)
                client.upload_data.assert_not_called()
                self.assertEqual(list(Path(directory).iterdir()), [])

    def test_update_backs_up_and_uses_etag_then_verifies_bytes(self) -> None:
        with TemporaryDirectory() as directory:
            client = self.client(b"original")
            publish_file(client, b"revised", Path(directory), apply=True)
            backup, = Path(directory).iterdir()
            self.assertEqual(backup.read_bytes(), b"original")
            kwargs = client.upload_data.call_args.kwargs
            self.assertEqual(kwargs["etag"], "original-etag")
            self.assertEqual(kwargs["match_condition"], MatchConditions.IfNotModified)

    def test_new_source_never_overwrites_existing_file(self) -> None:
        with TemporaryDirectory() as directory:
            client = self.client(b"unused")
            client.get_file_properties.side_effect = ResourceNotFoundError("missing")
            client.download_file.return_value.readall.side_effect = [b"revised"]
            publish_file(client, b"revised", Path(directory), apply=True)
            kwargs = client.upload_data.call_args.kwargs
            self.assertNotIn("etag", kwargs)
            self.assertEqual(kwargs["match_condition"], MatchConditions.IfMissing)

    def test_failed_readback_is_reported(self) -> None:
        with TemporaryDirectory() as directory:
            client = self.client(b"original")
            client.download_file.return_value.readall.side_effect = [b"original", b"wrong"]
            with self.assertRaisesRegex(RuntimeError, "readback differs"):
                publish_file(client, b"revised", Path(directory), apply=True)


if __name__ == "__main__":
    unittest.main()
