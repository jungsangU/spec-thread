"""Explicit read-only projection of registered project records for Sync."""
import re
from uuid import UUID, uuid5

from .baseline import nonempty, project_path, read_records, validate
from .concurrency import project_lock, runtime_path
from .records import read_document
from .workspaces import config, reference


_ENTRY = re.compile(r"^\s*[-*]\s+\*\*((?:N?FR|SL|D)-[A-Za-z0-9_-]+)\*\*\s*:\s*(.+)$")


def _entries(path, prefixes):
    if not path.is_file():
        return []
    rows = []
    in_code = False
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.lstrip().startswith(("```", "~~~")):
            in_code = not in_code
        elif not in_code and (match := _ENTRY.fullmatch(line)) and match[1].startswith(prefixes):
            rows.append({"id": match[1], "text": match[2]})
    return rows


def _records(root):
    document = read_document(root, "features.yaml")
    project_id = nonempty(document.get("project_id"), "project_id")
    yield {"kind": "project", "id": project_id, "content": {"project_id": project_id}}
    for decision in _entries(project_path(root, ".specify/baseline/decisions.md"), ("D-",)):
        identifier = str(uuid5(UUID(project_id), f"decision:{decision['id']}"))
        yield {"kind": "decision", "id": identifier,
               "content": {"id": identifier, "key": decision["id"], "text": decision["text"]}}
    for feature in document["features"]:
        content = {name: feature[name] for name in ("id", "name", "status")}
        content["dependencies"] = [
            {name: dependency[name] for name in ("feature_id", "type")}
            for dependency in feature.get("dependencies", [])
        ]
        if feature["status"] == "active" and feature.get("spec_path"):
            spec = project_path(root, f"{feature['spec_path']}/spec.md")
            if requirements := _entries(spec, ("FR-", "NFR-")):
                content["requirements"] = requirements
            for logic in _entries(spec, ("SL-",)):
                identifier = str(uuid5(UUID(feature["id"]), f"special_logic:{logic['id']}"))
                yield {"kind": "special_logic", "id": identifier,
                       "content": {"id": identifier, "feature_id": feature["id"], "key": logic["id"], "text": logic["text"]}}
        yield {"kind": "feature", "id": feature["id"], "content": content}
    for item in read_records(root, "work-items.yaml", "work_items"):
        if item["status"] != "completed":
            continue
        content = {name: item[name] for name in (
            "id", "status", "declared_features", "actual_features", "started_at", "completed_at",
            "request_context", "development_context",
        ) if name in item}
        if "developer" in item:
            content["developer"] = {name: item["developer"][name] for name in ("id", "name")}
        result = item["validation"]
        content["validation"] = {
            "status": result["status"],
            "gates": [{"id": gate["id"], "status": gate["status"]} for gate in result.get("gate_status", [])],
        }
        yield {"kind": "work_item", "id": item["id"], "content": content}


def snapshot(root):
    if reference(root) is not None:
        raise ValueError("Team 발행은 Original Project에서 실행하세요")
    with project_lock(root, "publish"), project_lock(root):
        mode = config(root)["mode"]
        if mode == "isolated" and (runtime_path(root) / "transaction.json").exists():
            raise ValueError("미완료 원본 반영 트랜잭션을 먼저 복구하세요")
        validate(root)
        if mode == "direct":
            rows = read_records(root, "work-items.yaml", "work_items")
            if any(item["status"] in {"pending", "in_progress", "suspended"} for item in rows):
                raise ValueError("Direct Mode에서 확정되지 않은 작업과 현재 공식 자료를 구분할 수 없습니다")
        records = list(_records(root))
        return {"project_id": records[0]["id"], "records": records}
