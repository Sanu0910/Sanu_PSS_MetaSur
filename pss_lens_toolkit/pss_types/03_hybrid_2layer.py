"""
pss_types/03_hybrid_2layer.py
═════════════════════════════════════════════════════════════════════════════
TYPE 3: 2-Layer Hybrid PSS + Fresnel Zone Plate
─────────────────────────────────────────────────
- Simplest design: only 2 conductive layers
- Combines phase shifting (PSS) + amplitude blocking (FZP)
- Half aperture: PSS strips | other half: copper blocking zones
- Lower phase range (~180°) but compensated by amplitude correction
- Expected gain: ~27.7 dBi (D=153mm) — 2 dB below TYPE 1
- Easiest to fabricate (only 2 metal layers)
- Based on Gagnon et al. 2013, Section 5.1

DESIGN PRINCIPLE:
  Divide the aperture radially into Fresnel zones.
  - PSS zone: apply variable-width strips for 0° to 180° phase correction
  - Blocking zone: solid copper sheet blocks destructively-adding zones
  - Transparent zone: no metal (air gap) allows pass-through
  This halves the complexity vs. TYPE 1 with modest gain reduction.

WHAT IS DRAWN IN HFSS:
  - Layer 1 (bottom): strips in PSS zones + solid copper in blocking zones
  - Layer 2 (top):    strips in PSS zones + solid copper in blocking zones
  - Transparent zones: no objects drawn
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

    # 2-layer positions
    'z_L1_mm':      0.0,    # Bottom copper layer
    'z_L2_mm':      0.5,    # Top copper layer (thinner than 3-layer design)

    'csv_path':     'unit_cell_results/hfss_s21_sweep.csv',
    'prefix':       'PSS_Hybrid2L',
    'min_mag_dB':   -3.0,
}
# ═══════════════════════════════════════════════════════════════════════════════


def classify_zone(phase_deg: float) -> str:
    """
    Classify cell into Hybrid lens zone:
      PSS zone:       phase in [0, 180)   → apply PSS strip
      Blocking zone:  phase in [180, 270) → solid copper (block)
      Transparent:    phase in [270, 360) → no metal (let through)
    """
    p = phase_deg % 360.0
    if p < 180.0:
        return 'PSS'
    elif p < 270.0:
        return 'BLOCK'
    else:
        return 'OPEN'


def run():
    print("=" * 65)
    print(" TYPE 3: 2-Layer Hybrid PSS + FZP Lens")
    print("=" * 65)

    F_mm = CONFIG['F_over_D'] * CONFIG['D_mm']
    lam0 = (3e8 / (CONFIG['freq_GHz'] * 1e9)) * 1e3

    # ── Phase profile ──────────────────────────────────────────────────────────
    print("\n[1/4] Computing phase profile...")
    calc  = PSSPhaseCalculator(F_mm=F_mm, D_mm=CONFIG['D_mm'],
                                freq_GHz=CONFIG['freq_GHz'],
                                s_mm=CONFIG['s_mm'])
    cells = calc.get_all_cells()

    # Classify zones and count
    for c in cells:
        c['zone'] = classify_zone(c['phase_deg'])
    
    zones = {z: sum(1 for c in cells if c['zone'] == z) for z in ['PSS', 'BLOCK', 'OPEN']}
    print(f"  Zone breakdown: PSS={zones['PSS']}, BLOCK={zones['BLOCK']}, OPEN={zones['OPEN']}")

    # ── Database (for PSS zones only) ─────────────────────────────────────────
    print("[2/4] Loading database (PSS zone cells only)...")
    db = PSSDatabase(csv_path=CONFIG['csv_path'], min_mag_dB=CONFIG['min_mag_dB'])

    for cell in cells:
        if cell['zone'] == 'PSS':
            a1, a2, mag = db.lookup(cell['phase_deg'])
            cell['a1']  = a1
            cell['a2']  = a2
        elif cell['zone'] == 'BLOCK':
            cell['a1']  = CONFIG['s_mm'] * 0.95   # near-solid copper
            cell['a2']  = CONFIG['s_mm'] * 0.95
        else:  # OPEN
            cell['a1']  = 0.0
            cell['a2']  = 0.0

    # ── HFSS ──────────────────────────────────────────────────────────────────
    print("[3/4] Connecting to HFSS...")
    try:
        oDesktop, oProject, oDesign, oEditor = connect_hfss()
    except RuntimeError as e:
        print(f"  ERROR: {e}")
        _save_layout(cells, CONFIG['prefix'])
        return cells

    set_units_mm(oEditor)
    delete_objects_by_prefix(oEditor, CONFIG['prefix'])

    # ── Draw hybrid layout ─────────────────────────────────────────────────────
    print("[4/4] Drawing hybrid PSS sheets in HFSS...")
    z_positions = [CONFIG['z_L1_mm'], CONFIG['z_L2_mm']]
    total       = len(cells) * len(z_positions)
    count       = 0
    obj_names   = []

    for li, z in enumerate(z_positions):
        for ci, cell in enumerate(cells):
            a_val = cell['a1']   # same for both 2 layers
            if a_val > 0.05:
                name = f"{CONFIG['prefix']}_L{li+1}_C{ci:04d}"
                draw_rectangle_sheet(oEditor, name,
                                     x_ctr=cell['xm'], y_ctr=cell['ym'],
                                     width=a_val, height=CONFIG['s_mm'],
                                     z_pos=z)
                obj_names.append(name)
            count += 1
            if count % 50 == 0:
                progress_bar(count, total, "Drawing hybrid")

    progress_bar(total, total, "Drawing hybrid")
    print(f"\n  Done! {len(obj_names)} sheets drawn (2 layers).")
    print(f"  → Expected gain: ~27.7 dBi (+16.7 dB over bare horn)")

    _save_layout(cells, CONFIG['prefix'])
    return cells


def _save_layout(cells, prefix):
    fname = f"{prefix}_layout.csv"
    with open(fname, 'w') as f:
        f.write("xm_mm,ym_mm,phase_deg,zone,a1_mm\n")
        for c in cells:
            f.write(f"{c['xm']:.3f},{c['ym']:.3f},{c['phase_deg']:.1f},"
                    f"{c['zone']},{c['a1']:.3f}\n")
    print(f"  → Layout saved: {fname}")


if __name__ == "__main__":
    run()
