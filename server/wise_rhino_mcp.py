#!/usr/bin/env python3
"""WiseRhino MCP server: connects an AI app (Claude Code, Claude Desktop, Cursor) to Rhino.

Standard library only. No packages to install and no internet needed: it talks to the
WiseRhino listener inside Rhino over 127.0.0.1, and to the AI app over stdio (MCP, JSON-RPC 2.0).

    python wise_rhino_mcp.py            run as an MCP server (your AI app starts it)
    python wise_rhino_mcp.py --check    test the connection to Rhino and exit
"""
import json
import os
import sys
import urllib.error
import urllib.request

VERSION = "1.0.0"
HOST = "127.0.0.1"
PORT = int(os.environ.get("WISE_RHINO_PORT", "9655"))
TOKEN_FILE = os.path.join(os.path.expanduser("~"), ".wise-rhino", "token")
PROTOCOL = "2025-06-18"

TOOLS = [
    {
        "name": "rhino_ping",
        "description": "Check the connection and read the open document: Rhino version, document name and path, units, tolerance, object count. Call this first.",
        "inputSchema": {"type": "object", "properties": {}},
    },
    {
        "name": "rhino_run_python",
        "description": (
            "Run Python 3 code inside Rhino on its UI thread. Rhino, scriptcontext (as sc) and rhinoscriptsyntax can be imported. "
            "print() output is returned. Set a variable named result to return structured data. "
            "If the call times out the code keeps running in Rhino: that is not a failure, fetch it with rhino_get_result. "
            "Never resend a script that changes the model just because it timed out."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "code": {"type": "string", "description": "Python 3 source to run in Rhino."},
                "timeout": {"type": "number", "description": "Seconds to wait before returning a job id (default 60, max 600)."},
            },
            "required": ["code"],
        },
    },
    {
        "name": "rhino_run_file",
        "description": "Run a Python file inside Rhino (for stage scripts kept on disk). Same rules as rhino_run_python. The path may contain spaces.",
        "inputSchema": {
            "type": "object",
            "properties": {"path": {"type": "string"}, "timeout": {"type": "number"}},
            "required": ["path"],
        },
    },
    {
        "name": "rhino_get_result",
        "description": "Fetch the result of a job that was still running when its call returned.",
        "inputSchema": {"type": "object", "properties": {"id": {"type": "string"}}, "required": ["id"]},
    },
    {
        "name": "rhino_capture_view",
        "description": "Save a PNG of a viewport or named view, without grid or axes. Use it for checks at gates, not on every step.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "path": {"type": "string", "description": "Where to save the PNG."},
                "view": {"type": "string", "description": "Viewport name or named view. Default: the active view."},
                "width": {"type": "integer"},
                "height": {"type": "integer"},
                "transparent": {"type": "boolean"},
            },
            "required": ["path"],
        },
    },
    {
        "name": "rhino_save_copy",
        "description": "Save a copy of the open document to a new file. The open document keeps its own file. Refuses to overwrite unless overwrite is true.",
        "inputSchema": {
            "type": "object",
            "properties": {"path": {"type": "string"}, "overwrite": {"type": "boolean"}},
            "required": ["path"],
        },
    },
]

ROUTES = {
    "rhino_ping": ("POST", "/ping"),
    "rhino_run_python": ("POST", "/python"),
    "rhino_run_file": ("POST", "/file"),
    "rhino_capture_view": ("POST", "/capture"),
    "rhino_save_copy": ("POST", "/save_copy"),
}


class RhinoError(Exception):
    pass


def _token():
    try:
        with open(TOKEN_FILE) as f:
            return f.read().strip()
    except OSError:
        raise RhinoError(
            "No token at %s. Start the listener in Rhino first: _-RunPythonScript <WiseRhino folder>/rhino/start_listener.py" % TOKEN_FILE
        )


def call_rhino(method, path, body=None, timeout=60.0):
    data = json.dumps(body or {}).encode("utf-8") if method == "POST" else None
    req = urllib.request.Request("http://%s:%d%s" % (HOST, PORT, path), data=data, method=method)
    req.add_header("X-Token", _token())
    req.add_header("Content-Type", "application/json")
    # No proxy: this traffic never leaves the computer.
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    try:
        with opener.open(req, timeout=timeout + 10) as r:
            return json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        try:
            detail = json.loads(e.read().decode("utf-8")).get("error", "")
        except Exception:
            detail = ""
        if e.code == 401:
            raise RhinoError("Rhino refused the token. Stop and start the listener in Rhino, then try again. " + detail)
        raise RhinoError("Rhino listener error %d: %s" % (e.code, detail))
    except (urllib.error.URLError, ConnectionError, TimeoutError) as e:
        raise RhinoError(
            "Can't reach Rhino on %s:%d (%s). Is Rhino open and the listener started? In Rhino: _-RunPythonScript <WiseRhino folder>/rhino/start_listener.py"
            % (HOST, PORT, getattr(e, "reason", e))
        )


def run_tool(name, args):
    if name == "rhino_get_result":
        return call_rhino("GET", "/result/" + str(args["id"]))
    if name not in ROUTES:
        raise RhinoError("Unknown tool: " + name)
    method, path = ROUTES[name]
    timeout = float(args.get("timeout", 60))
    return call_rhino(method, path, args, timeout=timeout)


def handle(msg):
    """One JSON-RPC message in, one response out (None for notifications)."""
    mid = msg.get("id")
    method = msg.get("method", "")
    if mid is None:  # notification, e.g. notifications/initialized
        return None
    if method == "initialize":
        asked = (msg.get("params") or {}).get("protocolVersion") or PROTOCOL
        return {"jsonrpc": "2.0", "id": mid, "result": {
            "protocolVersion": asked,
            "capabilities": {"tools": {}},
            "serverInfo": {"name": "wise-rhino", "version": VERSION},
            "instructions": "Rhino tools. Call rhino_ping first. Code runs in Rhino on its UI thread. A timeout is not a failure: use rhino_get_result.",
        }}
    if method == "ping":
        return {"jsonrpc": "2.0", "id": mid, "result": {}}
    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": mid, "result": {"tools": TOOLS}}
    if method == "tools/call":
        p = msg.get("params") or {}
        try:
            res = run_tool(p.get("name", ""), p.get("arguments") or {})
            failed = res.get("ok") is False
            return {"jsonrpc": "2.0", "id": mid, "result": {
                "content": [{"type": "text", "text": json.dumps(res, indent=1)}], "isError": failed}}
        except (RhinoError, KeyError, ValueError) as e:
            return {"jsonrpc": "2.0", "id": mid, "result": {
                "content": [{"type": "text", "text": str(e)}], "isError": True}}
    return {"jsonrpc": "2.0", "id": mid, "error": {"code": -32601, "message": "Method not found: " + method}}


def serve(stdin=sys.stdin, stdout=sys.stdout):
    for line in stdin:
        line = line.strip()
        if not line:
            continue
        try:
            msg = json.loads(line)
        except ValueError:
            out = {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "Parse error"}}
        else:
            out = handle(msg)
        if out is not None:
            stdout.write(json.dumps(out) + "\n")
            stdout.flush()


def check():
    try:
        info = call_rhino("POST", "/ping", {}, timeout=10)
    except RhinoError as e:
        print("NOT CONNECTED: " + str(e))
        return 1
    print("CONNECTED: " + json.dumps(info.get("info", info), indent=1))
    return 0


if __name__ == "__main__":
    if "--check" in sys.argv:
        sys.exit(check())
    if "--version" in sys.argv:
        print(VERSION)
        sys.exit(0)
    serve()
