"""
pss_types/02_square_3layer_polind.py
═════════════════════════════════════════════════════════════════════════════
TYPE 2: 3-Layer Square Element PSS — Polarization Independent
─────────────────────────────────────────────────────────────
- Square patches instead of strips
- Works for ANY polarization angle (no alignment required)
- Same gain as strip design (~29.9 dBi at D=153mm)
- Higher cross-polarization isolation in diagonal planes
- 90° phase-correcting FZP configuration
- Based on Gagnon et al. 2013, Section 5.3 and reference [19]

ADVANTAGE OVER TYPE 1:
  Square elements don't care about the orientation of the E-field.
  Use this when your horn polarization is unknown or you want
  circular polarization flexibility.

WHAT IS DRAWN IN HFSS:
  - Layer 1 (bottom): square patches at z = z_L1 (a1 × a1 copper sheets)
  - Layer 2 (middle): square patches at z = z_L2 (a2 × a2 copper sheets)
  - Layer 3 (top):    square patches at z = z_L3 (a1 × a1 copper sheets)
  NO substrate drawn — sheets only.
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
                                      batch_draw_squares, progress_bar)

# ═══════════════════════════════════════════════════════════════════════════════
# ████████████████  CONFIGURATION — EDIT THESE VALUES  ████████████████████████
# ═══════════════════════════════════════════════════════════════════════════════

CONFIG = {
    'freq_GHz':     30.0,
    'D_mm':         153.0,
    'F_over_D':     0.5,
    's_mm':         3.0,

    # Layer positions — squares use 90° phase correction steps
    # Same physical thickness as TYPE 1 but different phase mapping
    'z_L1_mm':      0.0,
    'z_L2_mm':      0.5,
    'z_L3_mm':      1.0,

    'csv_path':     'unit_cell_results/hfss_s21_sweep_square.csv',
    # Note: Use a SQUARE ELEMENT unit cell CSV for best accuracy.
    # If not available, the strip database is used as approximation.
    'csv_fallback': 'unit_cell_results/hfss_s21_sweep.csv',

    'prefix':       'PSS_Sq3L',
    'min_mag_dB':   -3.0,

    # Phase quantization: for FZP-style, snap phase to nearest 90° step
    # Set to True for 90° steps (4 discrete element sizes per aperture zone)
    # Set to False for continuous phase correction (Fresnel lens mode)
    'quantize_90deg': False,
}

# ═══════════════════════════════════════════════════════════════════════════════


def quantize_to_90(phase_deg: float) -> float:
    """Snap phase to nearest 90° step: 0, 90, 180, 270."""
    return round(phase_deg / 90.0) * 90.0 % 360.0


def run():
    print("=" * 65)
    print(" TYPE 2: 3-Layer Square PSS (Polarization Independent)")
    print("=" * 65)

    F_mm = CONFIG['F_over_D'] * CONFIG['D_mm']
    lam0 = (3e8 / (CONFIG['freq_GHz'] * 1e9)) * 1e3
    print(f"\n  Focal length: {F_mm} mm | λ₀ = {lam0:.2f} mm")
    print(f"  Phase mode:   {'90° FZP quantized' if CONFIG['quantize_90deg'] else 'Continuous Fresnel'}")

    # ── Phase profile ──────────────────────────────────────────────────────────
    print("\n[1/4] Computing phase profile...")
    calc  = PSSPhaseCalculator(F_mm=F_mm, D_mm=CONFIG['D_mm'],
                                freq_GHz=CONFIG['freq_GHz'],
                                s_mm=CONFIG['s_mm'])
    cells = calc.get_all_cells()

    if CONFIG['quantize_90deg']:
        for c in cells:
            c['phase_deg'] = quantize_to_90(c['phase_deg'])
        print("  Phase quantized to 90° steps (4 discrete element sizes)")

    # ── Database ───────────────────────────────────────────────────────────────
    print("[2/4] Loading square-element database...")
    csv_path = CONFIG['csv_path']
    if not os.path.exists(csv_path):
        csv_path = CONFIG['csv_fallback']
        print(f"  ⚠ Square CSV not found. Using fallback: {csv_path}")

    db = PSSDatabase(csv_path=csv_path, min_mag_dB=CONFIG['min_mag_dB'])

    for cell in cells:
        a1, a2, mag = db.lookup(cell['phase_deg'])
        cell['a1']  = a1
        cell['a2']  = a2
        cell['mag'] = mag

    # ── HFSS connection ────────────────────────────────────────────────────────
    print("[3/4] Connecting to HFSS...")
    try:
        oDesktop, oProject, oDesign, oEditor = connect_hfss()
    except RuntimeError as e:
        print(f"  ERROR: {e}")
        _save_layout(cells, CONFIG['prefix'])
        return cells

    set_units_mm(oEditor)
    delete_objects_by_prefix(oEditor, CONFIG['prefix'])

    # ── Draw square sheets ─────────────────────────────────────────────────────
    print("[4/4] Drawing square patch sheets in HFSS...")
    z_positions = [CONFIG['z_L1_mm'], CONFIG['z_L2_mm'], CONFIG['z_L3_mm']]

    obj_names = batch_draw_squares(
        oEditor, cells,
        z_positions=z_positions,
        prefix=CONFIG['prefix']
    )

    print(f"\n  Done! {len(obj_names)} square sheets drawn.")
    print(f"  → Assign PerfectE to all {CONFIG['prefix']}_* objects")
    print(f"  → Place horn at z = -{F_mm} mm")

    _save_layout(cells, CONFIG['prefix'])
    return cells


def _save_layout(cells, prefix):
    fname = f"{prefix}_layout.csv"
    with open(fname, 'w') as f:
        f.write("xm_mm,ym_mm,phase_deg,a1_mm,a2_mm\n")
        for c in cells:
            f.write(f"{c['xm']:.3f},{c['ym']:.3f},{c['phase_deg']:.1f},"
                    f"{c['a1']:.3f},{c['a2']:.3f}\n")
    print(f"  → Layout saved: {fname}")


if __name__ == "__main__":
    run()
