"""Build the cube view navigator for SolidCraft's Custom View Navigator.

Writes, into dist/:
  cube-navigator.solidcraft-profile.json  a settings profile: the cube, Custom style, Modeled
                                          colours and "frame the model" on a navigator click
  cube-navigator.step                     the cube as a 50 mm solid, labels engraved, faces coloured, to make
                                          the .sc design from
  preview.png                             four views of the snapshot, drawn here

The cube has all 12 edges and 8 corners cut, so it has 26 flat faces and 26 view directions.
SolidCraft looks straight at whichever flat face is clicked. Labels are separate faces in the same
plane as their side, so clicking a label gives that side's view.

Run with the cad venv:  cadpython scripts/make_cube.py [--font PATH] [--chamfer 0.36]
"""

import argparse
import json
import math
from pathlib import Path

from build123d import Align, Box, GeomType, Plane, Text, Vector, chamfer, extrude

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_FONT = "/config/.local/chrome-libs/root/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"

# SolidCraft's world frame (Z up): the Front view looks along +Y, so the Front side faces -Y; the
# Left view looks along +X, so the Left side faces -X. `right` is the screen's right in that view.
SIDES = [
    # label,   outward normal, screen right
    ("FRONT", (0, -1, 0), (1, 0, 0)),
    ("BACK", (0, 1, 0), (-1, 0, 0)),
    ("RIGHT", (1, 0, 0), (0, 1, 0)),
    ("LEFT", (-1, 0, 0), (0, -1, 0)),
    ("TOP", (0, 0, 1), (1, 0, 0)),
    ("BOTTOM", (0, 0, -1), (1, 0, 0)),
]

# Axis tints that keep white labels readable (WCAG contrast >= 4.5:1 against white).
AXIS_COLOURS = {0: (192, 57, 43), 1: (36, 122, 62), 2: (44, 100, 180)}
EDGE_COLOUR = (201, 205, 211)
CORNER_COLOUR = (174, 179, 186)
LABEL_COLOUR = (255, 255, 255)

UNIT = 10_000  # stored units per half side (view_gizmo.rs `UNIT`)
MAX_TRIANGLES = 10_000  # view_gizmo.rs `MAX_TRIANGLES`


def classify(normal):
    """'side', 'edge' or 'corner', by how many axes the face's normal leans along."""
    leaning = sum(abs(c) > 0.2 for c in normal)
    return {1: "side", 2: "edge", 3: "corner"}[leaning]


def build(font: str, cut: float, text_width: float):
    solid = chamfer(Box(2, 2, 2).edges(), length=cut)
    faces = solid.faces()
    assert len(faces) == 26, f"expected 26 faces, got {len(faces)}"

    # One font size for every label: the size at which the longest fits `text_width`.
    probe = 1.0
    widest = max(Text(s[0], probe, font_path=font).bounding_box().size.X for s in SIDES)
    size = probe * text_width / widest

    regions = []  # (kind, normal, faces, colour)
    sides, edges, corners = [], [], []
    for f in faces:
        n = f.normal_at(f.center())
        n = (round(n.X, 6), round(n.Y, 6), round(n.Z, 6))
        {"side": sides, "edge": edges, "corner": corners}[classify(n)].append((f, n))

    labels = []
    for label, normal, right in SIDES:
        face, n = next((f, n) for f, n in sides if all(abs(a - b) < 1e-6 for a, b in zip(n, normal)))
        plane = Plane(origin=Vector(*normal), x_dir=Vector(*right), z_dir=Vector(*normal))
        text = plane * Text(label, size, font_path=font, align=(Align.CENTER, Align.CENTER))
        letters = text.faces()
        background = face.cut(*letters).faces()
        axis = next(i for i, c in enumerate(normal) if c)
        regions.append(("side", normal, background, AXIS_COLOURS[axis]))
        labels.append(("label", normal, letters, LABEL_COLOUR))
    regions += [("edge", n, [f], EDGE_COLOUR) for f, n in edges]
    regions += [("corner", n, [f], CORNER_COLOUR) for f, n in corners]
    regions += labels
    return solid, regions, size


def tessellate(regions, tolerance: float):
    """Triangles per region as (points, face id), wound to face outward."""
    tris = []
    for fid, (_, normal, faces, _) in enumerate(regions):
        for face in faces:
            verts, triangles = face.tessellate(tolerance, 0.2)
            for a, b, c in triangles:
                p = [verts[a], verts[b], verts[c]]
                cross = (p[1] - p[0]).cross(p[2] - p[0])
                if cross.length < 1e-12:
                    continue
                if cross.dot(Vector(*normal)) < 0:
                    p = [p[0], p[2], p[1]]
                tris.append(([(v.X, v.Y, v.Z) for v in p], fid))
    return tris


