# FreeCAD console script: builds the PA1 clamshell and exports STEP/STL.
# Run: freecadcmd.exe build_enclosure.py
#
# Started from the TMP1 enclosure. The right wall is closed (no Type-K) and
# the shell follows the PA1 board outline and mounting holes.
# The nozzle base is located by the LPS28DFW body. H3/H4 screws pass through
# oversized holes. The top clamps the base down; a bottom pad supports it.
#
# Coordinate system: kicad-cli board STEP mm (Z up from PCB bottom).
# KiCad PCB Y is downward; the STEP negates Y so FreeCAD TOP matches a real
# PCBA / KiCad 3D. Enclosure features use that same CAD Y (y_cad = -y_pcb).

import os
import FreeCAD as App
import Part
from FreeCAD import Vector, Placement, Rotation, Matrix

OUT_DIR = os.path.dirname(os.path.abspath(__file__))
EXPORT_DIR = os.path.join(OUT_DIR, "export")
REF_DIR = os.path.normpath(os.path.join(OUT_DIR, "..", "references"))
os.makedirs(EXPORT_DIR, exist_ok=True)
os.makedirs(REF_DIR, exist_ok=True)

BOARD_STEP = os.path.join(REF_DIR, "openacqu-pa1-board.step")
LIGHTPIPE_STEP = os.path.join(REF_DIR, "bivar-PLP1-6MM-F.step")
SCREW_STEP = os.path.join(REF_DIR, "mcmaster-96817A370-M3x12-pan-torx-plus.STEP")


def _cad_y(y_pcb):
    """Map KiCad PCB Y (down) to board-STEP / FreeCAD Y (up, matches KiCad 3D)."""
    return -y_pcb


# --- Board (CAD / STEP frame; comments show KiCad PCB coords) ---
# PA1 Edge.Cuts: X 71..116, Y 57..93, corner R6 centered on the mounting holes.
BOARD_X0, BOARD_X1 = 71.0, 116.0
BOARD_Y0, BOARD_Y1 = _cad_y(93.0), _cad_y(57.0)  # PCB Y 57..93 → CAD -93..-57
BOARD_T = 1.6
HOLES = {
    "H1": (77.0, _cad_y(63.0)),   # PCB (77, 63)
    "H2": (77.0, _cad_y(87.0)),   # PCB (77, 87)
    "H3": (110.0, _cad_y(63.0)),  # PCB (110, 63)
    "H4": (110.0, _cad_y(87.0)),  # PCB (110, 87)
}
USB_C = (73.4755, _cad_y(75.0))  # J1 PCB (73.4755, 75)
LED = (95.0, _cad_y(75.0))  # D1 PCB (95, 75)
SENSOR = (110.0, _cad_y(75.0))  # U8 LPS28DFW PCB (110, 75)

# --- Enclosure parameters (2.0 mm walls: PA12-HP / PAC-HP / FDM ABS) ---
WALL = 2.0
CLEAR = 0.5  # PCB edge clearance inside cavity
BOARD_CORNER_R = 6.0  # from Edge.Cuts arcs (center at hole-line intersections)
INNER_CORNER_R = BOARD_CORNER_R + CLEAR  # parallel offset of board outline
OUTER_CORNER_R = INNER_CORNER_R + WALL
FLOOR = 3.0  # 2.5 counterbore + ~0.5 mm shelf under head
CEILING = 2.5  # recess PLP1 tip (2.3) by 0.2 mm
SUPPORT_H = 2.5  # bottom PCB support pads (no threads)
# McMaster 96817A370: M3×12 Torx Plus pan, head Ø5.15×2.3; Plastite-45 style
SCREW_LEN = 12.0  # under-head length
SCREW_HEAD_D = 5.15
SCREW_HEAD_H = 2.3
SCREW_SHANK_D = 3.0
BOSS_OD = 7.5  # 2.5×d (Stanley boss chart 1.8–2.5×d)
BOSS_PILOT = 2.43  # Plastite 45 M3×1.5 @ 70% (~0.81×d; chart 0.70–0.85×d)
# Lead-in at boss tip (PCB face): width ≈ d, depth 0.3–0.5×d for plastic flow
BOSS_CBORE_D = SCREW_SHANK_D  # = d
BOSS_CBORE_H = 0.4 * SCREW_SHANK_D  # mid of 0.3–0.5×d → 1.2 mm
THRU_D = 3.5  # clearance through bottom + PCB (matches 3.5 mm PCB holes)
HEAD_RECESS_D = 5.8  # pan-head counterbore (clearance over Ø5.15)
HEAD_RECESS_H = 2.5  # head (2.3) sits 0.2 mm below outer face
# Cavity height carried from TMP1, where it cleared the Type-K body.
COMPONENT_H = 8.0
LID_GAP = 0.5

