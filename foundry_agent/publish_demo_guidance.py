"""Publish reviewed demo sources to an explicitly selected OneLake lakehouse."""

from __future__ import annotations

import argparse
import hashlib
from pathlib import Path, PurePosixPath
from uuid import UUID

from azure.core import MatchConditions
from azure.core.exceptions import ResourceNotFoundError
from azure.identity import DefaultAzureCredential
from azure.storage.filedatalake import ContentSettings, DataLakeServiceClient

from demo_followup_workflow import load_cases


GUIDANCE_FILES = (
    "clinical_guidelines/Medication_Therapy_Management_Protocol.md",
    "quality_measures/Medication_Adherence_PDC_Standards.md",
    "clinical_guidelines/Medication_Adherence_Review_Workflow.md",
    "clinical_guidelines/Readmission_Prevention_Protocol.md",
    "clinical_guidelines/CHF_Management_Guidelines.md",
    "clinical_guidelines/Diabetes_Type2_Management.md",
    "quality_measures/Chronic_Care_Management_Program.md",
    "quality_measures/Transitional_Care_Management_Program.md",
    "quality_measures/CMS_Star_Rating_Strategy.md",
    "quality_measures/HEDIS_Measures_Guide.md",
    "quality_measures/Readmission_Penalty_Program.md",
    "formulary/Drug_Formulary_Guide.md",
)


def publish_file(client, content: bytes, backup_directory: Path, *, apply: bool) -> None:
    try:
        properties = client.get_file_properties()
    except ResourceNotFoundError:
        existing = None
        etag = None
    else:
        etag = properties.etag
        existing = client.download_file(
            etag=etag, match_condition=MatchConditions.IfNotModified
        ).readall()
    if existing == content:
        print(f"Unchanged: {client.path_name}")
        return
    print(f"{'Update' if existing is not None else 'Create'}: {client.path_name}")
    if not apply:
        return
    if existing is not None:
        backup_directory.mkdir(parents=True, exist_ok=True)
        name = PurePosixPath(client.path_name).name
        backup = backup_directory / f"{name}.{hashlib.sha256(existing).hexdigest()}.bak"
        if backup.exists():
            if backup.read_bytes() != existing:
                raise ValueError(f"Conflicting backup: {backup}")
        else:
            with backup.open("xb") as output:
                output.write(existing)
    conditions = (
        {"etag": etag, "match_condition": MatchConditions.IfNotModified}
        if etag else {"match_condition": MatchConditions.IfMissing}
    )
    # The SDK creates paths only with overwrite=True; IfMissing prevents replacement.
    client.upload_data(
        content, overwrite=True,
        content_settings=ContentSettings(
            content_type="application/json" if client.path_name.endswith(".json")
            else "text/plain; charset=utf-8"
        ),
        **conditions,
    )
    if client.download_file().readall() != content:
        raise RuntimeError(f"OneLake readback differs: {client.path_name}")
    print(f"Verified: {client.path_name}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workspace-id", required=True)
    parser.add_argument("--lakehouse-id", required=True)
    parser.add_argument("--backup-directory", type=Path, required=True)
    parser.add_argument("--apply", action="store_true")
    parser.add_argument(
        "--workflow-only", action="store_true",
        help="Publish the opt-in JSON and loader under Files/demo_workflow, not the guidance index.",
    )
    args = parser.parse_args()
    workspace = str(UUID(args.workspace_id))
    lakehouse = str(UUID(args.lakehouse_id))
    root = Path(__file__).resolve().parent
    if args.workflow_only:
        load_cases(root / "demo_followup_cases.json")
        files = [root / name for name in ("demo_followup_cases.json", "demo_followup_workflow.py")]
        folder = "demo_workflow"
    else:
        files = [root.parent / "healthcare_knowledge" / Path(name) for name in GUIDANCE_FILES]
        folder = "healthcare_knowledge"
    contents = [(file, file.read_bytes()) for file in files]
    with (
        DefaultAzureCredential(process_timeout=120) as credential,
        DataLakeServiceClient(
            "https://onelake.dfs.fabric.microsoft.com", credential=credential
        ) as service,
    ):
        filesystem = service.get_file_system_client(workspace)
        remote = str(PurePosixPath(lakehouse, "Files", folder))
        if args.apply:
            directory = filesystem.get_directory_client(remote)
            try:
                directory.get_directory_properties()
            except ResourceNotFoundError:
                directory.create_directory()
        for file, content in contents:
            client = filesystem.get_file_client(str(PurePosixPath(remote, file.name)))
            publish_file(client, content, args.backup_directory, apply=args.apply)
    print("Published and byte-verified." if args.apply else "Validation only; no files written.")
    if not args.workflow_only:
        print("Refresh the existing Search indexer and verify updated passages before using the agent.")
    else:
        print("Files are not queryable tables. Explicitly load and connect the demo table in Fabric.")


if __name__ == "__main__":
    main()
