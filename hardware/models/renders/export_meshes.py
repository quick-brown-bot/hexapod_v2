"""Export the robot assembly and cover v7 to STL for shot.py. Run with FreeCADCmd (see README.md); models are only read."""
import json, os
import FreeCAD as App, MeshPart

HERE = os.path.dirname(os.path.abspath(__file__))
MODELS = os.path.dirname(HERE)
OUT = os.path.join(HERE, "cache", "mesh")
SOURCES = [("hexapod_v2_assembly.FCStd", False), (os.path.join("cover", "v7", "hexapod_v2_cover_v7.FCStd"), True)]

os.makedirs(OUT, exist_ok=True)
manifest = []
for path, cover in SOURCES:
    doc = App.openDocument(os.path.join(MODELS, path))
    for o in doc.Objects:
        s = getattr(o, "Shape", None)
        if o.TypeId == "App::DocumentObjectGroup" or not s or s.isNull():
            continue
        name = ("Cover_" if cover else "") + o.Name
        MeshPart.meshFromShape(Shape=s, LinearDeflection=0.04, AngularDeflection=0.2, Relative=False).write(os.path.join(OUT, name + ".stl"))
        manifest.append({"name": name, "kind": "cover" if cover else o.Kind})
with open(os.path.join(HERE, "cache", "manifest.json"), "w") as f:
    json.dump(manifest, f, indent=1)
print("exported %d parts" % len(manifest))