# 0.5 mm gap around the USB-C shell where it passes the left wall.
CONN_GAP = 0.5
# USB-C metal shell at the wall (board STEP section). Wider body sits inboard.
USB_SHELL_W = 8.94
USB_SHELL_H = 3.16
USB_SHELL_ZC = 3.201  # shell center Z relative to PCB bottom
USB_TOL = CONN_GAP
USB_W = USB_SHELL_W + 2.0 * USB_TOL
USB_H = USB_SHELL_H + 2.0 * USB_TOL
USB_R = USB_H / 2.0  # stadium ends (USB-C profile)

# Bivar PLP1-6MM-F rear panel press-fit (datasheet PLP1-XXX-F)
# Print undersize pilot; drill #31 (Ø3.05 mm, 0.120 in) for press-fit.
# Bivar's press-fit hole is Ø3.10 mm (0.121 in).
LED_PILOT_D = 2.60  # as-printed pilot (MJF / FDM)
LED_FINAL_D = 3.05  # #31 jobber drill, 0.1200 in
LED_HOLE_D = LED_PILOT_D
PLP_BODY = 6.0  # X = body length below flange toward LED
PLP_FLANGE_T = 1.3  # 0.050 in flange thickness
PLP_PANEL_TIP = 2.3  # 0.090 in from flange seat through panel to outer face

# Outer shell
INNER_X0 = BOARD_X0 - CLEAR
INNER_Y0 = BOARD_Y0 - CLEAR
INNER_X1 = BOARD_X1 + CLEAR
INNER_Y1 = BOARD_Y1 + CLEAR
OUTER_X0 = INNER_X0 - WALL
OUTER_Y0 = INNER_Y0 - WALL
OUTER_X1 = INNER_X1 + WALL
OUTER_Y1 = INNER_Y1 + WALL

PCB_TOP_Z = FLOOR + SUPPORT_H + BOARD_T
CEILING_UNDER_Z = None  # set after OUTER_H
INNER_H = SUPPORT_H + BOARD_T + COMPONENT_H + LID_GAP
OUTER_H = FLOOR + INNER_H + CEILING
CEILING_UNDER_Z = OUTER_H - CEILING
BOSS_H = CEILING_UNDER_Z - PCB_TOP_Z  # top bosses hang down onto PCB top
# Parting line through the USB-C shell horizontal centerline
SPLIT_Z = FLOOR + SUPPORT_H + USB_SHELL_ZC

