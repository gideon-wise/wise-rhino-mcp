"""Minimal stand-in for RhinoCommon so the listener can be tested without Rhino."""
import threading


class _Event(object):
    def __init__(self):
        self.handlers = []

    def __iadd__(self, h):
        self.handlers.append(h)
        return self

    def __isub__(self, h):
        self.handlers.remove(h)
        return self


class RhinoApp(object):
    Version = "8.18-fake"
    Idle = _Event()

    @staticmethod
    def InvokeOnUiThread(action):
        threading.Thread(target=action).start()


class _FileIO(object):
    class FileWriteOptions(object):
        UpdateDocumentPath = True
        SuppressAllInput = False


FileIO = _FileIO
