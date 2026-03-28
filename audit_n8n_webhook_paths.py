import argparse
import json
import os
import sys
from typing import Any, Dict, Iterable, List


def iter_json_files(root_dir: str) -> Iterable[str]:
    for dirpath, _dirnames, filenames in os.walk(root_dir):
        for filename in filenames:
            if filename.lower().endswith(".json"):
                yield os.path.join(dirpath, filename)


def extract_paths_from_workflow_dict(workflow: Dict[str, Any]) -> List[str]:
    paths: List[str] = []
    nodes = workflow.get("nodes")
    if not isinstance(nodes, list):
        return paths

    for node in nodes:
        if not isinstance(node, dict):
            continue
        if node.get("type") != "n8n-nodes-base.webhook":
            continue

        params = node.get("parameters")
        if not isinstance(params, dict):
            continue

        path = params.get("path")
        if isinstance(path, str) and path:
            paths.append(path)

    return paths


def extract_paths_from_json(data: Any) -> List[str]:
    # Some exports may be a list of workflow objects, others a single workflow object.
    if isinstance(data, dict):
        return extract_paths_from_workflow_dict(data)
    if isinstance(data, list):
        out: List[str] = []
        for item in data:
            if isinstance(item, dict):
                out.extend(extract_paths_from_workflow_dict(item))
        return out
    return []


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Audit n8n workflow JSON files for webhook node paths."
    )
    parser.add_argument(
        "directory",
        help="Directory to recursively scan for .json files.",
    )
    args = parser.parse_args()

    root_dir = args.directory
    results: List[str] = []

    for json_file in iter_json_files(root_dir):
        try:
            with open(json_file, "r", encoding="utf-8-sig") as f:
                data = json.load(f)
        except (OSError, UnicodeDecodeError) as e:
            print(f"Warning: could not read {json_file}: {e}", file=sys.stderr)
            continue
        except json.JSONDecodeError as e:
            print(f"Warning: invalid JSON in {json_file}: {e}", file=sys.stderr)
            continue

        results.extend(extract_paths_from_json(data))

    # Output requirement: plain text list, one path per line, no extra formatting.
    sys.stdout.write("\n".join(results))
    if results:
        sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