# --- LPS28DFW nozzle (AN5937 / DS13317) ---
# Base follows the right PCB end (X=104..116, R6 about H3/H4) and sits on the PCB.
# The O-ring bore sets X/Y. The body pocket is clearance. H3/H4 are Ø5.
# Seal waist is a Ø2.2 pilot (drill #37, Ø2.64). Vent is a Ø1.2 pilot (drill 1/16 in; #52 also works).
# Barb is 9 mm above the base, for 1/8 in ID x 1/16 in wall tube (OD 6.35 mm).
RIGHT_HOLES = ("H3", "H4")
NOZZLE_BASE_T = 2.6
NOZZLE_BARB_LEN = 9.0
NOZZLE_SEAL_PILOT_D = 2.2
NOZZLE_SEAL_DRILL_D = 2.64  # #37 jobber drill, 0.1040 in
NOZZLE_SEAL_DRILL_DEPTH = 1.6  # from the PCB face; opens the waist
NOZZLE_VENT_PILOT_D = 1.2
NOZZLE_VENT_DRILL_D = 1.59  # 1/16 in; #52 (1.61 mm) also works
NOZZLE_SCREW_D = 5.0
NOZZLE_BODY_POCKET = 4.4  # 2.8 body + 0.8 mm per side; not a locator
# Ceramic top is 0.375 mm. 0.75 mm keeps the roof clear if the pocket prints
# 0.3 mm shallow, and stays below the O-ring waist, which starts at 0.80 mm.
NOZZLE_BODY_POCKET_D = 0.75
# C11, C12, and R13. The near edge sits inside the body pocket so the two
# voids are one opening. The other three sides are 0.6 mm outside the courtyards.
NOZZLE_PASSIVE_X0 = -1.85
NOZZLE_PASSIVE_Y0 = 1.90
NOZZLE_PASSIVE_X1 = 2.40
NOZZLE_PASSIVE_Y1 = 5.15
NOZZLE_PASSIVE_D = 1.0
NOZZLE_CLAMP_ID = 8.0  # hose OD 6.35 passes; end face clamps the base
NOZZLE_CLAMP_OD = 12.0
NOZZLE_Z0 = PCB_TOP_Z
NOZZLE_TOP_Z = PCB_TOP_Z + NOZZLE_BASE_T
NOZZLE_TIP_Z = NOZZLE_TOP_Z + NOZZLE_BARB_LEN
# Outer top flush with the barb tip. Ceiling thickness stays 2.5 mm.
OUTER_H = NOZZLE_TIP_Z
CEILING_UNDER_Z = OUTER_H - CEILING
BOSS_H = CEILING_UNDER_Z - PCB_TOP_Z


def rounded_box(x0, y0, z0, x1, y1, z1, radius):
    """Axis-aligned box with vertical-edge fillets."""
    dx, dy, dz = x1 - x0, y1 - y0, z1 - z0
    r = min(radius, dx / 2 - 0.01, dy / 2 - 0.01)
    box = Part.makeBox(dx, dy, dz, Vector(x0, y0, z0))
    if r <= 0:
        return box
    edges = []
    for e in box.Edges:
        v0, v1 = e.Vertexes[0].Point, e.Vertexes[1].Point
        if abs(v0.z - v1.z) > dz - 1e-6 and abs(v0.x - v1.x) < 1e-6 and abs(v0.y - v1.y) < 1e-6:
            edges.append(e)
    try:
        return box.makeFillet(r, edges)
    except Exception:
        return box


def stadium_cutout_x(x0, x1, y_c, z_c, length_y, height_z, end_r):
    """Capsule/stadium extruded along X (USB-C profile in the YZ plane)."""
    r = min(end_r, length_y / 2 - 0.01, height_z / 2 - 0.01)
    span = max(length_y - 2 * r, 0.01)  # distance between end-cylinder axes
    dx = x1 - x0
    c0 = Part.makeCylinder(r, dx, Vector(x0, y_c - span / 2, z_c), Vector(1, 0, 0))
    c1 = Part.makeCylinder(r, dx, Vector(x0, y_c + span / 2, z_c), Vector(1, 0, 0))
    box = Part.makeBox(dx, span, height_z, Vector(x0, y_c - span / 2, z_c - height_z / 2))
    return c0.fuse(c1).fuse(box).removeSplitter()


def _usb_z_c():
    return FLOOR + SUPPORT_H + USB_SHELL_ZC


def usb_stadium_cutter():
    """Full USB-C stadium through the left wall, centered on the jack shell."""
    return stadium_cutout_x(
        OUTER_X0 - 0.2,
        INNER_X0 + CLEAR + 3.0,
        USB_C[1],
        _usb_z_c(),
        USB_W,
        USB_H,
        USB_R,
    )


def _screw_underhead_z(shape):
    """Z of the pan under-head seating face (normal −Z, large annulus)."""
    best = None
    for face in shape.Faces:
        try:
            normal = face.normalAt(0.5, 0.5)
        except Exception:
            continue
        if normal.z > -0.85:
            continue
        if not face.Vertexes:
            continue
        rmax = max((v.Point.x ** 2 + v.Point.y ** 2) ** 0.5 for v in face.Vertexes)
        if rmax < SCREW_HEAD_D * 0.35:
            continue
        score = (rmax, face.Area)
        z = face.CenterOfMass.z
        if best is None or score > best[0]:
            best = (score, z)
    if best is None:
        return shape.BoundBox.ZMin + SCREW_LEN
    return best[1]


