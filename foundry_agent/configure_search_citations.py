"""Add document citation metadata without replacing a healthcare Search index."""

from __future__ import annotations

import argparse
import copy
import json
import os
from pathlib import PurePosixPath
from urllib.error import HTTPError
from urllib.parse import unquote, urlsplit
from urllib.request import Request, urlopen

from azure.ai.projects import AIProjectClient
from azure.identity import DefaultAzureCredential

from deploy_foundry_agent import _required, _validate_search_connection


def _citation_document(document: dict, key_field: str) -> dict:
    url = document.get("doc_url")
    if not isinstance(url, str):
        raise ValueError(f"Document '{document[key_field]}' has no source URL.")
    parsed = urlsplit(url)
    title = unquote(PurePosixPath(parsed.path).name)
    if parsed.scheme != "https" or not parsed.netloc or not title:
        raise ValueError(f"Document '{document[key_field]}' has an invalid source URL.")
    return {
        "@search.action": "merge",
        key_field: document[key_field],
        "url": url,
        "title": title,
    }


def _add_projection_metadata(skillset: dict, index_name: str) -> dict:
    updated = copy.deepcopy(skillset)
    selectors = updated.get("indexProjections", {}).get("selectors", [])
    matched = [s for s in selectors if s["targetIndexName"] == index_name]
    if not matched:
        raise ValueError("The skillset does not project into the configured index.")
    for selector in matched:
        for name, source in [
            ("url", "/document/doc_url"),
            ("title", "/document/metadata_storage_name"),
        ]:
            existing = [m for m in selector["mappings"] if m["name"] == name]
            if existing:
                if len(existing) != 1 or existing[0]["source"] != source:
                    raise ValueError(f"Existing projection for '{name}' differs; not overwritten.")
            else:
                selector["mappings"].append({"name": name, "source": source})
    return updated


