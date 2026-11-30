import copy
import base64
import json
from pathlib import Path
import unittest
from unittest.mock import Mock, patch

from demo_followup_workflow import configure_workflow_parts, load_cases, load_demo_table, validate_cases


class DemoFollowupWorkflowTests(unittest.TestCase):
    def setUp(self) -> None:
        self.path = Path(__file__).with_name("demo_followup_cases.json")
        self.cases = load_cases(self.path)

    def payload(self) -> dict:
        return {"schema_version": "1.0", "synthetic": True, "cases": copy.deepcopy(self.cases)}

    def test_closure_without_reviewer_evidence_is_rejected(self) -> None:
        payload = self.payload()
        payload["cases"][1]["closure_evidence"] = None
        with self.assertRaisesRegex(ValueError, "missing evidence"):
            validate_cases(payload)

    def test_unaccepted_owner_and_undocumented_barriers_are_rejected(self) -> None:
        for field, value in [
            ("owner_role", "Unverified prescriber"),
            ("patient_reported_barriers", ["Assumed cost barrier"]),
        ]:
            with self.subTest(field=field):
                payload = self.payload()
                payload["cases"][0][field] = value
                with self.assertRaises(ValueError):
                    validate_cases(payload)

    def test_out_of_order_or_unzoned_timestamps_are_rejected(self) -> None:
        for value in ["2026-11-20T16:00:00Z", "2026-11-22T16:00:00"]:
            with self.subTest(value=value):
                payload = self.payload()
                payload["cases"][1]["closed_at"] = value
                with self.assertRaises(ValueError):
                    validate_cases(payload)

    def test_real_origin_and_duplicate_cases_are_rejected(self) -> None:
        for mutation in ("origin", "duplicate"):
            with self.subTest(mutation=mutation):
                payload = self.payload()
                if mutation == "origin":
                    payload["cases"][0]["record_origin"] = "ehr"
                else:
                    payload["cases"][1]["case_id"] = payload["cases"][0]["case_id"]
                with self.assertRaises(ValueError):
                    validate_cases(payload)

    def test_existing_table_is_not_overwritten(self) -> None:
        spark = Mock()
        spark.catalog.tableExists.return_value = True
        with self.assertRaisesRegex(ValueError, "not overwritten"):
            load_demo_table(spark, self.path)
        spark.createDataFrame.assert_not_called()

    def test_explicit_schema_preserves_unknowns_and_synthetic_origin(self) -> None:
        spark = Mock()
        spark.catalog.tableExists.return_value = False
        load_demo_table(spark, self.path)
        rows = spark.createDataFrame.call_args.args[0]
        schema = spark.createDataFrame.call_args.kwargs["schema"]
        self.assertIsNone(rows[0]["patient_reported_barriers"])
        self.assertIsNone(rows[0]["owner_role"])
        self.assertIn("current_medications_verified BOOLEAN", schema)
        self.assertEqual(rows[1]["record_origin"], "synthetic_demo_extension")
        spark.createDataFrame.return_value.write.format.return_value.mode.assert_called_once_with(
            "errorifexists"
        )

    def launcher_cell(self) -> str:
        notebook = json.loads(
            (self.path.parent.parent / "Healthcare_Launcher.ipynb").read_text(encoding="utf-8")
        )
        return "".join(next(cell["source"] for cell in notebook["cells"] if cell["id"] == "demo-followup"))

    def test_disabled_launcher_step_does_not_access_spark_or_fabric(self) -> None:
        with patch("requests.get") as get:
            exec(self.launcher_cell(), {"DEPLOY_DEMO_FOLLOWUP": False})
        get.assert_not_called()

    def test_launcher_writes_and_verifies_only_target_gold_path(self) -> None:
        for schema_enabled in (False, True):
            with self.subTest(schema_enabled=schema_enabled):
                spark = Mock()
                notebookutils = Mock()
                notebookutils.fs.exists.side_effect = [schema_enabled, True, False]
                rows = [
                    {**case, "patient_reported_barriers": json.dumps(case["patient_reported_barriers"])
                     if case["patient_reported_barriers"] is not None else None}
                    for case in self.cases
                ]
                spark.read.format.return_value.load.return_value.collect.return_value = [
                    Mock(asDict=Mock(return_value=row)) for row in rows
                ]
                response = Mock()
                response.json.return_value = {
                    "value": [{"id": "new-gold", "displayName": "lh_gold_curated"}]
                }
                context = {
                    "DEPLOY_DEMO_FOLLOWUP": True,
                    "ws_dir": str(self.path.parent.parent / "workspace"),
                    "workspace_id": "new-workspace",
                    "notebookutils": notebookutils,
                    "spark": spark,
                }
                with patch("requests.get", return_value=response):
                    exec(self.launcher_cell(), context)
                target = "abfss://new-workspace@onelake.dfs.fabric.microsoft.com/new-gold/Tables/"
                target += "dbo/" if schema_enabled else ""
                target += "demo_medication_followup"
                spark.createDataFrame.return_value.write.format.return_value.mode.return_value.save.assert_called_once_with(target)
                spark.catalog.tableExists.assert_not_called()
                spark.read.format.return_value.load.assert_called_once_with(target)

    def test_launcher_refuses_existing_table_before_writing(self) -> None:
        context = {
            "DEPLOY_DEMO_FOLLOWUP": True,
            "ws_dir": str(self.path.parent.parent / "workspace"),
            "workspace_id": "new-workspace",
            "notebookutils": Mock(),
            "spark": Mock(),
        }
        context["notebookutils"].fs.exists.side_effect = [False, True, True]
        response = Mock()
        response.json.return_value = {"value": [{"id": "new-gold", "displayName": "lh_gold_curated"}]}
        with patch("requests.get", return_value=response):
            with self.assertRaisesRegex(RuntimeError, "not be overwritten"):
                exec(self.launcher_cell(), context)
        context["spark"].createDataFrame.assert_not_called()

    def test_workflow_selection_preserves_core_sources_in_both_stages(self) -> None:
        root = self.path.parent.parent / "workspace" / "HealthcareHLSAgent.DataAgent"
        parts = [
            {
                "path": path.relative_to(root).as_posix(),
                "payloadType": "InlineBase64",
                "payload": base64.b64encode(path.read_bytes()).decode("ascii"),
            }
            for path in root.rglob("*.json")
            if path.name in ("datasource.json", "stage_config.json")
        ]
        original = copy.deepcopy(parts)
        configured = configure_workflow_parts(parts)
        self.assertEqual(parts, original)
        selected = 0
        for old, new in zip(original, configured):
            content = json.loads(base64.b64decode(new["payload"]))
            before = json.loads(base64.b64decode(old["payload"]))
            if content.get("type") == "lakehouse_tables":
                def tables(elements):
                    for node in elements:
                        if node.get("type") == "lakehouse_tables.table":
                            yield node
                        yield from tables(node.get("children", []))
                after_tables = list(tables(content["elements"]))
                self.assertEqual(after_tables[:-1], list(tables(before["elements"])))
                table = after_tables[-1]
                self.assertTrue(table["is_selected"])
                self.assertEqual(table["display_name"], "demo_medication_followup")
                self.assertEqual(len(table["children"]), 14)
                self.assertIn("not EHR evidence", content["dataSourceInstructions"])
                selected += 1
            elif content.get("type") == "semantic_model":
                self.assertEqual(old, new)
            else:
                self.assertIn("not EHR evidence", content["aiInstructions"])
        self.assertEqual(selected, 2)

    def test_launcher_updates_real_source_ids_and_surfaces_update_failure(self) -> None:
        root = self.path.parent.parent / "workspace" / "HealthcareHLSAgent.DataAgent"
        parts = [
            {
                "path": path.relative_to(root).as_posix(),
                "payloadType": "InlineBase64",
                "payload": base64.b64encode(path.read_bytes()).decode("ascii"),
            }
            for path in root.rglob("*.json")
            if path.name in ("datasource.json", "stage_config.json")
        ]
        notebook = json.loads((self.path.parent.parent / "Healthcare_Launcher.ipynb").read_text(encoding="utf-8"))
        source = "".join(next(cell["source"] for cell in notebook["cells"] if cell["id"] == "eca2c852"))
        for status in (200, 500):
            with self.subTest(status=status):
                context = {
                    "DEPLOY_DEMO_FOLLOWUP": True,
                    "workspace_id": "new-workspace",
                    "notebookutils": Mock(),
                    "_workflow": __import__("demo_followup_workflow"),
                }
                items = Mock(status_code=200)
                items.json.return_value = {"value": [
                    {"type": "DataAgent", "displayName": "HealthcareHLSAgent", "id": "new-agent"},
                    {"type": "Lakehouse", "displayName": "lh_gold_curated", "id": "new-gold"},
                    {"type": "SemanticModel", "displayName": "HealthcareDemoHLS", "id": "new-model"},
                ]}
                definition = Mock(status_code=200)
                definition.json.return_value = {"definition": {"parts": parts}}
                updated = Mock(status_code=status, text="Update rejected")
                with patch("requests.get", return_value=items), patch(
                    "requests.post", side_effect=[definition, updated]
                ) as post:
                    if status == 200:
                        exec(source, context)
                    else:
                        with self.assertRaisesRegex(RuntimeError, "source update failed"):
                            exec(source, context)
                    sent = post.call_args.kwargs["json"]["definition"]["parts"]
                sources = [
                    json.loads(base64.b64decode(part["payload"])) for part in sent
                    if part["path"].endswith("datasource.json")
                ]
                for data_source in sources:
                    self.assertEqual(data_source["workspaceId"], "new-workspace")
                    self.assertEqual(
                        data_source["artifactId"],
                        "new-gold" if data_source["type"] == "lakehouse_tables" else "new-model",
                    )


if __name__ == "__main__":
    unittest.main()