def _load_screw_shape():
    """McMaster 96817A370 STEP: axis along +X toward head. Return under-head Z=0, tip -Z."""
    shape = Part.Shape()
    shape.read(SCREW_STEP)
    # Bake pose into geometry (transformShape alone is undone by Part::Feature Placement).
    # (x,y,z) -> (-z,y,x): tip -X becomes tip -Z
    shape = shape.transformGeometry(Rotation(Vector(0, 1, 0), -90).toMatrix())
    under_z = _screw_underhead_z(shape)
    shape = shape.transformGeometry(Placement(Vector(0, 0, -under_z), Rotation()).toMatrix())
    return shape


def make_plp1_flat_step(path):
    """Datasheet PLP1-xxx-F: flange seat on panel inner face; flat face out; flat collector to LED."""
    # Local Z=0 = flange underside (red-arrow seat against ceiling underside).
    # +Z out through panel; -Z toward LED.
    flange_d = 3.8  # Ø0.150 in
    stem_d = 2.8  # Ø0.112 in collector / through stem
    face_d = 3.0  # Ø0.118 in panel section
    flange_t = PLP_FLANGE_T
    tip = PLP_PANEL_TIP
    body = PLP_BODY

    # Flange disk on the cavity side of the seat
    flange = Part.makeCylinder(flange_d / 2, flange_t, Vector(0, 0, -flange_t))
    # Through-panel tip to outer face (0.090 in)
    through = Part.makeCylinder(face_d / 2, tip, Vector(0, 0, 0))
    # Body length X toward LED
    stem = Part.makeCylinder(stem_d / 2, body, Vector(0, 0, -body))
    shape = flange.fuse(through).fuse(stem).removeSplitter()
    shape.exportStep(path)
    return shape


def _cyl_at(r, z0, z1, x=0.0, y=0.0):
    return Part.makeCylinder(r, z1 - z0, Vector(x, y, z0))


def _cone_at(r0, z0, r1, z1, x=0.0, y=0.0):
    return Part.makeCone(r0, r1, z1 - z0, Vector(x, y, z0))


def _fuse(parts):
    solid = parts[0]
    for part in parts[1:]:
        solid = solid.fuse(part)
    return solid.removeSplitter()


def nozzle_outline_face():
    """Right PCB end in nozzle-local XY. Sensor at origin. +Y is CAD +Y.

    X = -6..6 is board X 104..116. The R6 ends are the board arcs about H3/H4.
    """
    edges = [
        Part.makeLine(Vector(-6, -12, 0), Vector(-6, 12, 0)),
        Part.Arc(Vector(-6, 12, 0), Vector(0, 18, 0), Vector(6, 12, 0)).toShape(),
        Part.makeLine(Vector(6, 12, 0), Vector(6, -12, 0)),
        Part.Arc(Vector(6, -12, 0), Vector(0, -18, 0), Vector(-6, -12, 0)).toShape(),
    ]
    return Part.Face(Part.Wire(edges))


def nozzle_outline_solid(z0, height):
    solid = nozzle_outline_face().extrude(Vector(0, 0, height))
    solid.translate(Vector(SENSOR[0], SENSOR[1], z0))
    return solid