def snapshot(name, regions, tris, solid):
    """The `view_gizmo` value SolidCraft stores (view_gizmo.rs `snapshot`)."""
    q = lambda p: tuple(max(-UNIT, min(UNIT, round(c * UNIT))) for c in p)
    index, v, t, f = {}, [], [], []
    for pts, fid in tris:
        a, b, c = (q(p) for p in pts)
        # A sliver that collapses to a line in the stored units has no direction to look from.
        u, w = [b[i] - a[i] for i in range(3)], [c[i] - a[i] for i in range(3)]
        if not any((u[1] * w[2] - u[2] * w[1], u[2] * w[0] - u[0] * w[2], u[0] * w[1] - u[1] * w[0])):
            continue
        for k in (a, b, c):
            if k not in index:
                index[k] = len(index)
                v.extend(k)
            t.append(index[k])
        f.append(fid)
    assert len(index) < 65535, "too many points for 16-bit indices"
    assert len(f) <= MAX_TRIANGLES, f"{len(f)} triangles; SolidCraft takes at most {MAX_TRIANGLES}"

    # The solid's own edges, each with the two regions it bounds, so the cube is outlined.
    def region_of(face):
        n = face.normal_at(face.center())
        for fid, (kind, normal, _, _) in enumerate(regions):
            if kind != "label" and math.dist(normal, (n.X, n.Y, n.Z)) < 1e-4:
                return fid
        raise ValueError("face without a region")

    owners = {}
    for face in solid.faces():
        fid = region_of(face)
        for edge in face.edges():
            key = tuple(sorted([q(edge.start_point()), q(edge.end_point())]))
            owners.setdefault(key, []).append(fid)
    e, en, ef = [], [], []
    for (a, b), fids in owners.items():
        e.extend(a + b)
        en.append(2)
        ef.extend((fids + [65535, 65535])[:2])
    fc = [[fid, *colour] for fid, (_, _, _, colour) in enumerate(regions)]
    return {"name": name, "v": v, "t": t, "f": f, "e": e, "en": en, "ef": ef, "c": list(EDGE_COLOUR), "fc": fc}


def profile(snap):
    return {
        "format": "solidcraft-profile/1",
        "name": "Cube navigator",
        "preferences": {"navigator_style": "custom", "navigator_fit": True},
        "view_navigator": {"texture": "modeled", "arrows": True, "home": True},
        "view_gizmo": snap,
    }


def write_step(font: str, size: float, cut: float, depth: float, side_mm: float, path: Path):
    """The cube as a solid with the labels engraved, its faces in the navigator's colours.

    SolidCraft joins faces that lie in one plane into one face, so labels printed flat on a side
    would lose their colour in a design. Engraved, each letter's floor is a face of its own,
    parallel to its side: clicking it still looks straight at that side.
    """
    from OCP.IFSelect import IFSelect_RetDone
    from OCP.Quantity import Quantity_Color, Quantity_TOC_sRGB
    from OCP.STEPCAFControl import STEPCAFControl_Writer
    from OCP.STEPControl import STEPControl_AsIs
    from OCP.TCollection import TCollection_ExtendedString
    from OCP.TDocStd import TDocStd_Document
    from OCP.XCAFDoc import XCAFDoc_ColorSurf, XCAFDoc_DocumentTool

    solid = chamfer(Box(2, 2, 2).edges(), length=cut)
    for label, normal, right in SIDES:
        plane = Plane(origin=Vector(*normal), x_dir=Vector(*right), z_dir=Vector(*normal))
        text = plane * Text(label, size, font_path=font, align=(Align.CENTER, Align.CENTER))
        solid = solid - extrude(text, amount=depth, dir=-Vector(*normal))

    def colour(face):
        c = face.center()
        c = (c.X, c.Y, c.Z)
        if face.geom_type == GeomType.PLANE:
            n = face.normal_at(face.center())
            n = (n.X, n.Y, n.Z)
            kind = classify(n)
            if kind == "side":
                axis = max(range(3), key=lambda i: abs(n[i]))
                if abs(abs(c[axis]) - 1) < 1e-6:
                    return AXIS_COLOURS[axis]
                return LABEL_COLOUR  # a letter's floor
            if max(abs(x) for x in c) < 1 - depth - 1e-6:
                return EDGE_COLOUR if kind == "edge" else CORNER_COLOUR
        return LABEL_COLOUR  # a letter's wall

    doc = TDocStd_Document(TCollection_ExtendedString("XmlOcaf"))
    shapes = XCAFDoc_DocumentTool.ShapeTool_s(doc.Main())
    colours = XCAFDoc_DocumentTool.ColorTool_s(doc.Main())
    scaled = solid.scale(side_mm / 2)
    root = shapes.AddShape(scaled.wrapped, False)
    for face, original in zip(scaled.faces(), solid.faces()):
        label = shapes.AddSubShape(root, face.wrapped)
        if not label.IsNull():
            rgb = Quantity_Color(*(x / 255 for x in colour(original)), Quantity_TOC_sRGB)
            colours.SetColor(label, rgb, XCAFDoc_ColorSurf)
    writer = STEPCAFControl_Writer()
    writer.SetColorMode(True)
    writer.Transfer(doc, STEPControl_AsIs)
    assert writer.Write(str(path)) == IFSelect_RetDone, "STEP write failed"


