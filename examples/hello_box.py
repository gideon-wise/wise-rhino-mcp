#! python3
"""Example job: add a 1 m box on its own layer and report its id. Run with rhino_run_file."""
import Rhino
import scriptcontext as sc

import rhinoscriptsyntax as rs

if not rs.IsLayer("WiseRhino_test"):
    rs.AddLayer("WiseRhino_test")
layer = sc.doc.Layers.FindByFullPath("WiseRhino_test", -1)
attrs = Rhino.DocObjects.ObjectAttributes()
attrs.LayerIndex = layer
box = Rhino.Geometry.Box(Rhino.Geometry.Plane.WorldXY, Rhino.Geometry.Interval(0, 1), Rhino.Geometry.Interval(0, 1), Rhino.Geometry.Interval(0, 1))
oid = sc.doc.Objects.AddBox(box, attrs)
sc.doc.Views.Redraw()
result = {"added": str(oid), "layer": "WiseRhino_test"}
print("added a 1 m box on layer WiseRhino_test")