def make_nozzle():
    """Base on the PCB, O-ring port, and 9 mm barb. Local Z=0 is the PCB face.

    Place at (SENSOR, PCB top). The O-ring bore locates the nozzle. The square
    pocket only clears the ceramic.
    """
    base = nozzle_outline_face().extrude(Vector(0, 0, NOZZLE_BASE_T))
    # 9 mm barb above the base: grip, bead, lead-in tip. Bead Ø4.4, stem Ø3.4.
    b0 = NOZZLE_BASE_T
    grip1 = b0 + 3.0
    bead0 = grip1 + 1.0
    bead1 = bead0 + 1.2
    ramp1 = bead1 + 1.2
    stem1 = ramp1 + 1.6
    tip = b0 + NOZZLE_BARB_LEN
    body = _fuse([
        base,
        _cyl_at(3.4 / 2, b0, grip1),
        _cone_at(3.4 / 2, grip1, 4.4 / 2, bead0),
        _cyl_at(4.4 / 2, bead0, bead1),
        _cone_at(4.4 / 2, bead1, 3.4 / 2, ramp1),
        _cyl_at(3.4 / 2, ramp1, stem1),
        _cone_at(3.4 / 2, stem1, 2.6 / 2, tip),
    ])
    if body.isNull():
        raise RuntimeError("nozzle body fuse produced a null shape")
    # Port: ceramic pocket, then the pilot waist over the O-ring groove, then
    # a clearance above the lid, then the vent through the barb.
    half = NOZZLE_BODY_POCKET / 2
    # Cone stays inside the square pocket so the two solids overlap instead of
    # meeting on a tangent face, which makes the boolean fail.
    cutters = [
        ("body", Part.makeBox(
            NOZZLE_BODY_POCKET, NOZZLE_BODY_POCKET, NOZZLE_BODY_POCKET_D + 0.02,
            Vector(-half, -half, -0.01),
        )),
        ("lead", _cone_at(1.40, 0.45, NOZZLE_SEAL_PILOT_D / 2, 0.85)),
        ("waist", _cyl_at(NOZZLE_SEAL_PILOT_D / 2, 0.80, 1.45)),
        ("clear", _cyl_at(3.2 / 2, 1.40, 2.40)),
        ("vent", _cyl_at(NOZZLE_VENT_PILOT_D / 2, 2.35, tip + 0.4)),
        ("passives", Part.makeBox(
            NOZZLE_PASSIVE_X1 - NOZZLE_PASSIVE_X0,
            NOZZLE_PASSIVE_Y1 - NOZZLE_PASSIVE_Y0,
            NOZZLE_PASSIVE_D + 0.02,
            Vector(NOZZLE_PASSIVE_X0, NOZZLE_PASSIVE_Y0, -0.01),
        )),
        ("h3", _cyl_at(NOZZLE_SCREW_D / 2, -0.1, NOZZLE_BASE_T + 0.1, 0.0, 12.0)),
        ("h4", _cyl_at(NOZZLE_SCREW_D / 2, -0.1, NOZZLE_BASE_T + 0.1, 0.0, -12.0)),
    ]
    for name, cutter in cutters:
        body = body.cut(cutter)
        if body.isNull():
            raise RuntimeError(f"nozzle cut {name} produced a null shape")
    return body.removeSplitter()


def make_bottom():
    outer = rounded_box(OUTER_X0, OUTER_Y0, 0, OUTER_X1, OUTER_Y1, SPLIT_Z, OUTER_CORNER_R)
    cavity = rounded_box(
        INNER_X0, INNER_Y0, FLOOR,
        INNER_X1, INNER_Y1, SPLIT_Z + 1.0,
        INNER_CORNER_R,
    )
    body = outer.cut(cavity)

    # Pad under the nozzle base, up to the PCB bottom, so hose insertion
    # loads the enclosure instead of bending the board.
    body = body.fuse(nozzle_outline_solid(FLOOR, SUPPORT_H))

    # PCB support pads with screw clearance (threads are in the top bosses).
    # H3/H4 are already inside the nozzle support pad.
    for name, (hx, hy) in HOLES.items():
        if name not in RIGHT_HOLES:
            pad = Part.makeCylinder(BOSS_OD / 2, SUPPORT_H, Vector(hx, hy, FLOOR))
            body = body.fuse(pad)
        # Counterbore from outside bottom + through clearance
        cbore = Part.makeCylinder(HEAD_RECESS_D / 2, HEAD_RECESS_H + 0.05, Vector(hx, hy, -0.05))
        thru = Part.makeCylinder(
            THRU_D / 2,
            FLOOR + SUPPORT_H + 0.4,
            Vector(hx, hy, -0.1),
        )
        body = body.cut(cbore).cut(thru)

    # USB-C stadium through left wall. Right wall is closed.
    body = body.cut(usb_stadium_cutter())

    return body.removeSplitter()


