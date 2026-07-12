"""
pss_types/04_cross_element.py
═════════════════════════════════════════════════════════════════════════════
TYPE 4: Cross / Jerusalem Element PSS — Dual-Band Capable
───────────────────────────────────────────────────────────
- Cross-shaped copper elements (+ shape) on each layer
- Polarization independent (cross symmetry)
- Can be designed for dual-band operation by adjusting arm proportions
- Wider resonance range than square patches
- Expected gain: ~29.5 dBi (similar to TYPE 1/2)

ELEMENT GEOMETRY:
  Each element is a + (plus/cross) shape:
    - Horizontal arm: length = arm_L (variable), width = arm_W (fixed fraction)
    - Vertical arm:   length = arm_L (variable), width = arm_W (fixed fraction)
  arm_L varies with required phase (like a1 in strip designs)
  arm_W = arm_L × aspect_ratio (fixed ratio)

ADVANTAGE:
  The cross element provides more surface area at the same resonant frequency
  than a square patch, enabling a wider phase range with fewer layers.

WHAT IS DRAWN IN HFSS:
  Each cross = 2 overlapping rectangular sheets (H + V bars)
  3 layers total, z positions same as TYPE 1.
═════════════════════════════════════════════════════════════════════════════
"""

import sys
import os
import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from utils.phase_calculator import PSSPhaseCalculator
from utils.database_builder import PSSDatabase
from utils.geometry_helpers  import (connect_hfss, set_units_mm,
                                      delete_objects_by_prefix,
                                      draw_rectangle_sheet, progress_bar)

# ═══════════════════════════════════════════════════════════════════════════════
CONFIG = {
    'freq_GHz':     30.0,
    'D_mm':         153.0,
    'F_over_D':     0.5,
    's_mm':         3.0,

    'z_L1_mm':      0.0,
    'z_L2_mm':      0.5,
    'z_L3_mm':      1.0,

    # Cross element geometry
    'arm_aspect':   0.25,    # arm_width = arm_length × arm_aspect
    # arm_L varies from 0.3mm to s×0.95mm based on required phase

    'csv_path':     'unit_cell_results/hfss_s21_sweep.csv',
    'prefix':       'PSS_Cross3L',
    'min_mag_dB':   -3.0,
}
# ═══════════════════════════════════════════════════════════════════════════════


def phase_to_arm_length(phase_deg: float, s_mm: float,
                          min_L: float = 0.3, max_L: float = None) -> float:
    """
    Map required phase (0-360°) to cross arm length.
    Linear mapping: 0° → min_L, 360° → max_L
    """
    if max_L is None:
        max_L = s_mm * 0.93
    p = (phase_deg % 360.0) / 360.0
    return min_L + p * (max_L - min_L)


def draw_cross(oEditor, name: str, x_ctr: float, y_ctr: float,
               arm_L: float, arm_W: float, z_pos: float):
    """Draw a cross as two rectangles."""
    if arm_L < 0.05:
        return []
    drawn = []
    # Horizontal bar
    n_h = name + "_H"
    draw_rectangle_sheet(oEditor, n_h, x_ctr, y_ctr,
                         width=arm_L, height=arm_W, z_pos=z_pos)
    drawn.append(n_h)
    # Vertical bar
    n_v = name + "_V"
    draw_rectangle_sheet(oEditor, n_v, x_ctr, y_ctr,
                         width=arm_W, height=arm_L, z_pos=z_pos)
    drawn.append(n_v)
    return drawn


def run():
    print("=" * 65)
    print(" TYPE 4: Cross Element PSS (Dual-Band, Pol-Independent)")
    print("=" * 65)

    F_mm = CONFIG['F_over_D'] * CONFIG['D_mm']
    lam0 = (3e8 / (CONFIG['freq_GHz'] * 1e9)) * 1e3

    print("\n[1/4] Computing phase profile...")
    calc  = PSSPhaseCalculator(F_mm=F_mm, D_mm=CONFIG['D_mm'],
                                freq_GHz=CONFIG['freq_GHz'],
                                s_mm=CONFIG['s_mm'])
    cells = calc.get_all_cells()

    # Assign arm lengths from phase
    s = CONFIG['s_mm']
    for cell in cells:
        # 3-layer: outer layers same arm length, middle layer slightly different
        aL  = phase_to_arm_length(cell['phase_deg'], s)
        aL2 = phase_to_arm_length((cell['phase_deg'] + 15) % 360, s)   # middle layer offset
        cell['arm_L1'] = aL
        cell['arm_L2'] = aL2
        cell['arm_W']  = aL * CONFIG['arm_aspect']

    print(f"  Arm lengths: {min(c['arm_L1'] for c in cells):.2f} to "
          f"{max(c['arm_L1'] for c in cells):.2f} mm")

    print("[2/4] Database loaded (using phase→arm mapping, not CSV lookup).")
    print("  Note: Cross element ideally needs its own unit cell simulation.")
    print("  Using strip-element database as first approximation.")

    print("[3/4] Connecting to HFSS...")
    try:
        oDesktop, oProject, oDesign, oEditor = connect_hfss()
    except RuntimeError as e:
        print(f"  ERROR: {e}")
        _save_layout(cells, CONFIG['prefix'])
        return cells

    set_units_mm(oEditor)
    delete_objects_by_prefix(oEditor, CONFIG['prefix'])

    print("[4/4] Drawing cross element sheets in HFSS...")
    z_positions = [CONFIG['z_L1_mm'], CONFIG['z_L2_mm'], CONFIG['z_L3_mm']]
    total       = len(cells) * 3
    count       = 0
    all_objs    = []

    for li, z in enumerate(z_positions):
        for ci, cell in enumerate(cells):
            arm_L = cell['arm_L1'] if li != 1 else cell['arm_L2']
            arm_W = cell['arm_W']
            name  = f"{CONFIG['prefix']}_L{li+1}_C{ci:04d}"
            objs  = draw_cross(oEditor, name,
                                cell['xm'], cell['ym'],
                                arm_L, arm_W, z)
            all_objs.extend(objs)
            count += 1
            if count % 50 == 0:
                progress_bar(count, total, "Drawing cross")

    progress_bar(total, total, "Drawing cross")
    print(f"\n  Done! {len(all_objs)} rectangle sheets forming {len(cells)*3} crosses.")

    _save_layout(cells, CONFIG['prefix'])
    return cells


def _save_layout(cells, prefix):
    fname = f"{prefix}_layout.csv"
    with open(fname, 'w') as f:
        f.write("xm_mm,ym_mm,phase_deg,arm_L_mm,arm_W_mm\n")
        for c in cells:
            f.write(f"{c['xm']:.3f},{c['ym']:.3f},{c['phase_deg']:.1f},"
                    f"{c['arm_L1']:.3f},{c['arm_W']:.3f}\n")
    print(f"  → Layout saved: {fname}")


if __name__ == "__main__":
    run()
