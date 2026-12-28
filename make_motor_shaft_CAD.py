import FreeCAD as App
import Part
from FreeCAD import Vector
import math

doc = App.newDocument("motorshaft_base10mm")

# ----------------------------------------------------
# Parameters
# ----------------------------------------------------
# All dimensions in mm. Z is the rotation axis; the flange sits on Z = 0.

# Flange
flange_diameter = 40.0
flange_thickness = 10.0

# Load screw holes (through the flange)
screw_hole_diameter = 3.8
screw_hole_count = 3
screw_circle_radius = 14.0      # hole centre to rotation axis
screw_start_angle = 90.0        # degrees, first hole on +Y

# Blind hole from the underside for a countersunk M3x40 reinforcement screw,
# epoxied in. It must end below the cross hole.
centre_hole_diameter = 3.2      # M3 clearance, leaves room for epoxy
centre_hole_depth = 41.0        # 40 mm screw (length includes head) + 1 mm
countersink_diameter = 6.7      # at the underside; 90 degree cone

# Star shaft: two squares rotated 45 degrees to each other
star_square_side = 6.0          # across flats; reduce for socket clearance
shaft_length = 45.0             # above the flange

# Concave flare from shaft to flange (strengthens the shaft root)
flare_radius = 3.0              # both its height and its radial reach

# Cross hole through the shaft, along X (point to point)
cross_hole_diameter = 2.0
cross_hole_from_tip = 8.0       # hole centre to shaft tip

total_height = flange_thickness + shaft_length

cross_hole_bottom = total_height - cross_hole_from_tip - cross_hole_diameter / 2
if centre_hole_depth >= cross_hole_bottom:
    raise ValueError("Centre hole (%.1f mm) runs into the cross hole (starts at %.1f mm)"
                     % (centre_hole_depth, cross_hole_bottom))


# ----------------------------------------------------
# Helpers
# ----------------------------------------------------

def square_prism(side, z0, height, first_corner_angle):
    """Square prism centred on Z, with one corner at the given angle (degrees)."""
    radius = side / math.sqrt(2)
    points = []
    for i in range(4):
        a = math.radians(first_corner_angle + 90 * i)
        points.append(Vector(radius * math.cos(a), radius * math.sin(a), z0))
    points.append(points[0])    # close the polygon
    return Part.Face(Part.makePolygon(points)).extrude(Vector(0, 0, height))


def concave_flare(top_radius, fillet_radius, z0):
    """Solid of revolution about Z, widening downwards to z0 along a concave
    quarter circle: vertical at the top, flush with the flange at the bottom."""
    r, f = top_radius, fillet_radius
    k = f * (1 - math.sqrt(0.5))
    top = Vector(r, 0, z0 + f)
    mid = Vector(r + k, 0, z0 + k)
    bottom = Vector(r + f, 0, z0)
    # Extend down to Z = 0 so it overlaps the flange and fuses cleanly
    outline = Part.Wire([
        Part.makeLine(Vector(0, 0, 0), Vector(0, 0, z0 + f)),
        Part.makeLine(Vector(0, 0, z0 + f), top),
        Part.Arc(top, mid, bottom).toShape(),
        Part.makeLine(bottom, Vector(r + f, 0, 0)),
        Part.makeLine(Vector(r + f, 0, 0), Vector(0, 0, 0))])
    return Part.Face(outline).revolve(Vector(0, 0, 0), Vector(0, 0, 1), 360)


# ----------------------------------------------------
# Solid bodies
# ----------------------------------------------------

flange = Part.makeCylinder(flange_diameter / 2, flange_thickness)

# Start the shaft at Z = 0 so it overlaps the flange and fuses cleanly
star = square_prism(star_square_side, 0, total_height, 0).fuse(
    square_prism(star_square_side, 0, total_height, 45))

# The flare starts at the star's points, so it also fills the grooves at the root
star_tip_radius = star_square_side / math.sqrt(2)
flare = concave_flare(star_tip_radius, flare_radius, flange_thickness)

body = flange.fuse(flare).fuse(star)

# ----------------------------------------------------
# Holes
# ----------------------------------------------------

eps = 1.0   # overshoot so cutters pass fully through the surfaces

for i in range(screw_hole_count):
    a = math.radians(screw_start_angle + i * 360.0 / screw_hole_count)
    body = body.cut(Part.makeCylinder(
        screw_hole_diameter / 2,
        flange_thickness + 2 * eps,
        Vector(screw_circle_radius * math.cos(a),
               screw_circle_radius * math.sin(a),
               -eps)))

body = body.cut(Part.makeCylinder(
    centre_hole_diameter / 2, centre_hole_depth + eps, Vector(0, 0, -eps)))

# 90 degree countersink: radius shrinks 1 mm per mm of height. The cone starts
# eps below the underside, so it is eps wider there.
countersink_depth = (countersink_diameter - centre_hole_diameter) / 2
body = body.cut(Part.makeCone(
    countersink_diameter / 2 + eps, centre_hole_diameter / 2,
    countersink_depth + eps, Vector(0, 0, -eps)))

cross_hole_length = star_square_side * math.sqrt(2) + 2 * eps
body = body.cut(Part.makeCylinder(
    cross_hole_diameter / 2,
    cross_hole_length,
    Vector(-cross_hole_length / 2, 0, total_height - cross_hole_from_tip),
    Vector(1, 0, 0)))

body = body.removeSplitter()    # merge leftover coplanar faces

# ----------------------------------------------------
# Add to document
# ----------------------------------------------------

obj = doc.addObject("Part::Feature", "MotorShaft")
obj.Shape = body
doc.recompute()

bb = body.BoundBox
App.Console.PrintMessage(
    "MotorShaft: valid=%s, solids=%d, volume=%.1f mm^3, size=%.2f x %.2f x %.2f mm\n"
    % (body.isValid(), len(body.Solids), body.Volume,
       bb.XLength, bb.YLength, bb.ZLength))

if App.GuiUp:
    import FreeCADGui as Gui
    Gui.activeDocument().activeView().viewIsometric()
    Gui.SendMsgToActiveView("ViewFit")

# Optional export:
# obj.Shape.exportStep("/path/to/motorshaft_base10mm.step")
# import Mesh
# Mesh.export([obj], "/path/to/motorshaft_base10mm.stl")