def make_top():
    outer = rounded_box(OUTER_X0, OUTER_Y0, SPLIT_Z, OUTER_X1, OUTER_Y1, OUTER_H, OUTER_CORNER_R)
    cavity = rounded_box(
        INNER_X0, INNER_Y0, SPLIT_Z - 1.0,
        INNER_X1, INNER_Y1, OUTER_H - CEILING,
        INNER_CORNER_R,
    )
    body = outer.cut(cavity)

    # H1/H2 land on the PCB. H3/H4 land on the nozzle base and clamp it.
    for name, (hx, hy) in HOLES.items():
        seat = NOZZLE_TOP_Z if name in RIGHT_HOLES else PCB_TOP_Z
        boss_h = CEILING_UNDER_Z - seat
        body = body.fuse(Part.makeCylinder(BOSS_OD / 2, boss_h, Vector(hx, hy, seat)))
        body = body.cut(Part.makeCylinder(
            BOSS_PILOT / 2, boss_h + 0.2, Vector(hx, hy, seat - 0.1),
        ))
        body = body.cut(Part.makeCylinder(
            BOSS_CBORE_D / 2, BOSS_CBORE_H + 0.05, Vector(hx, hy, seat - 0.05),
        ))

    # PLP1 panel hole
    led = Part.makeCylinder(
        LED_HOLE_D / 2,
        CEILING + 2.0,
        Vector(LED[0], LED[1], OUTER_H - CEILING - 1.0),
    )
    body = body.cut(led)

    body = body.cut(usb_stadium_cutter())

    # Ring whose bore clears the hose and whose end face clamps the nozzle base.
    ring = Part.makeCylinder(
        NOZZLE_CLAMP_OD / 2,
        OUTER_H - NOZZLE_TOP_Z,
        Vector(SENSOR[0], SENSOR[1], NOZZLE_TOP_Z),
    )
    body = body.fuse(ring)
    body = body.cut(Part.makeCylinder(
        NOZZLE_CLAMP_ID / 2,
        OUTER_H - NOZZLE_TOP_Z + 1.0,
        Vector(SENSOR[0], SENSOR[1], NOZZLE_TOP_Z - 0.02),
    ))

    return body.removeSplitter()


def add_params(doc):
    sheet = doc.addObject("Spreadsheet::Sheet", "Params")
    rows = [
        ("wall_mm", WALL, "Shell wall thickness (PAC-HP floor)"),
        ("clearance_mm", CLEAR, "PCB edge clearance"),
        ("board_corner_r_mm", BOARD_CORNER_R, "PCB Edge.Cuts corner radius"),
        ("inner_corner_r_mm", INNER_CORNER_R, "Cavity corner (= board R + clear)"),
        ("outer_corner_r_mm", OUTER_CORNER_R, "Outer shell corner (= inner + wall)"),
        ("floor_mm", FLOOR, "Bottom floor thickness (head recess)"),
        ("ceiling_mm", CEILING, "Top ceiling / PLP1 panel thickness"),
        ("support_h_mm", SUPPORT_H, "Bottom PCB support pad height"),
        ("boss_h_mm", BOSS_H, "Top boss length down to PCB"),
        ("boss_od_mm", BOSS_OD, "Boss / pad outer diameter"),
        ("boss_pilot_mm", BOSS_PILOT, "M3 Plastite pilot in top bosses"),
        ("head_recess_d_mm", HEAD_RECESS_D, "Bottom counterbore diameter"),
        ("head_recess_h_mm", HEAD_RECESS_H, "Bottom counterbore depth"),
        ("outer_h_mm", OUTER_H, "Overall enclosure height"),
        ("split_z_mm", SPLIT_Z, "Bottom/top seam Z"),
        ("led_pilot_d_mm", LED_PILOT_D, "PLP1 as-printed pilot; drill to led_final_d_mm"),
        ("led_final_d_mm", LED_FINAL_D, "#31 drill for PLP1 press-fit; datasheet hole is Ø3.10 mm"),
        ("board_t_mm", BOARD_T, "PCB thickness"),
        ("pcb_top_z_mm", PCB_TOP_Z, "PCB top Z in assembly"),
        ("conn_gap_mm", CONN_GAP, "Gap around USB-C shell"),
        ("usb_w_mm", USB_W, "USB-C stadium width (Y)"),
        ("usb_h_mm", USB_H, "USB-C stadium height (Z)"),
        ("board_x1_mm", BOARD_X1, "PA1 right board edge"),
        ("nozzle_base_t_mm", NOZZLE_BASE_T, "Sits on the PCB; captures the O-ring"),
        ("nozzle_body_pocket_mm", NOZZLE_BODY_POCKET, "Square clearance around the 2.8 mm ceramic"),
        ("nozzle_body_pocket_d_mm", NOZZLE_BODY_POCKET_D, "Pocket depth; clears ceramic under 0.3 mm print tolerance"),
        ("nozzle_seal_pilot_mm", NOZZLE_SEAL_PILOT_D, "Print; drill to nozzle_seal_drill_mm"),
        ("nozzle_seal_drill_mm", NOZZLE_SEAL_DRILL_D, "#37 drill, from the PCB face, nozzle_seal_drill_depth_mm"),
        ("nozzle_seal_drill_depth_mm", NOZZLE_SEAL_DRILL_DEPTH, "Opens the O-ring waist"),
        ("nozzle_vent_pilot_mm", NOZZLE_VENT_PILOT_D, "Print; drill to nozzle_vent_drill_mm"),
        ("nozzle_vent_drill_mm", NOZZLE_VENT_DRILL_D, "1/16 in from the barb tip; #52 also works"),
        ("nozzle_screw_d_mm", NOZZLE_SCREW_D, "H3/H4 clearance; does not locate the nozzle"),
        ("nozzle_clamp_id_mm", NOZZLE_CLAMP_ID, "Top bore, clears 6.35 mm hose OD"),
        ("nozzle_barb_len_mm", NOZZLE_BARB_LEN, "Above the base, 1/8 in ID tube"),
    ]
    sheet.set("A1", "name")
    sheet.set("B1", "value")
    sheet.set("C1", "note")
    for i, (n, v, note) in enumerate(rows, start=2):
        sheet.set(f"A{i}", n)
        sheet.set(f"B{i}", str(round(v, 4) if isinstance(v, float) else v))
        sheet.set(f"C{i}", note)
    doc.recompute()
    return sheet


