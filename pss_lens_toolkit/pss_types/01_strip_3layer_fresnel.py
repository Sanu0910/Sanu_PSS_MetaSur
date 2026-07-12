"""
pss_types/01_strip_3layer_fresnel.py
═════════════════════════════════════════════════════════════════════════════
TYPE 1: 3-Layer Strip Element PSS — Fresnel Lens
─────────────────────────────────────────────────
Best choice for maximum gain improvement.
- 3 conductive layers of strip elements
- Symmetrical: outer layer a1 = inner layer a1 (a3 = a1)
- Middle layer has independent width a2
- Polarization SENSITIVE (E-field must be along Y-axis)
- Phase range: >300° at 30 GHz
- Expected gain: ~29.9 dBi (D=153mm aperture)
- Based on Gagnon et al. 2013, Section 5.2

WHAT IS DRAWN IN HFSS:
  - Layer 1 (bottom): strips at z = z_L1 (copper sheets, width=a1, length=s)
  - Layer 2 (middle): strips at z = z_L2 (copper sheets, width=a2, length=s)
  - Layer 3 (top):    strips at z = z_L3 (copper sheets, width=a1, length=s)
  NO substrate is drawn — only the metal sheets.

HOW TO USE:
  1. Open HFSS 2024 R2 with your project
  2. Edit parameters in the CONFIG section below
  3. Run: python pss_types/01_strip_3layer_fresnel.py
  4. PSS sheets appear in HFSS automatically
  5. Add your horn model separately and simulate
═════════════════════════════════════════════════════════════════════════════
"""

import sys
import os
import numpy as np

# Allow imports from parent directory
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from utils.phase_calculator import PSSPhaseCalculator
from utils.database_builder import PSSDatabase
from utils.geometry_helpers  import (connect_hfss, set_units_mm,
                                      delete_objects_by_prefix,
                                      batch_draw_strips, progress_bar)

# ═══════════════════════════════════════════════════════════════════════════════
# ██████████████████  CONFIGURATION — EDIT THESE VALUES  ██████████████████████
# ═══════════════════════════════════════════════════════════════════════════════

CONFIG = {
    # ── Frequency ──────────────────────────────────────────────────────────────
    'freq_GHz':     30.0,       # Design frequency in GHz

    # ── Aperture ───────────────────────────────────────────────────────────────
    'D_mm':         153.0,      # Aperture diameter in mm (circular)
    'F_over_D':     0.5,        # Focal ratio F/D (0.5 is standard)

    # ── Unit cell ──────────────────────────────────────────────────────────────
    's_mm':         3.0,        # Unit cell pitch in mm (= λ₀/3.33 at 30 GHz)

    # ── Layer Z positions (METAL SHEETS ONLY — no substrate drawn) ─────────────
    # These are where the copper sheets are placed in HFSS.
    # Spacing = total thickness / (num_layers - 1)
    # For 3-layer at λ₀/10 = 1mm total: layers at 0, 0.5, 1.0 mm
    'z_L1_mm':      0.0,        # Bottom copper layer Z position
    'z_L2_mm':      0.5,        # Middle copper layer Z position
    'z_L3_mm':      1.0,        # Top copper layer Z position

    # ── Unit cell database CSV ─────────────────────────────────────────────────
    'csv_path':     'unit_cell_results/hfss_s21_sweep.csv',  # your HFSS export

    # ── HFSS object naming ─────────────────────────────────────────────────────
    'prefix':       'PSS_Strip3L',  # object name prefix in HFSS

    # ── Amplitude threshold for database ──────────────────────────────────────
    'min_mag_dB':   -3.0,       # Only use unit cell data with S21 > this value

    # ── Horn position (for reference — horn drawn separately) ─────────────────
    # Horn phase center should be at z = -F from PSS center
    # PSS center is at z = 0 (center of the 3 layers)
    'horn_note':    "Place horn phase center at z = -(F_mm) from PSS center",
}

# ═══════════════════════════════════════════════════════════════════════════════


