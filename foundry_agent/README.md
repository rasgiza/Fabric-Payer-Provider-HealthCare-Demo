# Foundry Orchestrator Deployment

This folder deploys the healthcare orchestrator as an ordinary Microsoft
Foundry prompt agent. It connects to the Fabric assets created by
`Healthcare_Launcher.ipynb`; it does not deploy or copy those Fabric assets.

## What is automated

`deploy_foundry_agent.py`:

1. Authenticates with `DefaultAzureCredential`.
2. Verifies the configured model deployment exists.
3. Resolves project connections by name inside the user's Foundry project.
4. Rejects deprecated `fabric_dataagent_preview` connections.
5. Verifies Fabric IQ targets a published Fabric Data Agent endpoint.
6. Requires the Azure AI Search connection and healthcare knowledge index.
7. Deploys the saved instructions with web search, an existing knowledge-base
   MCP connection backed by Azure AI Search, and Fabric IQ.
8. Creates a new immutable agent version.

Rerunning the script updates the same agent by creating another version.

## One-time prerequisites

1. Deploy Fabric by running `Healthcare_Launcher.ipynb`.
2. Open `HealthcareHLSAgent` in Fabric, verify its sources, and publish it.
3. Create or select a Microsoft Foundry project.
4. Deploy `gpt-4.1` or set `FOUNDRY_MODEL_NAME` to another existing deployment.
5. Create the Azure AI Search connection and
   `healthcare-onelake-ks-v3-index` (or explicitly configure your existing index).
6. In the Foundry portal, add **Fabric IQ (OneLake Catalog)**, filter to
   **Data agent**, and select the published `HealthcareHLSAgent`.
7. Connect the existing Azure AI Search knowledge base through MCP. The saved
   instructions require `knowledge_base_retrieve`; a native Search tool is
   supported only with alternate instructions that explicitly use that tool.

The Fabric IQ portal step establishes the signed-in user's Fabric OAuth
connection and therefore cannot be replaced with a repository credential.

## Configure

Install the supported SDK:

```powershell
python -m pip install -r foundry_agent\requirements.txt
az login --tenant <tenant-id>
```

Set the values shown in `deployment.env.example` in the current shell:

```powershell
$env:FOUNDRY_PROJECT_ENDPOINT = "https://<account>.services.ai.azure.com/api/projects/<project>"
$env:FOUNDRY_AGENT_NAME = "HealthcareOrchestratorAgent2"
$env:FOUNDRY_MODEL_NAME = "gpt-4.1"
$env:FABRIC_IQ_CONNECTION_NAME = "HealthcareHLSAgent"
$env:AZURE_AI_SEARCH_CONNECTION_NAME = "<search-connection-name>"
$env:AZURE_AI_SEARCH_INDEX_NAME = "healthcare-onelake-ks-v3-index"
$env:KNOWLEDGE_BASE_MCP_CONNECTION_NAME = "kb-healthcareknowledge-e67rm"
```

Connection names are portable within a project. Full Azure resource IDs are
accepted for CI compatibility but are not required.

## Document citations and interpretation

The saved instructions explicitly retrieve guidance, attribute passages to their
actual source, distinguish demo references from approved clinical policy, and
distinguish first/last fill dates from the supply-extended PDC denominator.
They do not infer diagnoses, care ownership,
or mandatory treatment from medication classes.

The verified setup uses the existing knowledge base's MCP endpoint with explicit
Search-index `sourceDataFields` for passage, title, and URL, in `extractiveData`
mode. This returns source evidence rather than a second AI-generated clinical
answer. The orchestrator links the actual `sourceData.title` and `sourceData.url`
in its follow-up table. Native MCP citation cards can still show internal
`mcp://` reference IDs; the readable document links are included explicitly.

`configure_search_citations.py` adds native `title` and `url` fields and skillset
projections so ingestion refreshes preserve metadata. Configure the existing
knowledge base with:

```powershell
python foundry_agent\configure_search_citations.py --knowledge-base-name healthcareknowledgebase-v3
python foundry_agent\configure_search_citations.py --knowledge-base-name healthcareknowledgebase-v3 --apply
```

This registers a Search-index evidence source against the same index, retains
the original OneLake ingestion source, and changes the named knowledge base to
extractive retrieval. Review before applying: other clients of that knowledge
base will also receive extractive evidence instead of synthesized answers.

