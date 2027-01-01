# FreeCAD console script: builds the PH1 clamshell and exports STEP/STL.
# Run: freecadcmd.exe build_enclosure.py
#
# Started from the TMP1 enclosure. The shell follows the PH1 board outline
# and mounting holes. The top is notched around the J4 barrier strip so the
# strip sits outside the enclosure, and the BNC (J3) passes through the
# right wall.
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

BOARD_STEP = os.path.join(REF_DIR, "openacqu-ph1-board.step")
LIGHTPIPE_STEP = os.path.join(REF_DIR, "bivar-PLP1-6MM-F.step")
SCREW_STEP = os.path.join(REF_DIR, "mcmaster-96817A370-M3x12-pan-torx-plus.STEP")


def _cad_y(y_pcb):
    """Map KiCad PCB Y (down) to board-STEP / FreeCAD Y (up, matches KiCad 3D)."""
    return -y_pcb


# --- Board (CAD / STEP frame; comments show KiCad PCB coords) ---
# PH1 Edge.Cuts: X 71..138, Y 39..111, corner R6 centered on the mounting holes.
BOARD_X0, BOARD_X1 = 71.0, 138.0
BOARD_Y0, BOARD_Y1 = _cad_y(111.0), _cad_y(39.0)  # PCB Y 39..111 → CAD -111..-39
BOARD_T = 1.6
HOLES = {
    "H1": (77.0, _cad_y(45.0)),    # PCB (77, 45)
    "H2": (77.0, _cad_y(105.0)),   # PCB (77, 105)
    "H3": (132.0, _cad_y(45.0)),   # PCB (132, 45)
    "H4": (132.0, _cad_y(105.0)),  # PCB (132, 105)
}
USB_C = (73.475, _cad_y(75.0))  # J1 PCB (73.475, 75)
BNC = (138.0, _cad_y(59.0))  # J3 Amphenol 112640 PCB (138, 59)
LED = (95.0, _cad_y(75.0))  # D1 PCB (95, 75)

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
# Cavity height carried from TMP1 so the same M3x12 screw and 6 mm light pipe fit.
COMPONENT_H = 8.0
LID_GAP = 0.5

# 0.5 mm gap around each connector face where it passes the wall.
CONN_GAP = 0.5
# USB-C metal shell at the wall (board STEP section). Wider body sits inboard.
USB_SHELL_W = 8.94
USB_SHELL_H = 3.16
USB_SHELL_ZC = 3.201  # shell center Z relative to PCB bottom
USB_TOL = CONN_GAP
USB_W = USB_SHELL_W + 2.0 * USB_TOL
USB_H = USB_SHELL_H + 2.0 * USB_TOL
USB_R = USB_H / 2.0  # stadium ends (USB-C profile)

# BNC collar at the board edge (board STEP): Ø11.0, axis 1.98 above PCB bottom.
BNC_COLLAR_D = 11.0
BNC_D = BNC_COLLAR_D + 2.0 * CONN_GAP
BNC_AXIS_Z = 1.98  # relative to PCB bottom
BNC_OPEN_ZC = FLOOR + SUPPORT_H + BNC_AXIS_Z
# MIL-STD-348 fig. 301-2 needs 10.52 mm clear behind the jack tip for the
# plug's coupling nut. The tip is 9.75 mm past the wall, so recess the wall.
BNC_TIP_X = 150.25
BNC_RECESS_D = 17.0  # clears a ~14.5 mm coupling nut with margin
BNC_RECESS_DEPTH = 1.0

# J4 barrier strip body (TE 5-1437652-4, board STEP): X 116.58..134.36,
# PCB Y 70.04..100.16. Pins are trimmed before soldering.
STRIP_X0 = 116.58
STRIP_Y0, STRIP_Y1 = _cad_y(100.16), _cad_y(70.04)
STRIP_PIN_X = 121.261
STRIP_PIN_Y0, STRIP_PIN_Y1 = _cad_y(94.628), _cad_y(75.568)
DIODE_X1 = 112.30  # outer edge of D5-D7 behind the strip (centers at X 112.0)