def run():
    print("=" * 65)
    print(" TYPE 1: 3-Layer Strip PSS Fresnel Lens — HFSS Sheet Generator")
    print("=" * 65)

    # ── Derived parameters ─────────────────────────────────────────────────────
    F_mm  = CONFIG['F_over_D'] * CONFIG['D_mm']
    lam0  = (3e8 / (CONFIG['freq_GHz'] * 1e9)) * 1e3   # in mm
    print(f"\n  Frequency:    {CONFIG['freq_GHz']} GHz")
    print(f"  Wavelength:   {lam0:.2f} mm")
    print(f"  Aperture D:   {CONFIG['D_mm']} mm = {CONFIG['D_mm']/lam0:.1f}λ₀")
    print(f"  Focal length: {F_mm:.1f} mm = {F_mm/lam0:.1f}λ₀")
    print(f"  Unit cell s:  {CONFIG['s_mm']} mm = λ₀/{lam0/CONFIG['s_mm']:.1f}")
    print(f"  Layer Z pos:  {CONFIG['z_L1_mm']}, {CONFIG['z_L2_mm']}, {CONFIG['z_L3_mm']} mm")
    print(f"  Horn at:      z = -{F_mm:.1f} mm from PSS center\n")

    # ── Step 1: Compute phase profile ──────────────────────────────────────────
    print("[1/4] Computing phase profile over aperture...")
    calc  = PSSPhaseCalculator(F_mm=F_mm, D_mm=CONFIG['D_mm'],
                                freq_GHz=CONFIG['freq_GHz'],
                                s_mm=CONFIG['s_mm'], shape='circular')
    cells = calc.get_all_cells()

    # ── Step 2: Load database and assign dimensions ────────────────────────────
    print("[2/4] Loading unit cell database and assigning element dimensions...")
    db = PSSDatabase(csv_path=CONFIG['csv_path'], min_mag_dB=CONFIG['min_mag_dB'])

    for i, cell in enumerate(cells):
        a1, a2, mag = db.lookup(cell['phase_deg'])
        cell['a1']  = a1
        cell['a2']  = a2
        cell['mag'] = mag

    # Print dimension distribution
    a1_vals = [c['a1'] for c in cells]
    a2_vals = [c['a2'] for c in cells]
    print(f"  Element a1: min={min(a1_vals):.2f} max={max(a1_vals):.2f} mm")
    print(f"  Element a2: min={min(a2_vals):.2f} max={max(a2_vals):.2f} mm")
    print(f"  Total cells: {len(cells)}")

    # ── Step 3: Connect to HFSS ────────────────────────────────────────────────
    print("[3/4] Connecting to HFSS and drawing sheets...")
    try:
        oDesktop, oProject, oDesign, oEditor = connect_hfss()
    except RuntimeError as e:
        print(f"\n  ERROR: {e}")
        print("  → Drawing skipped. Phase profile computed successfully.")
        print("  → Check that HFSS 2024 R2 is open before running this script.")
        _save_layout_csv(cells, CONFIG['prefix'])
        return cells

    set_units_mm(oEditor)

    # Remove previously generated objects (clean slate)
    delete_objects_by_prefix(oEditor, CONFIG['prefix'])

    # ── Step 4: Draw the 3 layers ──────────────────────────────────────────────
    z_positions = [CONFIG['z_L1_mm'], CONFIG['z_L2_mm'], CONFIG['z_L3_mm']]

    obj_names = batch_draw_strips(
        oEditor, cells,
        s_mm=CONFIG['s_mm'],
        z_positions=z_positions,
        a1_key='a1', a2_key='a2',
        prefix=CONFIG['prefix']
    )

    print(f"\n[4/4] Done! {len(obj_names)} copper sheets drawn in HFSS.")
    print(f"  → Next: Assign PerfectE boundary to all PSS_Strip3L_* objects")
    print(f"  → Then: Add your horn at z = -{F_mm:.1f} mm")
    print(f"  → Then: Add radiation boundary (λ/4 clearance) and simulate")

    _save_layout_csv(cells, CONFIG['prefix'])
    return cells


def _save_layout_csv(cells: list, prefix: str):
    """Save the element dimension map for inspection/debugging."""
    fname = f"{prefix}_layout.csv"
    with open(fname, 'w') as f:
        f.write("xm_mm,ym_mm,required_phase_deg,a1_mm,a2_mm,incidence_angle_deg\n")
        for c in cells:
            f.write(f"{c['xm']:.3f},{c['ym']:.3f},{c['phase_deg']:.2f},"
                    f"{c['a1']:.3f},{c['a2']:.3f},{c['angle_deg']:.2f}\n")
    print(f"  → Layout saved to: {fname}")


if __name__ == "__main__":
    run()