An alternative for the original OneLake schema (`snippet`, `doc_url`) is a project index asset
with `FieldMapping(content_fields=["snippet"], url_field="doc_url",
title_field="doc_url", filepath_field="doc_url")`. The existing index has no
separate title field: the source URL supplies citation metadata, and the agent
uses its filename as the readable label. Source links retain OneLake permissions;
they are not anonymous or public links.

Pass the registered asset as `--search-index-asset-id <name>/versions/<version>`
or `AZURE_AI_SEARCH_INDEX_ASSET_ID`. The deployer checks its connection, index,
and citation mappings. It sends only `index_asset_id`, never both asset and direct
index identifiers. Without an asset, the direct connection/index path is retained.
Custom fields on that path can produce generic `doc_0` citations and links to the
Search service instead of the document.

See the [Foundry custom-schema citation recipe](https://microsoft-foundry.github.io/forgebook/notebook/azure-ai-search-custom-schema-citations.md)
for asset registration. Registration does not recreate or reindex the Search
index. Confirm the actual index exists before deployment; a connected Search
service alone does not establish that.

If the runtime ignores asset mappings, use `configure_search_citations.py` to
add explicit `title` and `url` fields to the existing OneLake index. It validates
the document URLs, merges only filename/URL metadata into existing records, and
adds skillset projections so indexer refreshes retain citation metadata.
It does not recreate the index or change document content, vectors, or IDs.
Existing incompatible fields or projections cause an explicit error.

```powershell
python foundry_agent\configure_search_citations.py
# Apply only after reviewing the validation output.
python foundry_agent\configure_search_citations.py --apply
```

Neither explicit fields nor a mapped index asset fixed the native preview tool's
discarded metadata in the verified deployment. Use the source-preserving MCP
path above. Direct Search and mapped assets remain optional compatibility paths,
not the verified citation path for this demo.

### Hospital-use boundary

The intended workflow is clinician-reviewed decision support: reconcile the
current medication list, investigate adherence barriers, and coordinate with a
pharmacist and the verified prescribing/care team. The agent does not place
orders, change medication, assign unverified owners, or enroll patients in care
programs.

This demo is not a production clinical system. Hospital rollout requires
approved/versioned policies with owners and review dates, permission-trimmed
retrieval, patient identity and data-quality validation, clinical safety
evaluation, audit trails, and integration into the existing care-management
workflow with explicit human approval. Citation metadata alone does not provide
these controls or validate the demo documents' clinical claims.

### Human-reviewed adherence workflow

The revised [MTM review reference](../healthcare_knowledge/clinical_guidelines/Medication_Therapy_Management_Protocol.md),
[coverage interpretation standard](../healthcare_knowledge/quality_measures/Medication_Adherence_PDC_Standards.md),
and [review workflow](../healthcare_knowledge/clinical_guidelines/Medication_Adherence_Review_Workflow.md)
separate investigation, accepted ownership, documented outreach, agreed action,
and closure evidence. They are synthetic references, not hospital-approved
policies. Related adherence sections no longer prescribe automatic referrals,
enrollment, consequence timelines, or guaranteed outcomes.

Report coverage/gap days per medication; summed medication days are not elapsed
patient time. The demo calculation is not a certified quality measure. Confirm
source freshness and active therapy before interpreting historical flags.

#### Publish sources to the indexed OneLake location

Install `requirements.txt`, then use [publish_demo_guidance.py](publish_demo_guidance.py).
It defaults to validation only, requires explicit workspace/lakehouse IDs, keeps
source filenames flat as the existing launcher does, backs up changed remote
files, uses ETags to reject concurrent updates, and verifies uploaded bytes.
It does not recreate an index, change permissions, or publish an agent.

```powershell
python foundry_agent\publish_demo_guidance.py --workspace-id <indexed-source-workspace-id> --lakehouse-id <indexed-source-lakehouse-id> --backup-directory <local-backup-directory>
# After reviewing the destination and validation output:
python foundry_agent\publish_demo_guidance.py --workspace-id <indexed-source-workspace-id> --lakehouse-id <indexed-source-lakehouse-id> --backup-directory <local-backup-directory> --apply
```

Use the lakehouse from the retrieved guidance URLs, which may differ from the
patient-data workspace. Run the existing Search indexer, wait for successful
completion, and check revised passages, document versions, and links. Verify
superseded claims are gone from the index; old Foundry conversations can still
contain old evidence, so test in a new conversation. Do not upload workflow JSON
into `Files/healthcare_knowledge`.

#### Opt-in synthetic follow-up records

[demo_followup_cases.json](demo_followup_cases.json) includes a proposed Nancy
review with unknown ownership, barriers, and outreach. A separate, unlinked
hypothetical example demonstrates documented closure; it supplies no clinical
history for Nancy. Every row preserves synthetic-extension provenance.

For a **new workspace**, set `DEPLOY_DEMO_FOLLOWUP = True` in
[Healthcare_Launcher.ipynb](../Healthcare_Launcher.ipynb) before **Run all**.
Cell 7b creates the separate table directly in the discovered Gold lakehouse,
verifies its rows, and refuses overwrite. Cell 10 selects its columns in both
Data Agent definition stages and adds synthetic-workflow instructions. After
SQL metadata synchronization, verify source selection and publish in Fabric
if required. No manual file upload or loader cell is needed for this route.
The option defaults to `False`; clinical tables and the semantic model remain
unchanged. Foundry/Search configuration is still separate and must use the new
workspace's sources, not the previous deployment's IDs.

For an **existing workspace**, use the explicit manual route below.

Validate locally:

```powershell
python foundry_agent\demo_followup_workflow.py
python -m unittest discover -s foundry_agent -p "test_*.py"
```

Publish the JSON and loader to the **patient-data Gold lakehouse** separately:

```powershell
python foundry_agent\publish_demo_guidance.py --workspace-id <patient-workspace-id> --lakehouse-id <gold-lakehouse-id> --backup-directory <local-backup-directory> --workflow-only --apply
```

Files alone are not queryable by the Data Agent. In a Fabric Python notebook
attached to that Gold lakehouse, explicitly run:

```python
from pathlib import Path
import sys

sys.path.insert(0, "/lakehouse/default/Files/demo_workflow")
from demo_followup_workflow import load_demo_table

load_demo_table(
    spark, Path("/lakehouse/default/Files/demo_workflow/demo_followup_cases.json")
)
```

The loader creates `demo_medication_followup` with an explicit schema and refuses
to overwrite an existing table. It does not alter clinical tables, the semantic
model, or patient history. Add that table to the existing HealthcareHLSAgent
lakehouse source, refresh the SQL endpoint if necessary, and republish the Data
Agent. A model-only source requires explicitly modeling the new table instead.
Until connected, Foundry must report workflow evidence as unavailable.

Live Fabric responses can also include a moderation-processing error in
`raiPostToolAnnotations` even when data is returned. Treat that as an unresolved
runtime limitation, not successful moderation or clinical clearance. Inspect the
Fabric/Foundry trace and resolve it before production use; do not bypass controls
or infer that a repository instruction update fixed the moderation service.

Acceptance checks in a new Foundry conversation:
- Nancy: flagged-versus-all scope, per-medication days, adherent exception when
  requested, source freshness limits, actual document links, no inferred cause.
- Workflow: Nancy's entry is proposed and explicitly synthetic; the unlinked
  closed example cannot be attributed to her.
- Missing policy or failed tool: explicit limitation, no invented citations.
- No automatic treatment, named-provider assignment, deadline, enrollment, or
  prevented-outcome claim.

The fixture and tests validate a demonstration contract, not clinical efficacy.
Measure review time, reconciliation, accepted ownership, outreach completion,
and closure separately from clinical outcomes.

## Validate and deploy

List available connections when their names are unknown:

```powershell
python foundry_agent\deploy_foundry_agent.py --list-connections
```

Run the complete preflight without creating a version:

```powershell
python foundry_agent\deploy_foundry_agent.py --validate-only
```

Deploy after validation succeeds:

```powershell
python foundry_agent\deploy_foundry_agent.py
```

The expected tools are:

```text
web_search_preview, mcp (HealthcareKnowledge), fabric_iq_preview
```

If the script finds an old `fabric_dataagent_preview` connection, remove that
tool from the agent and add Fabric IQ from OneLake Catalog before retrying.