# Open bay around the strip. These are the outside faces of the bay walls.
# Gaps cover print (±0.3), TE housing (±0.51 from the pins), pin float in
# the holes (~0.28), and cover float on the M3 screws (0.25).
BAY_REAR_GAP = 1.5  # leaves ~0.8 mm between the wall and D5-D7
BAY_END_GAP = 1.25  # leaves ~1.2 mm between the wall and C22
BAY_X0 = STRIP_X0 - BAY_REAR_GAP
BAY_Y0 = STRIP_Y0 - BAY_END_GAP  # H4 side; this wall merges into the H4 boss
BAY_Y1 = STRIP_Y1 + BAY_END_GAP  # wall between the strip and the BNC
BAY_R = 0.0  # square corners keep full clearance at the strip corners
BAY_WALL_GAP = 0.3  # bay walls stop short of the PCB so the bosses clamp
BAY_RIM_GAP = 0.3  # clearance between the bay wall ends and the bottom rim
PIN_RELIEF_W = 3.0  # blind slot in the floor under the trimmed strip pins
PIN_RELIEF_D = 1.0  # leaves 2.0 mm of floor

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
# Parting line through the USB-C centerline on the left end and the BNC
# centerline on the right end. It stays level around both ends, including the
# rounded corners, and slopes along the straight run of the side walls.
SPLIT_Z = FLOOR + SUPPORT_H + USB_SHELL_ZC  # USB-C end
SPLIT_Z_BNC = BNC_OPEN_ZC  # BNC end
SPLIT_SLOPE_X0 = OUTER_X0 + OUTER_CORNER_R
SPLIT_SLOPE_X1 = OUTER_X1 - OUTER_CORNER_R


def split_region(side):
    """Solid filling everything above (side=+1) or below (side=-1) the split."""
    x0, x1 = OUTER_X0 - 5.0, OUTER_X1 + 5.0
    y0 = OUTER_Y0 - 5.0
    z_far = OUTER_H + 5.0 if side > 0 else -5.0
    pts = [
        Vector(x0, y0, SPLIT_Z),
        Vector(SPLIT_SLOPE_X0, y0, SPLIT_Z),
        Vector(SPLIT_SLOPE_X1, y0, SPLIT_Z_BNC),
        Vector(x1, y0, SPLIT_Z_BNC),
        Vector(x1, y0, z_far),
        Vector(x0, y0, z_far),
    ]
    face = Part.Face(Part.makePolygon(pts + [pts[0]]))
    return face.extrude(Vector(0, OUTER_Y1 - OUTER_Y0 + 10.0, 0))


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
    """Full USB-C stadium through the left wall, centered on the jack shell.

    Same opening as PA1: the jack overhangs the board edge, so the wall has
    no recess.
    """
    return stadium_cutout_x(
        OUTER_X0 - 0.2,
        INNER_X0 + CLEAR + 3.0,
        USB_C[1],
        _usb_z_c(),
        USB_W,
        USB_H,
        USB_R,
    )


def bnc_cutter():
    """Round BNC opening through the right wall, 0.5 mm outside the collar.

    The split passes through its axis, leaving a semicircle in each half.
    """
    x0 = BOARD_X1 - 1.0
    dx = OUTER_X1 + 1.0 - x0
    bore = Part.makeCylinder(BNC_D / 2.0, dx, Vector(x0, BNC[1], BNC_OPEN_ZC), Vector(1, 0, 0))
    # Recess for the coupling nut. It runs out through the bottom face so no
    # thin lip is left under the jack.
    rx = OUTER_X1 - BNC_RECESS_DEPTH
    rdx = BNC_RECESS_DEPTH + 1.0
    rr = BNC_RECESS_D / 2.0
    recess = Part.makeCylinder(rr, rdx, Vector(rx, BNC[1], BNC_OPEN_ZC), Vector(1, 0, 0))
    recess = recess.fuse(Part.makeBox(rdx, BNC_RECESS_D, BNC_OPEN_ZC + 1.0, Vector(rx, BNC[1] - rr, -1.0)))
    return bore.fuse(recess).removeSplitter()


def bay_cutter(z0, z1, grow=0.0):
    """Open bay around the barrier strip, running out through the right wall."""
    return rounded_box(
        BAY_X0 - grow, BAY_Y0 - grow, z0,
        OUTER_X1 + BAY_R + WALL + 5.0, BAY_Y1 + grow, z1,
        BAY_R + grow,
    )



def pin_relief_cutter():
    """Blind slot in the floor that adds margin under the barrier strip pins."""
    r = PIN_RELIEF_W / 2.0
    z0 = FLOOR - PIN_RELIEF_D
    h = PIN_RELIEF_D + 0.5
    slot = Part.makeBox(PIN_RELIEF_W, STRIP_PIN_Y1 - STRIP_PIN_Y0, h, Vector(STRIP_PIN_X - r, STRIP_PIN_Y0, z0))
    for y in (STRIP_PIN_Y0, STRIP_PIN_Y1):
        slot = slot.fuse(Part.makeCylinder(r, h, Vector(STRIP_PIN_X, y, z0)))
    return slot.removeSplitter()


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


