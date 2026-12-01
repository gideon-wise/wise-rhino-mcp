#! python3
"""Self-test inside Rhino: calls the listener from a background thread, the way the MCP server does,
and writes the result to ~/.wise-rhino/self_test.json and the command line. Run after start_listener.py."""
import json, os, threading, urllib.request

HOME = os.path.join(os.path.expanduser("~"), ".wise-rhino")
PORT = int(os.environ.get("WISE_RHINO_PORT", "9655"))


def probe():
    out = {}
    try:
        token = open(os.path.join(HOME, "token")).read().strip()
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        for kind, body in (("ping", {}), ("python", {"code": "result = 6 * 7", "timeout": 20})):
            req = urllib.request.Request("http://127.0.0.1:%d/%s" % (PORT, kind), data=json.dumps(body).encode(), method="POST")
            req.add_header("X-Token", token)
            with opener.open(req, timeout=30) as r:
                out[kind] = json.loads(r.read().decode())
        out["passed"] = out["python"].get("result") == 42
    except Exception as e:
        out["passed"] = False
        out["error"] = repr(e)
    with open(os.path.join(HOME, "self_test.json"), "w") as f:
        json.dump(out, f, indent=1)
    _report(out)


def _report(out):
    """Write the verdict on Rhino's command line, from the UI thread."""
    try:
        import Rhino
        import System

        if out.get("passed"):
            info = out["ping"].get("info", {})
            msg = "WiseRhino self-test PASSED: Rhino %s, %s, %s, %s objects, ran Python and got 42" % (
                info.get("rhino"), info.get("document"), info.get("units"), info.get("objects"))
        else:
            msg = "WiseRhino self-test FAILED: %s" % out.get("error", out)
        Rhino.RhinoApp.InvokeOnUiThread(System.Action(lambda: Rhino.RhinoApp.WriteLine(msg)))
    except Exception:
        pass


threading.Thread(target=probe, daemon=True).start()
print("WiseRhino self-test started. Result in %s" % os.path.join(HOME, "self_test.json"))