def _evidence_knowledge_source(index_name: str, semantic_name: str, key_field: str) -> dict:
    return {
        "name": f"{index_name}-citations",
        "kind": "searchIndex",
        "description": "Source-preserving evidence from the existing healthcare document index.",
        "searchIndexParameters": {
            "searchIndexName": index_name,
            "semanticConfigurationName": semantic_name,
            "searchFields": [{"name": "snippet"}],
            "sourceDataFields": [
                {"name": f} for f in (key_field, "snippet", "title", "url", "doc_url")
            ],
        },
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project-endpoint", default=os.getenv("FOUNDRY_PROJECT_ENDPOINT"))
    parser.add_argument("--search-connection-name", default=os.getenv("AZURE_AI_SEARCH_CONNECTION_NAME"))
    parser.add_argument("--index-name", default=os.getenv("AZURE_AI_SEARCH_INDEX_NAME", "healthcare-onelake-ks-v3-index"))
    parser.add_argument("--apply", action="store_true", help="Apply additive metadata changes; default is validation only.")
    parser.add_argument("--knowledge-base-name", help="Existing knowledge base to configure for source-preserving evidence retrieval.")
    args = parser.parse_args()
    endpoint = _required(args.project_endpoint, "FOUNDRY_PROJECT_ENDPOINT")
    connection_name = _required(args.search_connection_name, "AZURE_AI_SEARCH_CONNECTION_NAME")

    with DefaultAzureCredential(process_timeout=120) as credential:
        with AIProjectClient(endpoint=endpoint, credential=credential) as project:
            connection = project.connections.get(connection_name)
            _validate_search_connection(connection)
            base = connection.target.rstrip("/")
        token = credential.get_token("https://search.azure.com/.default").token

        def request(path: str, body: dict | None = None, *, method: str = "GET", etag: str | None = None, api_version: str = "2024-07-01") -> dict:
            headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
            if etag:
                headers["If-Match"] = etag
            req = Request(
                f"{base}/{path}?api-version={api_version}",
                data=json.dumps(body).encode() if body is not None else None,
                headers=headers, method=method,
            )
            try:
                with urlopen(req, timeout=60) as response:
                    if response.status == 204:
                        return {}
                    return json.load(response)
            except HTTPError as exc:
                raise RuntimeError(
                    f"Search {method} {path} failed ({exc.code}): "
                    f"{exc.read().decode()}"
                ) from exc

        schema = request(f"indexes/{args.index_name}")
        fields = {f["name"]: f for f in schema["fields"]}
        if "doc_url" not in fields or not fields["doc_url"].get("retrievable", True):
            raise ValueError("Index needs a retrievable doc_url field.")
        keys = [f["name"] for f in schema["fields"] if f.get("key")]
        if len(keys) != 1:
            raise ValueError("Expected one document key field.")
        for name in ["title", "url"]:
            if name in fields:
                if fields[name]["type"] != "Edm.String" or not fields[name].get("retrievable", True):
                    raise ValueError(f"Existing '{name}' field is not a retrievable string.")
            else:
                schema["fields"].append({
                    "name": name, "type": "Edm.String",
                    "searchable": False, "retrievable": True,
                })

        indexers = request("indexers")["value"]
        matched = [i for i in indexers if i["targetIndexName"] == args.index_name]
        if len(matched) != 1 or not matched[0].get("skillsetName"):
            raise ValueError("Expected one indexer with an index-projection skillset.")
        skillset_name = matched[0]["skillsetName"]
        original_skillset = request(f"skillsets/{skillset_name}")
        skillset = _add_projection_metadata(original_skillset, args.index_name)
        knowledge_base = None
        source = None
        if args.knowledge_base_name:
            knowledge_base = request(
                f"knowledgebases/{args.knowledge_base_name}", api_version="2025-11-01-preview"
            )
            semantic_name = schema.get("semantic", {}).get("defaultConfiguration")
            if not semantic_name or "snippet" not in fields:
                raise ValueError("Evidence retrieval requires a snippet field and semantic configuration.")
            source = _evidence_knowledge_source(args.index_name, semantic_name, keys[0])
            existing_sources = request("knowledgesources", api_version="2025-11-01-preview")["value"]
            existing = [s for s in existing_sources if s["name"] == source["name"]]
            if existing and any(
                existing[0].get("searchIndexParameters", {}).get(k) != v
                for k, v in source["searchIndexParameters"].items()
            ):
                raise ValueError("Existing evidence knowledge source differs; not overwritten.")

        documents = []
        offset = 0
        while True:
            page = request(f"indexes/{args.index_name}/docs/search", {
                "search": "*", "top": 1000, "skip": offset,
                "count": True, "select": f"{keys[0]},doc_url",
            }, method="POST")
            documents.extend(_citation_document(d, keys[0]) for d in page["value"])
            if len(documents) == page["@odata.count"]:
                break
            if not page["value"]:
                raise RuntimeError("Search pagination ended before all documents were read.")
            offset += len(page["value"])

        print(f"Validated {len(documents)} documents and persistent title/URL projections.")
        if not args.apply:
            print("Validation only. Pass --apply to write metadata.")
            return
        request(f"indexes/{args.index_name}", schema, method="PUT", etag=schema.get("@odata.etag"))
        request(f"skillsets/{skillset_name}", skillset, method="PUT", etag=original_skillset.get("@odata.etag"))
        for offset in range(0, len(documents), 1000):
            result = request(f"indexes/{args.index_name}/docs/index", {
                "value": documents[offset:offset + 1000],
            }, method="POST")
            failures = [r for r in result["value"] if not r["status"]]
            if failures:
                raise RuntimeError(f"Citation metadata merge failed: {failures}")
        expected = {d[keys[0]]: d for d in documents}
        seen = set()
        offset = 0
        while len(seen) < len(expected):
            verified = request(f"indexes/{args.index_name}/docs/search", {
                "search": "*", "top": 1000, "skip": offset, "count": True,
                "select": f"{keys[0]},doc_url,title,url",
            }, method="POST")
            if verified["@odata.count"] != len(documents) or not verified["value"]:
                raise RuntimeError("Document count changed during citation update; review required.")
            for document in verified["value"]:
                metadata = expected[document[keys[0]]]
                if any(document.get(f) != metadata[f] for f in ("title", "url")):
                    raise RuntimeError("Citation metadata readback differs from source.")
                seen.add(document[keys[0]])
            offset += len(verified["value"])
        projection_readback = request(f"skillsets/{skillset_name}")
        if _add_projection_metadata(projection_readback, args.index_name) != projection_readback:
            raise RuntimeError("Persistent citation projections were not stored.")
        print(f"Applied metadata to {len(documents)} records; source content and vectors unchanged.")
        if knowledge_base is not None and source is not None:
            request(
                f"knowledgesources/{source['name']}", source,
                method="PUT", api_version="2025-11-01-preview",
            )
            knowledge_base["knowledgeSources"] = [{"name": source["name"]}]
            knowledge_base["outputMode"] = "extractiveData"
            knowledge_base["retrievalInstructions"] = (
                "Retrieve relevant source passages, not clinical recommendations. "
                "For medication adherence follow-up, prioritize medication therapy management, "
                "medication reconciliation, and barrier assessment. Return actual source "
                "titles and URLs. Disease-specific passages require confirmed applicability."
            )
            request(
                f"knowledgebases/{args.knowledge_base_name}", knowledge_base,
                method="PUT", etag=knowledge_base.get("@odata.etag"),
                api_version="2025-11-01-preview",
            )
            readback = request(
                f"knowledgebases/{args.knowledge_base_name}",
                api_version="2025-11-01-preview",
            )
            if (readback["outputMode"] != "extractiveData"
                    or readback["knowledgeSources"][0]["name"] != source["name"]):
                raise RuntimeError("Evidence retrieval configuration did not persist.")
            print(f"Knowledge base '{args.knowledge_base_name}' now uses extractive evidence with source metadata.")


if __name__ == "__main__":
    main()
