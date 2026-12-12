"""Reduce the OpenAPI document to what a client depends on.

Descriptions, titles and examples are left out, and so is anything that differs only between FastAPI
or Pydantic versions, so the record is the same on every machine.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from eidos.main import app

RECORD = Path(__file__).resolve().parents[1] / "api-contract.json"

# Added by the framework for validation errors; its fields differ between versions.
_FRAMEWORK_SCHEMAS = ("HTTPValidationError", "ValidationError", "Body_")


def _type(schema: dict[str, Any]) -> str:
    if "$ref" in schema:
        return str(schema["$ref"]).rsplit("/", 1)[-1]
    for key in ("anyOf", "oneOf", "allOf"):
        if key in schema:
            return " or ".join(sorted(_type(option) for option in schema[key]))
    if schema.get("type") == "array":
        return f"array of {_type(schema.get('items', {}))}"
    if "contentMediaType" in schema or schema.get("format") == "binary":
        return "file"
    return str(schema.get("type", "any"))


def _content(holder: dict[str, Any]) -> str:
    return "; ".join(
        f"{media}: {_type(body.get('schema', {}))}"
        for media, body in sorted(holder.get("content", {}).items())
    )


def _operation(operation: dict[str, Any]) -> dict[str, Any]:
    parameters = {
        f"{p['in']} {p['name']}": _type(p.get("schema", {}))
        + (", required" if p.get("required") else "")
        for p in operation.get("parameters", [])
    }
    return {
        "parameters": parameters,
        "body": _content(operation.get("requestBody", {})),
        "responses": {
            status: _content(response)
            for status, response in operation.get("responses", {}).items()
            if status != "422"
        },
    }


def _fields(schema: dict[str, Any]) -> dict[str, str]:
    required = set(schema.get("required", []))
    fields = {
        name: _type(value) + (", required" if name in required else "")
        for name, value in schema.get("properties", {}).items()
    }
    if "enum" in schema:
        fields["one of"] = ", ".join(sorted(map(str, schema["enum"])))
    return fields


def current() -> dict[str, Any]:
    document = app.openapi()
    operations = {
        f"{method.upper()} {path}": _operation(operation)
        for path, methods in document["paths"].items()
        for method, operation in methods.items()
    }
    schemas = {
        name: _fields(schema)
        for name, schema in document.get("components", {}).get("schemas", {}).items()
        if not name.startswith(_FRAMEWORK_SCHEMAS)
    }
    return {"operations": operations, "schemas": schemas}


def recorded() -> dict[str, Any]:
    return dict(json.loads(RECORD.read_text(encoding="utf-8")))


def main() -> None:
    text = json.dumps(current(), indent=1, sort_keys=True)
    RECORD.write_text(text + "\n", encoding="utf-8", newline="\n")
    print(f"wrote {RECORD.name}")


if __name__ == "__main__":
    main()