def preview(snap, path: Path, cover: Path):
    """Pictures of the stored snapshot, drawn here with matplotlib (painter's order): four views
    side by side, and a 1200 x 900 cover (the iso view) for the Workshop."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from mpl_toolkits.mplot3d.art3d import Poly3DCollection

    pts = [tuple(c / UNIT for c in snap["v"][i : i + 3]) for i in range(0, len(snap["v"]), 3)]
    colours = {e[0]: tuple(c / 255 for c in e[1:]) for e in snap["fc"]}
    labels = {fid for fid, *_ in snap["fc"] if tuple(_) == LABEL_COLOUR}
    polys, cols = [], []
    for i, fid in enumerate(snap["f"]):
        tri = [pts[j] for j in snap["t"][3 * i : 3 * i + 3]]
        if fid in labels:  # lift labels off their side so the painter's sort keeps them on top
            a, b, c = (Vector(*p) for p in tri)
            n = (b - a).cross(c - a).normalized() * 0.004
            tri = [tuple(Vector(*p) + n) for p in tri]
        polys.append(tri)
        cols.append(colours[fid])
    views = [("iso", 30, -60), ("front", 0, -90), ("top", 90, -90), ("right/back corner", 25, 45)]
    fig = plt.figure(figsize=(12, 3.4))
    for k, (title, elev, azim) in enumerate(views):
        ax = fig.add_subplot(1, 4, k + 1, projection="3d")
        ax.add_collection3d(Poly3DCollection(polys, facecolors=cols, edgecolors=cols, linewidths=0.4, antialiased=False))
        ax.set_xlim(-1, 1), ax.set_ylim(-1, 1), ax.set_zlim(-1, 1)
        ax.set_box_aspect((1, 1, 1))
        ax.view_init(elev=elev, azim=azim)
        ax.set_axis_off()
        ax.set_title(title)
    fig.savefig(path, dpi=110, bbox_inches="tight")
    plt.close(fig)

    fig = plt.figure(figsize=(12, 9), dpi=100)
    ax = fig.add_axes((0, 0, 1, 1), projection="3d")
    ax.add_collection3d(Poly3DCollection(polys, facecolors=cols, edgecolors=cols, linewidths=0.4, antialiased=False))
    ax.set_xlim(-1, 1), ax.set_ylim(-1, 1), ax.set_zlim(-1, 1)
    ax.set_box_aspect((1, 1, 1), zoom=1.1)
    ax.set_facecolor("#e9ecef")
    ax.view_init(elev=28, azim=-58)
    ax.set_axis_off()
    fig.savefig(cover, dpi=100, facecolor="#e9ecef")
    plt.close(fig)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--font", default=DEFAULT_FONT, help="TrueType font for the labels")
    ap.add_argument("--chamfer", type=float, default=0.36, help="edge cut on a cube 2 across")
    ap.add_argument("--text-width", type=float, default=1.08, help="width of the longest label")
    ap.add_argument("--tolerance", type=float, default=0.002)
    ap.add_argument("--engrave", type=float, default=0.03, help="label depth in the STEP, on a cube 2 across")
    ap.add_argument("--side-mm", type=float, default=50.0, help="size of the cube in the STEP")
    ap.add_argument("--out", type=Path, default=ROOT / "dist")
    a = ap.parse_args()

    solid, regions, size = build(a.font, a.chamfer, a.text_width)
    tris = tessellate(regions, a.tolerance)
    snap = snapshot("Cube navigator", regions, tris, solid)
    a.out.mkdir(parents=True, exist_ok=True)
    (a.out / "cube-navigator.solidcraft-profile.json").write_text(json.dumps(profile(snap), separators=(",", ":")) + "\n")
    write_step(a.font, size, a.chamfer, a.engrave, a.side_mm, a.out / "cube-navigator.step")
    preview(snap, a.out / "preview.png", a.out / "cover.png")
    print(f"label size {size:.3f}, {len(snap['f'])} triangles, {len(snap['v']) // 3} points, {len(regions)} faces")


if __name__ == "__main__":
    main()