def _add_shape(doc, name, shape, placement=None):
    """Add Part::Feature with local geometry; pose on Placement only (FreeCAD 1.1-safe)."""
    obj = doc.addObject("Part::Feature", name)
    obj.Shape = shape
    obj.Placement = placement if placement is not None else Placement()
    if hasattr(obj, "ViewObject") and obj.ViewObject is not None:
        obj.ViewObject.Visibility = True
    return obj


def _import_board(doc):
    if not os.path.isfile(BOARD_STEP):
        App.Console.PrintWarning(f"Board STEP missing: {BOARD_STEP}\n")
        return
    try:
        shape = Part.Shape()
        shape.read(BOARD_STEP)
        # Board STEP is the kicad-cli export with degenerate footprint edges
        # remeshed + STEP round-tripped. Pristine KiCad export:
        # openacqu-pa1-board.kicad-export.step.
        # PCB bottom (Z=0 in STEP) sits on support pads.
        _add_shape(
            doc,
            "BoardReference",
            shape,
            Placement(Vector(0, 0, FLOOR + SUPPORT_H), Rotation()),
        )
    except Exception as exc:
        App.Console.PrintWarning(f"BoardReference: not linked ({exc})\n")


def _import_lightpipe(doc):
    try:
        make_plp1_flat_step(LIGHTPIPE_STEP)
    except Exception as exc:
        App.Console.PrintWarning(f"Light pipe STEP generate failed: {exc}\n")
        return
    try:
        shape = Part.Shape()
        shape.read(LIGHTPIPE_STEP)
        # Local Z=0 at flange underside → seat on ceiling underside over D1
        _add_shape(
            doc,
            # Z=0 on STEP = flange underside → seat on ceiling underside
            "LightPipe_PLP1_6MMF",
            shape,
            Placement(Vector(LED[0], LED[1], CEILING_UNDER_Z), Rotation()),
        )
    except Exception as exc:
        App.Console.PrintWarning(f"LightPipe_PLP1_6MMF: not linked ({exc})\n")


def _import_screws(doc):
    """McMaster STEP: orient under-head Z=0 tip -Z, then flip tip +Z into top bosses."""
    if not os.path.isfile(SCREW_STEP):
        App.Console.PrintWarning(f"Screw STEP missing: {SCREW_STEP}\n")
        return
    try:
        oriented = _load_screw_shape()
    except Exception as exc:
        App.Console.PrintWarning(f"Screw STEP orient failed: {exc}\n")
        return
    for name, (hx, hy) in HOLES.items():
        try:
            # Under-head on counterbore floor; 180° about X points tip +Z
            _add_shape(
                doc,
                f"Screw_{name}",
                oriented.copy(),
                Placement(
                    Vector(hx, hy, HEAD_RECESS_H),
                    Rotation(Vector(1, 0, 0), 180),
                ),
            )
        except Exception as exc:
            App.Console.PrintWarning(f"Screw_{name}: not linked ({exc})\n")


