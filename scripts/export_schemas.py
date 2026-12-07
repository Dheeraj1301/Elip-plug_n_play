"""Regenerate contracts/*.schema.json from the Pydantic models.

Run from the repository root: python -m scripts.export_schemas
"""

import json
from pathlib import Path

from carl.contracts import PostRequest, PostResult, PreRequest, PreResult

OUT = Path(__file__).resolve().parents[1] / "contracts"
SCHEMAS = {
    "pre_request.schema.json": PreRequest,
    "pre_result.schema.json": PreResult,
    "request.schema.json": PostRequest,
    "result.schema.json": PostResult,
}

if __name__ == "__main__":
    for name, model in SCHEMAS.items():
        (OUT / name).write_text(json.dumps(model.model_json_schema(), indent=2) + "\n", encoding="utf-8")
        print(f"wrote contracts/{name}")
