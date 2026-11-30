"""Validate opt-in synthetic follow-up records; explicitly load them in Fabric."""

from __future__ import annotations

from datetime import date, datetime
import base64
import copy
import json
from pathlib import Path
from uuid import NAMESPACE_URL, uuid5


STATES = ("proposed", "review_accepted", "outreach_recorded", "follow_up", "closed")
FIELDS = (
    "case_id", "patient_id", "scenario", "record_origin", "state", "evidence_as_of",
    "current_medications_verified", "owner_role", "review_accepted_at",
    "outreach_completed_at", "patient_reported_barriers", "agreed_action",
    "closed_at", "closure_evidence",
)


def validate_cases(payload: dict) -> list[dict]:
    if payload.get("schema_version") != "1.0" or payload.get("synthetic") is not True:
        raise ValueError("Expected schema 1.0 and explicit synthetic provenance.")
    cases = payload.get("cases")
    if not isinstance(cases, list) or not cases:
        raise ValueError("At least one synthetic case is required.")
    identifiers: set[str] = set()
    for case in cases:
        if not isinstance(case, dict) or set(case) != set(FIELDS):
            raise ValueError("Each case must contain exactly the documented fields.")
        for field in FIELDS:
            if field in ("current_medications_verified", "patient_reported_barriers"):
                continue
            value = case[field]
            if value is not None and (not isinstance(value, str) or not value.strip()):
                raise ValueError(f"'{field}' must be nonempty text or null.")
        identifier = case["case_id"]
        if not identifier or identifier in identifiers:
            raise ValueError("Case IDs must be nonempty and unique.")
        identifiers.add(identifier)
        if not case["scenario"] or case["record_origin"] != "synthetic_demo_extension":
            raise ValueError(f"{identifier}: synthetic origin and scenario are required.")
        if case["state"] not in STATES:
            raise ValueError(f"{identifier}: invalid workflow state.")
        if not isinstance(case["current_medications_verified"], bool):
            raise ValueError(f"{identifier}: medication verification must be boolean.")
        barriers = case["patient_reported_barriers"]
        if barriers is not None and (
            not isinstance(barriers, list)
            or any(not isinstance(b, str) or not b.strip() for b in barriers)
        ):
            raise ValueError(f"{identifier}: barriers must be null or a list of text.")
        if case["evidence_as_of"] is not None:
            date.fromisoformat(case["evidence_as_of"])
        times = []
        for field in ("review_accepted_at", "outreach_completed_at", "closed_at"):
            value = case[field]
            if value is not None:
                timestamp = datetime.fromisoformat(value.replace("Z", "+00:00"))
                if timestamp.utcoffset() is None:
                    raise ValueError(f"{identifier}: timestamps need a timezone.")
                times.append(timestamp)
        if times != sorted(times):
            raise ValueError(f"{identifier}: workflow timestamps are out of order.")
        stage = STATES.index(case["state"])
        requirements = [
            (stage >= 1, ("owner_role", "review_accepted_at")),
            (stage >= 2, ("outreach_completed_at",)),
            (stage >= 3, ("agreed_action",)),
            (stage >= 4, ("closed_at", "closure_evidence")),
        ]
        for required, fields in requirements:
            if required and any(case[field] is None for field in fields):
                raise ValueError(f"{identifier}: missing evidence for {case['state']}.")
            if not required and any(case[field] is not None for field in fields):
                raise ValueError(f"{identifier}: later-stage evidence conflicts with state.")
        if stage < 2 and barriers is not None:
            raise ValueError(f"{identifier}: barriers require documented outreach.")
        if stage >= 3 and not case["current_medications_verified"]:
            raise ValueError(f"{identifier}: follow-up requires medication verification.")
    return cases


def load_cases(path: Path) -> list[dict]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(payload, dict):
        raise ValueError("The fixture must be a JSON object.")
    return validate_cases(payload)


def load_demo_table(spark, path: Path, *, target_path: str | None = None) -> None:
    """Create a separate demo table; never overwrite existing clinical tables."""
    cases = load_cases(path)
    table = "demo_medication_followup"
    if target_path is None and spark.catalog.tableExists(table):
        raise ValueError(f"'{table}' already exists; not overwritten.")
    rows = [
        {
            **case,
            "patient_reported_barriers": (
                json.dumps(case["patient_reported_barriers"])
                if case["patient_reported_barriers"] is not None else None
            ),
        }
        for case in cases
    ]
    schema = ", ".join(
        f"{field} {'BOOLEAN' if field == 'current_medications_verified' else 'STRING'}"
        for field in FIELDS
    )
    writer = spark.createDataFrame(rows, schema=schema).write.format("delta").mode(
        "errorifexists"
    )
    if target_path is None:
        writer.saveAsTable(table)
    else:
        writer.save(target_path)
    print(f"Created {table}: {len(rows)} explicitly synthetic extension rows.")


