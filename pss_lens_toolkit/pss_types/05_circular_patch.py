"""
pss_types/05_circular_patch.py
═════════════════════════════════════════════════════════════════════════════
TYPE 5: Circular Patch PSS — Wide Angle Incidence
───────────────────────────────────────────────────
- Circular copper discs instead of rectangular strips/squares
- Best performance for oblique incidence (large F/D designs, F/D > 0.7)
- Polarization independent (circular symmetry)
- Slightly narrower phase range than square elements
- Expected gain: ~29.0 dBi (D=153mm)

WHEN TO USE TYPE 5:
  Use when your F/D > 0.6 and incidence angles at aperture edge > 40°.
  Circular elements maintain more stable S21 vs. incidence angle
  than strip or square elements.

ELEMENT GEOMETRY:
  Circular disc, radius = r (variable)
  r ranges from ~0.15mm (small phase shift) to ~1.4mm (large phase shift)
  Maximum r < s/2 = 1.5mm (must fit within unit cell)

WHAT IS DRAWN IN HFSS:
  Circular sheet objects at z = layer position.
  3 layers total.
═════════════════════════════════════════════════════════════════════════════
"""

import sys
import os
import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from utils.phase_calculator import PSSPhaseCalculator
from utils.geometry_helpers  import (connect_hfss, set_units_mm,
                                      delete_objects_by_prefix,
                                      draw_circle_sheet, progress_bar)

# ═══════════════════════════════════════════════════════════════════════════════
CONFIG = {
    'freq_GHz':     30.0,
    'D_mm':         153.0,
    'F_over_D':     0.65,   # TYPE 5 is best for larger F/D ratios
    's_mm':         3.0,

    'z_L1_mm':      0.0,
    'z_L2_mm':      0.5,
    'z_L3_mm':      1.0,

    # Circular patch radius range
    'r_min_mm':     0.1,    # minimum radius (near-zero phase shift)
    'r_max_mm':     1.40,   # maximum radius (limited to < s/2 = 1.5mm)

    'prefix':       'PSS_Circ3L',
}
# ═══════════════════════════════════════════════════════════════════════════════


def phase_to_radius(phase_deg: float, r_min: float, r_max: float) -> tuple:
    """Map phase to circular patch radius. Returns (r_outer, r_middle)."""
    p = (phase_deg % 360.0) / 360.0
    # Outer layers: direct mapping
    r_outer = r_min + p * (r_max - r_min)
    # Middle layer: slightly offset for coupling control
    p2 = ((phase_deg + 20) % 360.0) / 360.0
    r_mid = r_min + p2 * (r_max - r_min)
    return r_outer, r_mid


def run():
    print("=" * 65)
    print(" TYPE 5: Circular Patch PSS (Wide-Angle Incidence)")
    print("=" * 65)

    F_mm = CONFIG['F_over_D'] * CONFIG['D_mm']
    lam0 = (3e8 / (CONFIG['freq_GHz'] * 1e9)) * 1e3
    print(f"\n  F/D = {CONFIG['F_over_D']} → F = {F_mm:.1f} mm")
    print(f"  Max incidence angle: {np.degrees(np.arctan2(CONFIG['D_mm']/2, F_mm)):.1f}°")

    print("\n[1/4] Computing phase profile...")
    calc  = PSSPhaseCalculator(F_mm=F_mm, D_mm=CONFIG['D_mm'],
                                freq_GHz=CONFIG['freq_GHz'],
                                s_mm=CONFIG['s_mm'])
    cells = calc.get_all_cells()

    for cell in cells:
        r1, r2 = phase_to_radius(cell['phase_deg'],
                                   CONFIG['r_min_mm'], CONFIG['r_max_mm'])
        cell['r_outer'] = r1
        cell['r_mid']   = r2

    print(f"  Radius range: {CONFIG['r_min_mm']:.2f} to {CONFIG['r_max_mm']:.2f} mm")

    print("[2/4] Phase-to-radius mapping complete.")
    print("  Note: Circular element ideally needs its own unit cell HFSS sweep.")

    print("[3/4] Connecting to HFSS...")
    try:
        oDesktop, oProject, oDesign, oEditor = connect_hfss()
    except RuntimeError as e:
        print(f"  ERROR: {e}")
        _save_layout(cells, CONFIG['prefix'])
        return cells

    set_units_mm(oEditor)
    delete_objects_by_prefix(oEditor, CONFIG['prefix'])

    print("[4/4] Drawing circular patch sheets in HFSS...")
    z_positions = [CONFIG['z_L1_mm'], CONFIG['z_L2_mm'], CONFIG['z_L3_mm']]
    total = len(cells) * 3
    count = 0
    obj_names = []

    for li, z in enumerate(z_positions):
        for ci, cell in enumerate(cells):
            r = cell['r_outer'] if li != 1 else cell['r_mid']
            if r > 0.05:
                name = f"{CONFIG['prefix']}_L{li+1}_C{ci:04d}"
                draw_circle_sheet(oEditor, name,
                                   x_ctr=cell['xm'], y_ctr=cell['ym'],
                                   radius=r, z_pos=z)
                obj_names.append(name)
            count += 1
            if count % 50 == 0:
                progress_bar(count, total, "Drawing circles")

    progress_bar(total, total, "Drawing circles")
    print(f"\n  Done! {len(obj_names)} circular patch sheets drawn.")
    print(f"  → Assign PerfectE boundary to all {CONFIG['prefix']}_* objects")

    _save_layout(cells, CONFIG['prefix'])
    return cells


def _save_layout(cells, prefix):
    fname = f"{prefix}_layout.csv"
    with open(fname, 'w') as f:
        f.write("xm_mm,ym_mm,phase_deg,r_outer_mm,r_mid_mm\n")
        for c in cells:
            f.write(f"{c['xm']:.3f},{c['ym']:.3f},{c['phase_deg']:.1f},"
                    f"{c['r_outer']:.3f},{c['r_mid']:.3f}\n")
    print(f"  → Layout saved: {fname}")


if __name__ == "__main__":
    run()
