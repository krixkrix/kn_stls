"""Replacement drawer lock, with the broken corner of the head restored.

Modelled as it sits in use: X runs along the length from the rounded end (X = 0)
to the tongue tip, Y across the width, Z up from the flat underside. It is turned
onto its side for export, so the layers do not split the lip above the slot.
"""

import FreeCAD as App
import Part
from FreeCAD import Vector
import math
import os

doc = App.newDocument("drawer_lock")

# ----------------------------------------------------
# Parameters
# ----------------------------------------------------
# All dimensions in mm.

# Measured on the original
total_length = 35.5             # to the middle of the rounded end
width = 11.0                    # at the underside
width_top = 9.5                 # on top of the head; both walls tilt equally
low_height = 6.0                # part with the screw recess
head_height = 11.2
low_length = 16.3               # rounded end to foot of the slope
tongue_length = 9.0             # front face of the head to tongue tip
tongue_thickness_slot = 2.2     # also the height of the slot floor
tongue_thickness_tip = 1.4
slot_height = 7.0               # the lip gets the rest: 2.0 (measured 1.8)
slot_depth = 5.6                # front face of the head to deepest point
end_bulge = 1.0                 # rounded end: middle sticks out this much
recess_width = 6.0
recess_depth = 2.4              # flat floor
oblong_hole_width = 3.0
oblong_hole_length = 6.0
oblong_hole_x = 13.0            # centre, from the rounded end

# ESTIMATED from the photos
slope_length = 1.8              # horizontal; the flat head top gets the rest
tongue_side_step = 0.2          # tongue is narrower, on the -Y side only
recess_start = 1.6              # from the rounded end
recess_end = 17.0               # cuts slightly into the slope
round_hole_diameter = 3.0
round_hole_x = 5.5              # centre, from the rounded end
edge_radius = 0.5               # upper edges

# Export
export_dir = os.path.dirname(os.path.abspath(__file__))     # "" to skip the STL

eps = 1.0   # overshoot so cutters pass fully through the surfaces

head_front = total_length - tongue_length
slot_back = head_front - slot_depth
slot_radius = slot_height / 2


# ----------------------------------------------------
# Helpers
# ----------------------------------------------------

def side_prism(points, y0, y1):
    """Extrude an outline of (x, z) points across the width."""
    corners = [Vector(x, y0, z) for x, z in points]
    face = Part.Face(Part.makePolygon(corners + corners[:1]))
    return face.extrude(Vector(0, y1 - y0, 0))


def between_walls(shape, step=0):
    """Trim a shape to the two tilted side walls; step moves the -Y wall inwards."""
    y_top = width_top / 2
    corners = [Vector(-eps, *p) for p in (
        (-width / 2 + step, 0), (width / 2, 0),
        (y_top, head_height), (-y_top + step, head_height))]
    face = Part.Face(Part.makePolygon(corners + corners[:1]))
    return shape.common(face.extrude(Vector(total_length + 2 * eps, 0, 0)))


def slot_prism(x_centre, length, slot_width, z0, z1):
    """Vertical prism with round ends, on the centre line. Round if length == width."""
    r = slot_width / 2
    half = length / 2 - r
    shape = Part.makeCylinder(r, z1 - z0, Vector(x_centre - half, 0, z0))
    if half > 0:
        shape = shape.fuse(Part.makeCylinder(r, z1 - z0, Vector(x_centre + half, 0, z0)))
        shape = shape.fuse(Part.makeBox(
            2 * half, slot_width, z1 - z0, Vector(x_centre - half, -r, z0)))
    return shape.removeSplitter()


# ----------------------------------------------------
# Body
# ----------------------------------------------------

y = width / 2
body = side_prism([
    (0, 0),
    (head_front, 0),
    (head_front, head_height),
    (low_length + slope_length, head_height),
    (low_length, low_height),
    (0, low_height)], -y, y)

# Rounded end: an arc across the full width
end_radius = (y ** 2 + end_bulge ** 2) / (2 * end_bulge)
body = body.common(
    Part.makeCylinder(end_radius, head_height + 2 * eps, Vector(end_radius, 0, -eps))
    .fuse(Part.makeBox(total_length, width, head_height + 2 * eps,
                       Vector(end_bulge, -y, -eps))))
body = between_walls(body).removeSplitter()

# Round the upper edges, including the slope, and the front corners of the head
edges = []
for e in body.Edges:
    b = e.BoundBox
    on_top = b.ZMin > low_height - 1e-3
    foot_of_slope = b.XLength < 1e-3 and abs(b.XMin - low_length) < 1e-3
    head_front_top = b.XLength < 1e-3 and abs(b.XMin - head_front) < 1e-3
    if on_top and not foot_of_slope or head_front_top and b.ZLength > 1:
        edges.append(e)
body = body.makeFillet(edge_radius, edges)

# Slot under the head: round at the back, open towards the tongue
slot_z = tongue_thickness_slot + slot_radius
slot = Part.makeCylinder(
    slot_radius, width + 2 * eps, Vector(slot_back + slot_radius, -y - eps, slot_z),
    Vector(0, 1, 0))
slot = slot.fuse(Part.makeBox(
    slot_depth - slot_radius + eps, width + 2 * eps, slot_height,
    Vector(slot_back + slot_radius, -y - eps, tongue_thickness_slot)))
body = body.cut(slot)

# Tongue, overlapping into the body so it fuses cleanly
tongue = side_prism([
    (head_front - eps, 0),
    (total_length, 0),
    (total_length, tongue_thickness_tip),
    (head_front, tongue_thickness_slot),
    (head_front - eps, tongue_thickness_slot)], -y, y)
body = body.fuse(between_walls(tongue, tongue_side_step))

# Screw recess and holes
floor_z = low_height - recess_depth
body = body.cut(slot_prism(
    (recess_start + recess_end) / 2, recess_end - recess_start, recess_width,
    floor_z, head_height + eps))
body = body.cut(slot_prism(
    round_hole_x, round_hole_diameter, round_hole_diameter, -eps, floor_z + eps))
body = body.cut(slot_prism(
    oblong_hole_x, oblong_hole_length, oblong_hole_width, -eps, floor_z + eps))
body = body.removeSplitter()

# ----------------------------------------------------
# Add to document and export
# ----------------------------------------------------

obj = doc.addObject("Part::Feature", "DrawerLock")
obj.Shape = body
bb = body.optimalBoundingBox()
App.Console.PrintMessage(
    "valid=%s, solids=%d, volume=%.1f mm^3, size=%.2f x %.2f x %.2f mm\n"
    % (body.isValid(), len(body.Solids), body.Volume, bb.XLength, bb.YLength, bb.ZLength))

if export_dir:
    import MeshPart
    # Lay it on the +Y wall, which is flush all along, allowing for its tilt
    tilt = math.degrees(math.atan((width - width_top) / 2 / head_height))
    printed = body.copy()
    printed.translate(Vector(0, -y, 0))
    printed.rotate(Vector(0, 0, 0), Vector(1, 0, 0), -90 - tilt)
    mesh = MeshPart.meshFromShape(
        Shape=printed, LinearDeflection=0.02, AngularDeflection=0.2)
    mesh.write(os.path.join(export_dir, "drawer_lock.stl"))
    App.Console.PrintMessage("STL: watertight=%s, bottom z=%.3f\n"
                             % (mesh.isSolid(), mesh.BoundBox.ZMin))

doc.recompute()

if App.GuiUp:
    import FreeCADGui as Gui
    Gui.activeDocument().activeView().viewIsometric()
    Gui.SendMsgToActiveView("ViewFit")