def main():
    make_plp1_flat_step(LIGHTPIPE_STEP)

    # Save to a temp path first so an open FreeCAD GUI cannot clobber mid-write
    fcstd = os.path.join(OUT_DIR, "openacqu-pa1-enclosure.FCStd")
    fcstd_tmp = fcstd + ".tmp.FCStd"

    doc = App.newDocument("openacqu_pa1_enclosure")
    add_params(doc)

    bottom = make_bottom()
    top = make_top()
    nozzle = make_nozzle()
    nozzle_placed = nozzle.copy()
    nozzle_placed.translate(Vector(SENSOR[0], SENSOR[1], NOZZLE_Z0))
    clash = nozzle_placed.common(top)
    if clash.Volume > 0.05:
        App.Console.PrintWarning(
            f"Nozzle intersects the top by {clash.Volume:.3f} mm^3\n"
        )

    bottom_obj = doc.addObject("Part::Feature", "Bottom")
    bottom_obj.Shape = bottom
    top_obj = doc.addObject("Part::Feature", "Top")
    top_obj.Shape = top
    _add_shape(
        doc,
        "Nozzle",
        nozzle,
        Placement(Vector(SENSOR[0], SENSOR[1], NOZZLE_Z0), Rotation()),
    )

    _import_board(doc)
    _import_lightpipe(doc)
    _import_screws(doc)

    doc.recompute()
    doc.saveAs(fcstd_tmp)
    App.closeDocument(doc.Name)

    # Atomic replace of the master FCStd
    if os.path.isfile(fcstd):
        os.replace(fcstd_tmp, fcstd)
    else:
        os.rename(fcstd_tmp, fcstd)

    bottom_step = os.path.join(EXPORT_DIR, "openacqu-pa1-bottom.step")
    top_step = os.path.join(EXPORT_DIR, "openacqu-pa1-top.step")
    bottom_stl = os.path.join(EXPORT_DIR, "openacqu-pa1-bottom.stl")
    top_stl = os.path.join(EXPORT_DIR, "openacqu-pa1-top.stl")
    nozzle_step = os.path.join(EXPORT_DIR, "openacqu-pa1-nozzle.step")
    nozzle_stl = os.path.join(EXPORT_DIR, "openacqu-pa1-nozzle.stl")

    bottom.exportStep(bottom_step)
    top.exportStep(top_step)
    nozzle.exportStep(nozzle_step)
    bottom.exportStl(bottom_stl)
    top.exportStl(top_stl)
    nozzle.exportStl(nozzle_stl)

    print("Wrote", fcstd)
    print("Wrote", bottom_step)
    print("Wrote", top_step)
    print("Wrote", nozzle_step)
    print("Wrote", bottom_stl)
    print("Wrote", top_stl)
    print("Wrote", nozzle_stl)
    print(f"Outer AABB: {OUTER_X1-OUTER_X0:.2f} x {OUTER_Y1-OUTER_Y0:.2f} x {OUTER_H:.2f} mm")
    print(f"Right outer face X: {OUTER_X1:.2f} mm (board edge {BOARD_X1:.1f})")
    print(f"Split Z: {SPLIT_Z:.2f} mm")
    print(f"PCB top Z: {PCB_TOP_Z:.2f} mm, boss H: {BOSS_H:.2f} mm")
    print(f"Cavity above PCB top: {COMPONENT_H + LID_GAP:.2f} mm")
    print(f"Light pipe clearance to PCB top: {BOSS_H - PLP_BODY:.2f} mm")
    print(
        f"Nozzle base {NOZZLE_BASE_T:.2f} mm on PCB; barb tip Z {NOZZLE_TIP_Z:.2f} "
        f"(flush with the outer top)"
    )
    print(f"Nozzle/top clash volume: {clash.Volume:.4f} mm^3")


main()
