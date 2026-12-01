#! python3
"""Start the WiseRhino listener. In Rhino: _-RunPythonScript "<path to this file>" """
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import wise_listener
wise_listener.start()
