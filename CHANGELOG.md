# Changelog

## 1.0.0 (1 Dec 2026)
- Listener inside Rhino on 127.0.0.1 with a private token. Jobs run one at a time on Rhino's UI thread.
- MCP server (standard library only) with six tools: `rhino_ping`, `rhino_run_python`, `rhino_run_file`, `rhino_get_result`, `rhino_capture_view`, `rhino_save_copy`.
- `--check` and `--version` flags. Ignores proxy settings so traffic never leaves the computer.
- `self_test.py` checks the whole path inside Rhino and reports on Rhino's command line. Passed live in Rhino 8.18 on Windows 11.
- Tests run the real listener and server against a stand-in for Rhino.
