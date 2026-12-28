"""Two-part version of the motor shaft from make_motor_shaft_CAD.py.

The one-piece shaft snapped along a layer boundary. Here the shaft is a separate
part, printed lying down so the layers run along it, and glued into a star-shaped
socket that goes all the way through the flange.

Both parts are placed side by side in print orientation, with the bed at Z = 0.
"""

import FreeCAD as App
import Part
from FreeCAD import Vector
import math
import os

doc = App.newDocument("motorshaft_two_part")

# ----------------------------------------------------
# Parameters
# ----------------------------------------------------
# All dimensions in mm. Each part is modelled in its assembled position (Z is
# the rotation axis, flange underside on Z = 0) and turned for printing at the end.

# Flange
flange_diameter = 40.0
flange_thickness = 10.0

# Load screw holes (through the flange)
screw_hole_diameter = 3.8
screw_hole_count = 3
screw_circle_radius = 14.0      # hole centre to rotation axis
screw_start_angle = 90.0        # degrees, first hole on +Y

# Star shaft: two squares rotated 45 degrees to each other
star_square_side = 6.0          # across flats; reduce for socket clearance
shaft_length = 45.0             # above the flange

# Cross hole through the shaft, point to point
cross_hole_diameter = 2.0
cross_hole_from_tip = 8.0       # hole centre to shaft tip

# Glue joint
socket_clearance = 0.15         # gap per side; raise if too tight, lower if loose

# Lock screw hole: along a full diameter of the flange and through the shaft.
# It runs along X, through two star points and midway between the load screw holes.
lock_hole_diameter = 2.0
lock_hole_height = flange_thickness / 2     # hole centre above flange underside

# Two star points are shaved flat, to rest on the print bed
bed_flat_depth = 0.4            # each flat becomes about 2.8 times this wide

# Layout and export
part_gap = 10.0                 # space between the two parts
export_dir = ""                 # e.g. "/path/to/folder" to write the STL files

total_height = flange_thickness + shaft_length
eps = 1.0   # overshoot so cutters pass fully through the surfaces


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


def star_prism(side, z0, height):
    """Eight-pointed star prism centred on Z, with one point on +X."""
    return square_prism(side, z0, height, 0).fuse(
        square_prism(side, z0, height, 45))


def x_hole(diameter, length, z):
    """Cylinder of the given length along X, centred on the Z axis at height z."""
    return Part.makeCylinder(
        diameter / 2, length, Vector(-length / 2, 0, z), Vector(1, 0, 0))


# One cutter for both parts, so the holes line up when assembled
lock_hole = x_hole(lock_hole_diameter, flange_diameter + 2 * eps, lock_hole_height)

# ----------------------------------------------------
# Part 1: flange with star socket
# ----------------------------------------------------

socket_side = star_square_side + 2 * socket_clearance

flange = Part.makeCylinder(flange_diameter / 2, flange_thickness)
flange = flange.cut(star_prism(socket_side, -eps, flange_thickness + 2 * eps))

for i in range(screw_hole_count):
    a = math.radians(screw_start_angle + i * 360.0 / screw_hole_count)
    flange = flange.cut(Part.makeCylinder(
        screw_hole_diameter / 2,
        flange_thickness + 2 * eps,
        Vector(screw_circle_radius * math.cos(a),
               screw_circle_radius * math.sin(a),
               -eps)))

flange = flange.cut(lock_hole)
flange = flange.removeSplitter()    # merge leftover coplanar faces

# ----------------------------------------------------
# Part 2: shaft
# ----------------------------------------------------

shaft = star_prism(star_square_side, 0, total_height)

cross_hole_length = star_square_side * math.sqrt(2) + 2 * eps
shaft = shaft.cut(x_hole(
    cross_hole_diameter, cross_hole_length, total_height - cross_hole_from_tip))
shaft = shaft.cut(lock_hole)

# Turn the star so two neighbouring points face -Y equally, then lay it down
# along X with -Y facing the bed. The X holes exit through other points.
star_tip_radius = star_square_side / math.sqrt(2)
shaft.rotate(Vector(0, 0, 0), Vector(0, 0, 1), -22.5)
shaft.rotate(Vector(0, 0, 0), Vector(1, 0, 0), 90)      # -Y to -Z, axis to -Y
shaft.rotate(Vector(0, 0, 0), Vector(0, 0, 1), 90)      # axis to +X

# Shave the two lowest points. Their sides slope at 22.5 and 67.5 degrees to the
# bed, so a depth d leaves a flat of d / tan(22.5) + d / tan(67.5) = 2.83 d.
bed_z = -star_tip_radius * math.cos(math.radians(22.5)) + bed_flat_depth
shaft = shaft.cut(Part.makeBox(
    total_height + 2 * eps, 20, 20, Vector(-eps, -10, bed_z - 20)))
shaft = shaft.removeSplitter()

shaft.translate(Vector(
    -total_height / 2,
    -(flange_diameter / 2 + part_gap + star_tip_radius),
    -bed_z))

# ----------------------------------------------------
# Add to document
# ----------------------------------------------------

for name, shape in (("Flange", flange), ("Shaft", shaft)):
    obj = doc.addObject("Part::Feature", name)
    obj.Shape = shape
    bb = shape.optimalBoundingBox()     # BoundBox is too large for the turned shaft
    App.Console.PrintMessage(
        "%s: valid=%s, solids=%d, volume=%.1f mm^3, size=%.2f x %.2f x %.2f mm, bottom z=%.3f\n"
        % (name, shape.isValid(), len(shape.Solids), shape.Volume,
           bb.XLength, bb.YLength, bb.ZLength, bb.ZMin))
    if export_dir:
        import MeshPart
        mesh = MeshPart.meshFromShape(
            Shape=shape, LinearDeflection=0.02, AngularDeflection=0.2)
        mesh.write(os.path.join(export_dir, "motorshaft_%s.stl" % name.lower()))

doc.recompute()

if App.GuiUp:
    import FreeCADGui as Gui
    Gui.activeDocument().activeView().viewIsometric()
    Gui.SendMsgToActiveView("ViewFit")

