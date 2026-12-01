# WiseRhino MCP

Connect an AI app (Claude Code, Claude Desktop, Cursor) to Rhino on your own computer.

- **Works offline.** Rhino never talks to the internet. The AI app talks to a small server on your machine, and that server talks to Rhino over `127.0.0.1` only. You can keep Rhino blocked in your firewall.
- **Nothing to install.** Plain Python 3 and three script files. No packages, no compiled plug-in, no account, no API key.
- **Safe by default.** Local connections only, a private token, one job at a time on Rhino's own thread, and saving a copy never overwrites a file.

Made for [WiseStack](https://github.com/gideon-wise/wisestack), and works with any MCP client.

## How it works

```
AI app  ──stdio──►  wise_rhino_mcp.py  ──127.0.0.1:9655 + token──►  listener inside Rhino  ──►  your model
(Claude, Cursor)     (MCP server, on your PC)                          (started from Rhino)
```

## What you need

| Item | Version | Notes |
|---|---|---|
| Rhino | 8 or newer, Windows or Mac | Uses Rhino's built-in Python 3 |
| Python | 3.9 or newer | Only to run the MCP server. Standard library only |
| An MCP client | Claude Code, Claude Desktop, Cursor or similar | The only part that needs the internet, because the AI runs there |

## Install (about 5 minutes)

| Step | Do this | Check |
|---|---|---|
| 1. Get the files | Download this repo as a ZIP and unzip it to a folder **without spaces**, e.g. `C:\WiseRhino` or `~/WiseRhino`. Or `git clone https://github.com/gideon-wise/wise-rhino-mcp C:\WiseRhino` | The folder holds `rhino\`, `server\`, `README.md` |
| 2. Start the listener in Rhino | Type at Rhino's command line: `_-RunPythonScript C:\WiseRhino\rhino\start_listener.py` | Rhino prints `WiseRhino listener running on 127.0.0.1:9655` |
| 3. Test it inside Rhino | `_-RunPythonScript C:\WiseRhino\rhino\self_test.py`, then open `~/.wise-rhino/self_test.json` | It says `"passed": true` |
| 4. Test it from outside Rhino | In a terminal: `python C:\WiseRhino\server\wise_rhino_mcp.py --check` | It prints `CONNECTED` with your document name and units |
| 5. Connect your AI app | Pick your app in the next table | The app lists the `rhino_*` tools |

The first start creates a private token in `~/.wise-rhino/token` (on Windows `C:\Users\<you>\.wise-rhino\token`). The MCP server reads it from there. Never share it.

## Connect your AI app

| App | How |
|---|---|
| Claude Code | `claude mcp add wise-rhino -- python C:\WiseRhino\server\wise_rhino_mcp.py` |
| Claude Desktop | Settings > Developer > Edit Config. Add the block below to `claude_desktop_config.json`, then restart Claude |
| Cursor | Add the same block to `~/.cursor/mcp.json` |
| Other MCP clients | Command `python`, argument `<folder>/server/wise_rhino_mcp.py`, transport stdio |

```json
{
  "mcpServers": {
    "wise-rhino": {
      "command": "python",
      "args": ["C:\\WiseRhino\\server\\wise_rhino_mcp.py"]
    }
  }
}
```

On a Mac, use `python3` and `/Users/<you>/WiseRhino/server/wise_rhino_mcp.py`. If `python` isn't found, give the full path to it, e.g. `C:\\Python312\\python.exe`.

## Start the listener with Rhino every time (optional)

| Rhino | Setting |
|---|---|
| Windows | Tools > Options > General > Command lists > "Run these commands every time Rhino starts": `_-RunPythonScript C:\WiseRhino\rhino\start_listener.py` |
| Mac | Rhino > Settings > General, in the box of commands to run at startup: `_-RunPythonScript /Users/<you>/WiseRhino/rhino/start_listener.py` |

## Tools your AI app gets

| Tool | What it does |
|---|---|
| `rhino_ping` | Rhino version, document name and path, units, tolerance, object count. Call it first |
| `rhino_run_python` | Runs Python 3 inside Rhino and returns what it prints. Set a variable called `result` to return data |
| `rhino_run_file` | Runs a Python file inside Rhino. Paths with spaces are fine |
| `rhino_get_result` | Fetches the result of a job that was still running when its call returned |
| `rhino_capture_view` | Saves a PNG of a viewport or named view, without grid or axes |
| `rhino_save_copy` | Saves a copy of the open model to a new file. The open model keeps its own file. Won't overwrite unless told to |

## Everyday commands

| Task | Command |
|---|---|
| Start the listener | `_-RunPythonScript C:\WiseRhino\rhino\start_listener.py` (in Rhino) |
| Stop the listener | `_-RunPythonScript C:\WiseRhino\rhino\stop_listener.py` (in Rhino) |
| Check the connection | `python C:\WiseRhino\server\wise_rhino_mcp.py --check` |
| Try a first job | Ask your AI app: "Run `C:\WiseRhino\examples\hello_box.py` in Rhino". It adds a 1 m box on the layer `WiseRhino_test` |
| Use another port | Set `WISE_RHINO_PORT` (default 9655) for both Rhino and the MCP server |
| Reset the token | Stop the listener, delete `~/.wise-rhino/token`, start the listener again |

## Troubleshooting

| You see | Do this |
|---|---|
| `Can't reach Rhino on 127.0.0.1:9655` | Rhino is closed or the listener isn't started. Run `start_listener.py` in Rhino |
| `No token at ...` | The listener has never been started on this computer. Start it once |
| `Rhino refused the token` | Stop and start the listener, then try again |
| A job returns `"state": "running"` | Not a failure. The job is still running in Rhino. Call `rhino_get_result` with its id. Don't resend a script that changes the model |
| The AI app shows no `rhino_*` tools | Check the path in your config, restart the app, and run `--check` in a terminal |
| Typed command with a path does nothing | Rhino's command line reads a space as Enter. Keep the WiseRhino folder in a path without spaces |
| Rhino shows "Not responding" | A long job is running on Rhino's thread. Wait. Big models can take minutes to snapshot or mesh |
| `Address already in use` | The listener is already running, or another app uses 9655. Use `WISE_RHINO_PORT` |

## Security and offline use

- The listener only accepts connections from `127.0.0.1` and only with the token. Nothing on your network or the internet can reach it.
- The MCP server ignores any proxy settings, so the traffic never leaves your computer.
- Rhino needs no internet access. A firewall rule that blocks Rhino from the internet doesn't affect it.
- Code the AI sends runs with your Rhino's permissions, like a script you run yourself. Work on a saved copy of important files, and use `rhino_save_copy` to keep checkpoints.

## Tested

- Automated tests run the real listener and the real MCP server against a stand-in for Rhino. They cover the MCP handshake, all six tools, errors, timeouts, paths with spaces, a wrong token and refusing to overwrite: `python -m unittest tests/test_wise_rhino.py`.
- Inside Rhino, `self_test.py` checks the same path end to end on your own machine.

MIT licence. Not affiliated with Robert McNeel & Associates. Rhino is a registered trademark of Robert McNeel & Associates.
