"""MCP 2026-07-28 stdio JSON-RPC 2.0 server for eudr-traces-geojson-bridge."""

from __future__ import annotations

import json
import sys
from typing import Any, TextIO

from .engine import (
    compute_geodesic_ring_area_hectares,
    validate_eudr_geojson,
    verify_eudr_receipt,
)
from .license_guard import check_license_status

MCP_PROTOCOL_VERSION = "2026-07-28"
SERVER_NAME = "eudr-traces-geojson-bridge-mcp"
SERVER_VERSION = "0.1.0"
MAX_PAYLOAD_BYTES = 4 * 1024 * 1024  # 4 MiB payload guard

TOOLS: list[dict[str, Any]] = [
    {
        "name": "validate_eudr_geojson",
        "description": (
            "Validate a GeoJSON Feature or FeatureCollection against EUDR TRACES NT WGS84, "
            "ring-closure, 4-hectare threshold, and anti-self-intersection rules."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {"geojson": {"type": "object"}},
            "required": ["geojson"],
        },
    },
    {
        "name": "compute_geodesic_area_ha",
        "description": "Compute WGS84 geodesic area in hectares for a closed GeoJSON LinearRing.",
        "inputSchema": {
            "type": "object",
            "properties": {"ring": {"type": "array"}},
            "required": ["ring"],
        },
    },
    {
        "name": "verify_audit_receipt",
        "description": "Recompute and verify canonical SHA-256 receipt for an EUDR GeoJSON.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "geojson": {"type": "object"},
                "expected_sha256": {"type": "string"},
            },
            "required": ["geojson", "expected_sha256"],
        },
    },
    {
        "name": "check_license_status",
        "description": "Check offline commercial/community license status.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "license_key": {"type": "string"},
                "employees": {"type": "integer"},
                "arr_usd": {"type": "integer"},
            },
        },
    },
]


def _jsonrpc_result(req_id: Any, result: Any) -> dict[str, Any]:
    return {"jsonrpc": "2.0", "id": req_id, "result": result}


def _jsonrpc_error(req_id: Any, code: int, message: str) -> dict[str, Any]:
    return {"jsonrpc": "2.0", "id": req_id, "error": {"code": code, "message": message}}


def _tool_text_response(data: dict[str, Any], is_error: bool = False) -> dict[str, Any]:
    return {
        "content": [{"type": "text", "text": json.dumps(data, sort_keys=True)}],
        "isError": is_error,
    }


def _dispatch_tool(name: str, arguments: dict[str, Any]) -> dict[str, Any]:
    if name == "validate_eudr_geojson":
        geojson = arguments.get("geojson")
        if not isinstance(geojson, dict):
            return _tool_text_response({"error": "'geojson' object is required"}, is_error=True)
        report = validate_eudr_geojson(geojson)
        return _tool_text_response(report.to_dict(), is_error=not report.valid)

    if name == "compute_geodesic_area_ha":
        ring = arguments.get("ring")
        if not isinstance(ring, list):
            return _tool_text_response({"error": "'ring' coordinate array required"}, is_error=True)
        area_ha = compute_geodesic_ring_area_hectares(ring)
        return _tool_text_response(
            {"area_hectares": round(area_ha, 6), "requires_polygon": area_ha >= 4.0}
        )

    if name == "verify_audit_receipt":
        geojson = arguments.get("geojson")
        expected = arguments.get("expected_sha256")
        if not isinstance(geojson, dict) or not isinstance(expected, str):
            return _tool_text_response(
                {"error": "'geojson' object and 'expected_sha256' string required"}, is_error=True
            )
        matched = verify_eudr_receipt(geojson, expected)
        return _tool_text_response({"matched": matched, "expected_sha256": expected})

    if name == "check_license_status":
        lic_key = arguments.get("license_key")
        employees = arguments.get("employees")
        arr_usd = arguments.get("arr_usd")
        status = check_license_status(
            license_key=lic_key if isinstance(lic_key, str) else None,
            employees=employees if isinstance(employees, int) else None,
            arr_usd=arr_usd if isinstance(arr_usd, int) else None,
        )
        return _tool_text_response(status.to_dict(), is_error=not status.licensed)

    raise KeyError(name)


def handle_raw_line(raw_line: str) -> dict[str, Any] | None:
    """Process a single JSON-RPC 2.0 request line with a 4 MiB payload guard."""
    encoded_len = len(raw_line.encode("utf-8"))
    if encoded_len > MAX_PAYLOAD_BYTES:
        return _jsonrpc_error(
            None,
            -32600,
            f"Payload exceeds 4 MiB limit ({encoded_len} bytes > {MAX_PAYLOAD_BYTES})",
        )
    try:
        req = json.loads(raw_line)
    except json.JSONDecodeError as exc:
        return _jsonrpc_error(None, -32700, f"Parse error: {exc}")

    if not isinstance(req, dict) or req.get("jsonrpc") != "2.0":
        return _jsonrpc_error(None, -32600, "Invalid JSON-RPC 2.0 request")

    req_id = req.get("id")
    method = req.get("method")
    params = req.get("params") or {}
    if not isinstance(method, str):
        return _jsonrpc_error(req_id, -32600, "Missing method name")

    if req_id is None and method.startswith("notifications/"):
        return None

    if method == "initialize":
        return _jsonrpc_result(
            req_id,
            {
                "protocolVersion": MCP_PROTOCOL_VERSION,
                "capabilities": {"tools": {"listChanged": False}},
                "serverInfo": {"name": SERVER_NAME, "version": SERVER_VERSION},
            },
        )

    if method == "ping":
        return _jsonrpc_result(req_id, {})

    if method == "tools/list":
        return _jsonrpc_result(req_id, {"tools": TOOLS})

    if method == "tools/call":
        if not isinstance(params, dict):
            return _jsonrpc_error(req_id, -32602, "params must be an object")
        tool_name = params.get("name")
        arguments = params.get("arguments") or {}
        if not isinstance(tool_name, str) or not isinstance(arguments, dict):
            return _jsonrpc_error(req_id, -32602, "Invalid tool name or arguments")
        try:
            res = _dispatch_tool(tool_name, arguments)
            return _jsonrpc_result(req_id, res)
        except KeyError:
            return _jsonrpc_error(req_id, -32602, f"Unknown tool: {tool_name}")

    return _jsonrpc_error(req_id, -32601, f"Method not found: {method}")


def serve_stdio(stdin: TextIO | None = None, stdout: TextIO | None = None) -> int:
    """Run blocking stdio JSON-RPC 2.0 loop."""
    in_stream = stdin or sys.stdin
    out_stream = stdout or sys.stdout
    for line in in_stream:
        stripped = line.strip()
        if not stripped:
            continue
        response = handle_raw_line(stripped)
        if response is not None:
            out_stream.write(json.dumps(response, separators=(",", ":")) + "\n")
            out_stream.flush()
    return 0


def main() -> int:
    """MCP server entrypoint."""
    return serve_stdio()


if __name__ == "__main__":
    raise SystemExit(main())
