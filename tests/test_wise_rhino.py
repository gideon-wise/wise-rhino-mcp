"""End-to-end tests without Rhino: fake RhinoCommon, the real listener, the real MCP server."""
import io
import json
import os
import socket
import sys
import tempfile
import time
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path[:0] = [os.path.join(HERE, "fake"), os.path.join(ROOT, "rhino"), os.path.join(ROOT, "server")]

HOME = tempfile.mkdtemp()
os.environ["HOME"] = HOME
os.environ["USERPROFILE"] = HOME
with socket.socket() as s:
    s.bind(("127.0.0.1", 0))
    os.environ["WISE_RHINO_PORT"] = str(s.getsockname()[1])

import wise_listener  # noqa: E402
import wise_rhino_mcp as mcp  # noqa: E402

mcp.TOKEN_FILE = wise_listener.TOKEN_FILE


def rpc(method, params=None, mid=1):
    return mcp.handle({"jsonrpc": "2.0", "id": mid, "method": method, "params": params or {}})


def tool(name, **args):
    res = rpc("tools/call", {"name": name, "arguments": args})["result"]
    return res, json.loads(res["content"][0]["text"]) if not res["isError"] or res["content"][0]["text"].startswith("{") else res["content"][0]["text"]


class WiseRhinoTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        wise_listener.start()
        time.sleep(0.2)

    @classmethod
    def tearDownClass(cls):
        wise_listener.stop()

    def test_protocol(self):
        init = rpc("initialize", {"protocolVersion": "2025-06-18"})["result"]
        self.assertEqual(init["serverInfo"]["name"], "wise-rhino")
        self.assertIn("tools", init["capabilities"])
        self.assertIsNone(mcp.handle({"jsonrpc": "2.0", "method": "notifications/initialized"}))
        names = [t["name"] for t in rpc("tools/list")["result"]["tools"]]
        self.assertEqual(len(names), 6)
        self.assertEqual(rpc("nope")["error"]["code"], -32601)

    def test_ping_and_python(self):
        res, body = tool("rhino_ping")
        self.assertFalse(res["isError"])
        self.assertEqual(body["info"]["units"], "Meters")
        res, body = tool("rhino_run_python", code="print('hi')\nresult = {'n': 2 + 3}")
        self.assertEqual(body["output"].strip(), "hi")
        self.assertEqual(body["result"], {"n": 5})

    def test_error_is_reported_not_raised(self):
        res, body = tool("rhino_run_python", code="1/0")
        self.assertTrue(res["isError"])
        self.assertIn("ZeroDivisionError", body["error"])

    def test_file_with_spaces_and_save_copy(self):
        d = tempfile.mkdtemp(prefix="with space ")
        f = os.path.join(d, "stage one.py")
        open(f, "w").write("print('stage ran')")
        res, body = tool("rhino_run_file", path=f)
        self.assertIn("stage ran", body["output"])
        target = os.path.join(d, "copy.3dm")
        res, body = tool("rhino_save_copy", path=target)
        self.assertTrue(body["saved"])
        res, body = tool("rhino_save_copy", path=target)
        self.assertTrue(res["isError"])  # refuses to overwrite

    def test_timeout_returns_id_then_result(self):
        res, body = tool("rhino_run_python", code="import time\ntime.sleep(1.5)\nprint('late')", timeout=0.2)
        self.assertEqual(body["state"], "running")
        time.sleep(2)
        res, body = tool("rhino_get_result", id=body["id"])
        self.assertIn("late", body["output"])

    def test_bad_token_refused(self):
        real = mcp._token
        mcp._token = lambda: "wrong"
        try:
            res = rpc("tools/call", {"name": "rhino_ping", "arguments": {}})["result"]
        finally:
            mcp._token = real
        self.assertTrue(res["isError"])
        self.assertIn("refused the token", res["content"][0]["text"])

    def test_stdio_loop(self):
        inp = io.StringIO(json.dumps({"jsonrpc": "2.0", "id": 7, "method": "tools/list"}) + "\nnot json\n")
        out = io.StringIO()
        mcp.serve(inp, out)
        lines = [json.loads(l) for l in out.getvalue().splitlines()]
        self.assertEqual(lines[0]["id"], 7)
        self.assertEqual(lines[1]["error"]["code"], -32700)


if __name__ == "__main__":
    unittest.main()
