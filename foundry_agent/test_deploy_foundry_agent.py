from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import Mock

from configure_search_citations import (
    _add_projection_metadata,
    _citation_document,
    _evidence_knowledge_source,
)
from deploy_foundry_agent import (
    _connection_name,
    _load_instructions,
    _knowledge_base_tool,
    _search_index_resource,
    _validate_fabric_iq_connection,
    _validate_search_connection,
)


class DeployFoundryAgentTests(unittest.TestCase):
    def test_load_instructions_removes_repository_header(self) -> None:
        with TemporaryDirectory() as directory:
            path = Path(directory) / "instructions.md"
            path.write_text("# Header\n\n---\n\nUse Fabric IQ.", encoding="utf-8")

            self.assertEqual(_load_instructions(path), "Use Fabric IQ.")

    def test_connection_name_accepts_case_insensitive_resource_id(self) -> None:
        connection_id = (
            "/subscriptions/sub/resourceGroups/rg/providers/provider/accounts/account/"
            "projects/project/Connections/HealthcareHLSAgent"
        )

        self.assertEqual(_connection_name(connection_id), "HealthcareHLSAgent")

    def test_fabric_iq_connection_requires_data_agent_endpoint(self) -> None:
        connection = SimpleNamespace(
            name="HealthcareHLSAgent",
            metadata={"type": "fabric_iq_preview"},
            target=(
                "https://api.fabric.microsoft.com/v1/mcp/workspaces/workspace-id/"
                "dataagents/data-agent-id/agent"
            ),
        )

        _validate_fabric_iq_connection(connection)

    def test_deprecated_fabric_connection_is_rejected(self) -> None:
        connection = SimpleNamespace(
            name="HealthcareHLSAgent",
            metadata={"type": "fabric_dataagent_preview"},
            target="-",
        )

        with self.assertRaisesRegex(ValueError, "not Fabric IQ"):
            _validate_fabric_iq_connection(connection)

    def test_direct_ontology_connection_is_rejected(self) -> None:
        connection = SimpleNamespace(
            name="HealthcareOntology",
            metadata={"type": "fabric_iq_preview"},
            target=(
                "https://api.fabric.microsoft.com/v1/mcp/dataPlane/workspaces/"
                "workspace-id/items/item-id/ontologyEndpoint"
            ),
        )

        with self.assertRaisesRegex(ValueError, "Data Agent endpoint"):
            _validate_fabric_iq_connection(connection)

    def test_search_connection_metadata_is_required(self) -> None:
        connection = SimpleNamespace(
            name="healthcare-search",
            metadata={"type": "azure_ai_search"},
        )

        _validate_search_connection(connection)

    def test_mapped_asset_does_not_include_direct_index_fields(self) -> None:
        project = Mock()
        connection = SimpleNamespace(name="search", id="connection-id")
        project.indexes.get.return_value = SimpleNamespace(
            connection_name="search",
            index_name="knowledge-index",
            field_mapping=SimpleNamespace(
                content_fields=["snippet"], url_field="doc_url", title_field="doc_url"
            ),
        )

        resource = _search_index_resource(
            project, connection, "knowledge-index", "mapped/versions/1"
        )

        self.assertEqual(resource, {"index_asset_id": "mapped/versions/1"})
        project.indexes.get.assert_called_once_with(name="mapped", version="1")

    def test_mapped_asset_rejects_wrong_index_or_connection(self) -> None:
        project = Mock()
        connection = SimpleNamespace(name="search", id="connection-id")
        for asset_connection, asset_index in [
            ("other-search", "knowledge-index"), ("search", "other-index")
        ]:
            with self.subTest(connection=asset_connection, index=asset_index):
                project.indexes.get.return_value = SimpleNamespace(
                    connection_name=asset_connection, index_name=asset_index
                )
                with self.assertRaisesRegex(ValueError, "does not match"):
                    _search_index_resource(
                        project, connection, "knowledge-index", "mapped/versions/1"
                    )

    def test_mapped_asset_requires_source_url_and_title(self) -> None:
        project = Mock()
        project.indexes.get.return_value = SimpleNamespace(
            connection_name="search",
            index_name="knowledge-index",
            field_mapping=SimpleNamespace(
                content_fields=["snippet"], url_field=None, title_field=None
            ),
        )
        with self.assertRaisesRegex(ValueError, "field mappings"):
            _search_index_resource(
                project, SimpleNamespace(name="search"), "knowledge-index",
                "mapped/versions/1",
            )

    def test_search_asset_id_requires_version(self) -> None:
        with self.assertRaisesRegex(ValueError, "/versions/"):
            _search_index_resource(Mock(), Mock(), "index", "mapped")

    def test_direct_search_resource_preserves_existing_behavior(self) -> None:
        self.assertEqual(
            _search_index_resource(Mock(), SimpleNamespace(id="connection-id"), "index", None),
            {"project_connection_id": "connection-id", "index_name": "index"},
        )

    def test_citation_merge_uses_actual_source_filename_and_keeps_document_key(self) -> None:
        document = {"uid": "record", "doc_url": "https://example.com/Files/Medication%20Review.md"}
        self.assertEqual(_citation_document(document, "uid"), {
            "@search.action": "merge", "uid": "record",
            "title": "Medication Review.md", "url": document["doc_url"],
        })

    def test_citation_merge_rejects_missing_or_invalid_source(self) -> None:
        for url in [None, "not-a-url", "file:///invented.md"]:
            with self.subTest(url=url):
                with self.assertRaisesRegex(ValueError, "source URL"):
                    _citation_document({"uid": "record", "doc_url": url}, "uid")

    def test_citation_projection_preserves_existing_mappings_and_is_idempotent(self) -> None:
        original = {"indexProjections": {"selectors": [{
            "targetIndexName": "index", "mappings": [{"name": "snippet", "source": "/document/pages/*"}],
        }]}}
        updated = _add_projection_metadata(original, "index")
        mappings = updated["indexProjections"]["selectors"][0]["mappings"]
        self.assertEqual(len(mappings), 3)
        self.assertEqual(mappings[0], {"name": "snippet", "source": "/document/pages/*"})
        self.assertEqual(len(original["indexProjections"]["selectors"][0]["mappings"]), 1)
        self.assertEqual(_add_projection_metadata(updated, "index"), updated)

    def test_citation_projection_rejects_conflicting_existing_metadata(self) -> None:
        original = {"indexProjections": {"selectors": [{
            "targetIndexName": "index",
            "mappings": [{"name": "url", "source": "/document/different_url"}],
        }]}}
        with self.assertRaisesRegex(ValueError, "not overwritten"):
            _add_projection_metadata(original, "index")

    def test_evidence_source_returns_passage_and_actual_source_metadata(self) -> None:
        source = _evidence_knowledge_source("index", "semantic", "uid")
        self.assertEqual(source["searchIndexParameters"]["sourceDataFields"], [
            {"name": "uid"}, {"name": "snippet"}, {"name": "title"},
            {"name": "url"}, {"name": "doc_url"},
        ])
        self.assertEqual(source["searchIndexParameters"]["searchIndexName"], "index")

    def test_knowledge_tool_uses_existing_connection_and_limits_tools(self) -> None:
        connection = SimpleNamespace(
            name="kb", id="connection-id", metadata={"type": "knowledgeBase_MCP"},
            target="https://search.example.com/knowledgebases/healthcare/mcp?api-version=preview",
        )
        tool = _knowledge_base_tool(connection)
        self.assertEqual(tool["project_connection_id"], "connection-id")
        self.assertEqual(tool["server_url"], connection.target)
        self.assertEqual(tool["allowed_tools"], {"tool_names": ["knowledge_base_retrieve"]})
        self.assertNotIn("headers", tool)

    def test_knowledge_tool_rejects_non_knowledge_base_endpoint(self) -> None:
        connection = SimpleNamespace(
            name="kb", metadata={"type": "knowledgeBase_MCP"},
            target="https://search.example.com/",
        )
        with self.assertRaisesRegex(ValueError, "not a knowledge-base"):
            _knowledge_base_tool(connection)


if __name__ == "__main__":
    unittest.main()