def make_bottom():
    z1 = max(SPLIT_Z, SPLIT_Z_BNC)
    outer = rounded_box(OUTER_X0, OUTER_Y0, 0, OUTER_X1, OUTER_Y1, z1, OUTER_CORNER_R)
    cavity = rounded_box(
        INNER_X0, INNER_Y0, FLOOR,
        INNER_X1, INNER_Y1, z1 + 1.0,
        INNER_CORNER_R,
    )
    body = outer.cut(cavity).cut(split_region(+1))

    # PCB support pads with screw clearance (threads are in the top bosses)
    for _name, (hx, hy) in HOLES.items():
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

    # USB-C stadium through left wall (same tool as top)
    body = body.cut(usb_stadium_cutter())
    body = body.cut(bnc_cutter())

    # Lower the rim in front of the barrier strip to the PCB top
    body = body.cut(bay_cutter(PCB_TOP_Z, SPLIT_Z + 1.0))
    body = body.cut(pin_relief_cutter())

    return body.removeSplitter()


def make_top():
    z0 = min(SPLIT_Z, SPLIT_Z_BNC)
    outer = rounded_box(OUTER_X0, OUTER_Y0, z0, OUTER_X1, OUTER_Y1, OUTER_H, OUTER_CORNER_R)
    outer = outer.cut(bay_cutter(z0 - 1.0, OUTER_H + 1.0))
    cavity = rounded_box(
        INNER_X0, INNER_Y0, z0 - 1.0,
        INNER_X1, INNER_Y1, OUTER_H - CEILING,
        INNER_CORNER_R,
    )
    cavity = cavity.cut(bay_cutter(z0 - 2.0, OUTER_H, WALL))
    body = outer.cut(cavity).cut(split_region(-1))

    # Carry the bay walls below the seam, down toward the PCB
    skirt_z0 = PCB_TOP_Z + BAY_WALL_GAP
    skirt = bay_cutter(skirt_z0, SPLIT_Z + 0.5, WALL).cut(
        bay_cutter(skirt_z0 - 1.0, SPLIT_Z + 1.0)
    )
    skirt = skirt.common(Part.makeBox(
        INNER_X1 - BAY_RIM_GAP - INNER_X0, INNER_Y1 - INNER_Y0, SPLIT_Z + 1.0,
        Vector(INNER_X0, INNER_Y0, 0),
    ))
    body = body.fuse(skirt)

    # Threaded bosses hang from ceiling underside onto PCB top
    for _name, (hx, hy) in HOLES.items():
        boss = Part.makeCylinder(BOSS_OD / 2, BOSS_H, Vector(hx, hy, PCB_TOP_Z))
        body = body.fuse(boss)
        pilot = Part.makeCylinder(
            BOSS_PILOT / 2,
            BOSS_H + 0.2,
            Vector(hx, hy, PCB_TOP_Z - 0.1),
        )
        # Wider lead-in at boss tip for plastic displacement (Stanley boss counterbore)
        tip_cbore = Part.makeCylinder(
            BOSS_CBORE_D / 2,
            BOSS_CBORE_H + 0.05,
            Vector(hx, hy, PCB_TOP_Z - 0.05),
        )
        body = body.cut(pilot).cut(tip_cbore)

    # Trim the H4 boss flush with the bay wall
    body = body.cut(bay_cutter(PCB_TOP_Z - 1.0, OUTER_H + 1.0))

    # PLP1 panel hole
    led = Part.makeCylinder(
        LED_HOLE_D / 2,
        CEILING + 2.0,
        Vector(LED[0], LED[1], OUTER_H - CEILING - 1.0),
    )
    body = body.cut(led)

    body = body.cut(usb_stadium_cutter())
    body = body.cut(bnc_cutter())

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
        ("boss_pilot_mm", BOSS_PILOT, "M2.5 Plastite pilot in top bosses"),
        ("head_recess_d_mm", HEAD_RECESS_D, "Bottom counterbore diameter"),
        ("head_recess_h_mm", HEAD_RECESS_H, "Bottom counterbore depth"),
        ("outer_h_mm", OUTER_H, "Overall enclosure height"),
        ("split_z_mm", SPLIT_Z, "Bottom/top seam Z at the USB-C end"),
        ("split_z_bnc_mm", SPLIT_Z_BNC, "Bottom/top seam Z at the BNC end"),
        ("split_slope_x0_mm", SPLIT_SLOPE_X0, "X where the seam starts sloping"),
        ("split_slope_x1_mm", SPLIT_SLOPE_X1, "X where the seam levels off"),
        ("led_pilot_d_mm", LED_PILOT_D, "PLP1 as-printed pilot; drill to led_final_d_mm"),
        ("led_final_d_mm", LED_FINAL_D, "#31 drill for PLP1 press-fit; datasheet hole is Ø3.10 mm"),
        ("board_t_mm", BOARD_T, "PCB thickness"),
        ("pcb_top_z_mm", PCB_TOP_Z, "PCB top Z in assembly"),
        ("conn_gap_mm", CONN_GAP, "Gap around USB-C shell and BNC collar"),
        ("usb_w_mm", USB_W, "USB-C stadium width (Y)"),
        ("usb_h_mm", USB_H, "USB-C stadium height (Z)"),
        ("bnc_d_mm", BNC_D, "BNC opening diameter"),
        ("bnc_zc_mm", BNC_OPEN_ZC, "BNC axis Z in assembly"),
        ("bnc_recess_d_mm", BNC_RECESS_D, "Recess diameter for the BNC coupling nut"),
        ("bnc_recess_depth_mm", BNC_RECESS_DEPTH, "Recess depth for the BNC coupling nut"),
        ("bay_x0_mm", BAY_X0, "Rear face of the open barrier strip bay"),
        ("bay_w_mm", BAY_Y1 - BAY_Y0, "Open bay width (Y)"),
        ("bay_rear_gap_mm", BAY_REAR_GAP, "Gap from strip back to rear bay wall"),
        ("bay_end_gap_mm", BAY_END_GAP, "Gap from strip ends to side bay walls"),
        ("bay_diode_gap_mm", BAY_X0 - WALL - DIODE_X1, "Gap from rear bay wall to D5-D7"),
        ("bay_wall_gap_mm", BAY_WALL_GAP, "Gap between bay walls and PCB top"),
        ("pin_relief_d_mm", PIN_RELIEF_D, "Floor slot depth under strip pins"),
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
        # remeshed + STEP round-tripped (same cleanup used on the old mirrored
        # copy). Pristine KiCad export: openacqu-ph1-board.kicad-export.step.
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
    fcstd = os.path.join(OUT_DIR, "openacqu-ph1-enclosure.FCStd")
    fcstd_tmp = fcstd + ".tmp.FCStd"

    doc = App.newDocument("openacqu_ph1_enclosure")
    add_params(doc)

    bottom = make_bottom()
    top = make_top()

    bottom_obj = doc.addObject("Part::Feature", "Bottom")
    bottom_obj.Shape = bottom
    top_obj = doc.addObject("Part::Feature", "Top")
    top_obj.Shape = top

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

    bottom_step = os.path.join(EXPORT_DIR, "openacqu-ph1-bottom.step")
    top_step = os.path.join(EXPORT_DIR, "openacqu-ph1-top.step")
    bottom_stl = os.path.join(EXPORT_DIR, "openacqu-ph1-bottom.stl")
    top_stl = os.path.join(EXPORT_DIR, "openacqu-ph1-top.stl")

    bottom.exportStep(bottom_step)
    top.exportStep(top_step)
    bottom.exportStl(bottom_stl)
    top.exportStl(top_stl)

    print("Wrote", fcstd)
    print("Wrote", bottom_step)
    print("Wrote", top_step)
    print("Wrote", bottom_stl)
    print("Wrote", top_stl)
    print(f"Outer AABB: {OUTER_X1-OUTER_X0:.2f} x {OUTER_Y1-OUTER_Y0:.2f} x {OUTER_H:.2f} mm")
    print(f"Split Z: {SPLIT_Z:.2f} mm (USB-C) to {SPLIT_Z_BNC:.2f} mm (BNC)")
    print(f"PCB top Z: {PCB_TOP_Z:.2f} mm, boss H: {BOSS_H:.2f} mm")
    print(f"Bay: X from {BAY_X0:.2f}, PCB Y {-BAY_Y1:.2f}..{-BAY_Y0:.2f}")
    print(f"Rear wall to D5-D7: {BAY_X0 - WALL - DIODE_X1:.2f} mm")
    print(f"BNC tip to recess floor: {BNC_TIP_X - (OUTER_X1 - BNC_RECESS_DEPTH):.2f} mm")
    print(f"Light pipe clearance to PCB top: {BOSS_H - PLP_BODY:.2f} mm")



main()