WORKFLOW_INSTRUCTIONS = """
OPTIONAL SYNTHETIC CARE-MANAGEMENT WORKFLOW:
For review status, accepted ownership, outreach, barriers, agreed actions, or
closure (including workflow counts), use lakehouse table demo_medication_followup,
not semantic-model measures or medication-adherence columns.
Columns: case_id, patient_id, scenario, record_origin, state, evidence_as_of,
current_medications_verified, owner_role, review_accepted_at, outreach_completed_at,
patient_reported_barriers (JSON text), agreed_action, closed_at, closure_evidence.
All are text except current_medications_verified (boolean).
Filter patient_id by the resolved business ID; join dim_patient on patient_id
with is_current = 1 only when patient demographics are needed.
Always identify these records as synthetic_demo_extension, not EHR evidence.
A null patient_id is an independent hypothetical example, never Nancy's history.
Null fields are unknown, not proof no care occurred. A proposed review is not
accepted work or completed outreach. Closure is documented workflow completion,
not improved adherence or a prevented clinical event. Keep routine adherence
queries separate from workflow queries. Do not invent patient barriers or actions.
"""


def configure_workflow_parts(parts: list[dict]) -> list[dict]:
    """Select the optional table in existing draft/published lakehouse sources."""
    def walk(elements: list[dict]):
        for element in elements:
            yield element
            yield from walk(element.get("children", []))

    result = copy.deepcopy(parts)
    configured = 0
    for part in result:
        path = part["path"]
        if not path.endswith(("datasource.json", "stage_config.json")):
            continue
        if part.get("payloadType") != "InlineBase64":
            raise ValueError(f"Unsupported definition payload for {path}.")
        content = json.loads(base64.b64decode(part["payload"]).decode("utf-8"))
        if path.endswith("datasource.json"):
            if content.get("type") != "lakehouse_tables":
                continue
            schemas = [
                element for element in walk(content.get("elements", []))
                if element.get("type") == "lakehouse_tables.schema"
                and element.get("display_name") == "dbo"
            ]
            if len(schemas) != 1:
                raise ValueError(f"{path}: expected one dbo lakehouse schema.")
            groups = [
                node for node in schemas[0]["children"]
                if node.get("type") == "table_grouping"
            ]
            if len(groups) > 1:
                raise ValueError(f"{path}: ambiguous table grouping.")
            children = (groups[0] if groups else schemas[0])["children"]
            table_name = "demo_medication_followup"
            tables = [node for node in children if node.get("display_name") == table_name]
            if tables:
                raise ValueError(f"{path}: workflow selection already exists; review before updating.")
            def identifier(name: str) -> str:
                return str(uuid5(NAMESPACE_URL, f"{content['artifactId']}/dbo/{name}"))
            children.append({
                "id": identifier(table_name),
                "is_selected": True,
                "display_name": table_name,
                "type": "lakehouse_tables.table",
                "description": "Synthetic care-management examples, not EHR activity.",
                "children": [
                    {
                        "id": identifier(f"{table_name}/{field}"),
                        "is_selected": True,
                        "display_name": field,
                        "type": "lakehouse_tables.column",
                        "data_type": "bit" if field == "current_medications_verified" else "varchar",
                        "description": None,
                        "children": [],
                    }
                    for field in FIELDS
                ],
            })
            content["dataSourceInstructions"] = (
                WORKFLOW_INSTRUCTIONS + "\n" + content.get("dataSourceInstructions", "")
            )
            configured += 1
        else:
            content["aiInstructions"] = WORKFLOW_INSTRUCTIONS + "\n" + content["aiInstructions"]
        part["payload"] = base64.b64encode(
            json.dumps(content, ensure_ascii=False).encode("utf-8")
        ).decode("ascii")
    if not configured:
        raise ValueError("No lakehouse Data Agent source found for the workflow table.")
    return result


if __name__ == "__main__":
    cases = load_cases(Path(__file__).with_name("demo_followup_cases.json"))
    print(f"Validated {len(cases)} synthetic cases. No files or tables were written.")
