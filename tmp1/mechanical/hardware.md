# TMP1 enclosure hardware

## Screws

Four thread-forming Torx Plus pan screws from the **bottom**: through recessed heads in the bottom cover, through the PCBA `H1`–`H4` holes (**3.5 mm**), into pilots in the **top** bosses.

| Item | Choice |
|---|---|
| Type | Thread-forming for plastic (McMaster “Strong-Hold” / Plastite-45 style) |
| Size | **M3 × 12 mm** (length under head) |
| Head / drive | Pan Ø5.15 × 2.3 mm, Torx Plus **IP10 / T10** |
| MPN | McMaster **96817A370** (zinc-plated steel) |
| CAD | `references/mcmaster-96817A370-M3x12-pan-torx-plus.STEP` (McMaster manufacturer STEP) |
| Bottom | Ø5.8 × **2.5 mm** counterbore, Ø**3.5 mm** through (matches PCB) |
| Floor | **3.0 mm** — 2.5 mm counterbore + ~0.5 mm shelf; head sits **0.2 mm** below outer face |
| Ceiling | **2.5 mm** — light-pipe tip sits **0.2 mm** below outer face |
| Top boss pilot | **Ø2.43 mm** — Plastite 45 **M3×1.5 @ 70%** (~0.81×d; Stanley chart 0.70–0.85×d) |
| Boss OD | **Ø7.5 mm** (2.5×d; Stanley boss chart 1.8–2.5×d) |
| Boss tip lead-in | **Ø3.0 × 1.2 mm** counterbore (width ≈ d, depth 0.4×d) for plastic flow |
| Bottom / top pads | Same **Ø7.5 mm** OD as bosses |
| McMaster drill | #41 (0.096 in ≈ 2.44 mm) — same as 70% table |

Confirm final pilot diameter on a PA12 test boss before locking a production screw lot.

## LED light pipe

| Item | Choice |
|---|---|
| Part | Bivar **PLP1-6MM-F** (clear, **flat** face, rear panel press-fit) |
| Digi-Key | Search **PLP1-6MM-F** (flat T1 panel mount; typically 492-series) |
| Body length X | **6.0 mm** from flange seat toward the LED |
| Flange | Ø3.8 mm × 1.3 mm; **underside seats on ceiling underside** |
| Panel tip | 2.3 mm (0.090 in) through the top wall toward the outer face |
| As-printed pilot (CAD) | **Ø 2.60 mm** — print undersize for all quote materials |
| Finish hole | Drill **#31** (Ø3.05 mm, 0.120 in), then press-fit. Bivar calls for Ø3.10 mm (0.121 in). |
| Panel thickness | **2.5 mm** (tip recessed **0.2 mm** from outer face; within PLP1 1.2–2.4 mm panel range for press-fit — verify seat feel) |
| CAD | `references/bivar-PLP1-6MM-F.step` (datasheet-derived) |

Print the Ø2.60 mm pilot, drill it with a #31, then install from the inside of the top cover until the flange underside bottoms on the inner top face.
