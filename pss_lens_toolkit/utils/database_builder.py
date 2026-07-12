"""
utils/database_builder.py
──────────────────────────
Loads HFSS parametric sweep CSV and builds a phase→dimensions lookup table.

Usage:
    from utils.database_builder import PSSDatabase
    db = PSSDatabase("unit_cell_results/hfss_s21_sweep.csv")
    a1, a2, mag = db.lookup(phase_deg=180.0)
"""

import numpy as np
import csv
import os
from scipy.interpolate import RectBivariateSpline, griddata


# ─── Column name mapping — edit if your HFSS CSV has different column headers ──
COL_MAP = {
    'a1':    ['a1_mm', 'a1', 'width1', 'w1', 'strip1'],
    'a2':    ['a2_mm', 'a2', 'width2', 'w2', 'strip2'],
    'mag':   ['S21_mag_dB', 'S21_dB', 'mag_dB', 'S21mag', 'dB(S(2,1))'],
    'phase': ['S21_phase_deg', 'S21_phase', 'phase_deg', 'ang_deg(S(2,1))'],
}

# ── Demo/fallback database (synthetic data matching Gagnon 2013 Fig. 7) ────────
def _generate_demo_database(n=15):
    """
    Generates a realistic synthetic PSS database when no CSV is provided.
    Based on Gagnon et al. 2013 three-layer strip PSS at 30 GHz.
    Amplitude near 0 dB for most elements, phase spanning >300°.
    """
    a_vals = np.linspace(0.3, 2.85, n)
    records = []
    for a1 in a_vals:
        for a2 in a_vals:
            # Simplified physics-inspired model
            # Phase increases with element size (approaching resonance)
            norm_a1 = a1 / 3.0   # normalized to cell size
            norm_a2 = a2 / 3.0

            # Phase: symmetric 3-layer, outer=inner (a3=a1)
            # Resonance near a1=a2≈2.8mm → ±180° around resonance
            res_a = 2.7
            delta1 = (a1 - res_a) / res_a
            delta2 = (a2 - res_a) / res_a

            # Phase: L-C resonator model approximation
            phase = -np.degrees(np.arctan2(0.5 * delta1 + 0.3 * delta2, 0.1))
            phase = (phase + 360 * (norm_a1 + norm_a2) * 0.8) % 360

            # Amplitude: highest away from resonance, drops at resonance
            res_factor = np.sqrt(delta1**2 + delta2**2)
            mag_dB = -0.5 - 3.5 * np.exp(-8 * res_factor**2)

            records.append({
                'a1': a1, 'a2': a2,
                'mag_dB': mag_dB, 'phase_deg': phase
            })
    return records


class PSSDatabase:
    """
    Holds the unit cell simulation database and provides phase→dimension lookup.
    """

    def __init__(self, csv_path: str = None, min_mag_dB: float = -3.0):
        """
        Parameters
        ----------
        csv_path   : Path to HFSS parametric sweep CSV.
                     If None or not found, uses demo synthetic database.
        min_mag_dB : Only use cells with S21 magnitude above this threshold.
                     Default -3 dB (half power). Lower = more phase range but more loss.
        """
        self.min_mag = min_mag_dB
        self.csv_path = csv_path

        if csv_path and os.path.exists(csv_path):
            print(f"[Database] Loading HFSS data from: {csv_path}")
            self.records = self._load_csv(csv_path)
        else:
            print(f"[Database] ⚠ CSV not found. Using SYNTHETIC demo database.")
            print(f"[Database] → Place your HFSS CSV at: {csv_path or 'unit_cell_results/hfss_s21_sweep.csv'}")
            self.records = _generate_demo_database(n=20)

        self._build_lookup()
        self.print_stats()

    # ── CSV loading ────────────────────────────────────────────────────────────
    def _find_col(self, headers: list, candidates: list) -> str:
        for c in candidates:
            if c in headers:
                return c
        raise ValueError(f"Cannot find column. Headers={headers}, tried={candidates}")

    def _load_csv(self, path: str) -> list:
        records = []
        with open(path, 'r') as f:
            reader = csv.DictReader(f)
            headers = reader.fieldnames
            c_a1    = self._find_col(headers, COL_MAP['a1'])
            c_a2    = self._find_col(headers, COL_MAP['a2'])
            c_mag   = self._find_col(headers, COL_MAP['mag'])
            c_phase = self._find_col(headers, COL_MAP['phase'])
            for row in reader:
                records.append({
                    'a1':       float(row[c_a1]),
                    'a2':       float(row[c_a2]),
                    'mag_dB':   float(row[c_mag]),
                    'phase_deg': float(row[c_phase]),
                })
        print(f"[Database] Loaded {len(records)} records from CSV.")
        return records

    # ── Lookup table construction ──────────────────────────────────────────────
    def _build_lookup(self):
        """
        For each 1° step of target phase, find the (a1, a2) combination
        with the MAXIMUM transmission amplitude.
        This ensures the lens is as efficient as possible.
        """
        # Filter by minimum amplitude
        good = [r for r in self.records if r['mag_dB'] >= self.min_mag]
        if len(good) < 10:
            print(f"[Database] ⚠ Only {len(good)} cells pass amplitude threshold {self.min_mag} dB.")
            print(f"[Database]   Lowering threshold to use all data.")
            good = self.records

        # Normalize phase (relative to bare substrate = first record with smallest a1, a2)
        phases = np.array([r['phase_deg'] for r in good])
        # Reference: bare substrate (min element sizes)
        ref_phase = min([r['phase_deg'] for r in self.records
                         if r['a1'] < 0.5 and r['a2'] < 0.5], default=0.0)
        phases_norm = (phases - ref_phase) % 360.0

        self.all_a1     = np.array([r['a1']     for r in good])
        self.all_a2     = np.array([r['a2']     for r in good])
        self.all_mag    = np.array([r['mag_dB'] for r in good])
        self.all_phase  = phases_norm

        # Build target phase → best (a1, a2) table
        self.phase_table = []   # list of (phase_deg, a1, a2, mag_dB)
        for target in range(0, 361, 1):
            # Find points within ±5° of target
            diff = np.abs((self.all_phase - target + 180) % 360 - 180)
            mask = diff < 8.0
            if not mask.any():
                mask = diff < 20.0   # widen search
            if not mask.any():
                mask = diff == diff.min()

            # Among those, pick highest amplitude
            idx_best = np.argmax(self.all_mag[mask])
            candidates_mag   = self.all_mag[mask]
            candidates_a1    = self.all_a1[mask]
            candidates_a2    = self.all_a2[mask]
            self.phase_table.append({
                'target_phase': float(target),
                'a1':  float(candidates_a1[idx_best]),
                'a2':  float(candidates_a2[idx_best]),
                'mag': float(candidates_mag[idx_best]),
            })

        self.phase_range = (self.all_phase.min(), self.all_phase.max())

    # ── Public lookup ──────────────────────────────────────────────────────────
    def lookup(self, phase_deg: float) -> tuple:
        """
        Given required phase (degrees), return (a1_mm, a2_mm, mag_dB)
        that best matches this phase with maximum amplitude.
        """
        target = phase_deg % 360.0
        idx = int(round(target))
        idx = max(0, min(idx, 360))
        entry = self.phase_table[idx]
        return entry['a1'], entry['a2'], entry['mag']

    def lookup_batch(self, phases: list) -> list:
        """Batch version of lookup. Returns list of (a1, a2, mag) tuples."""
        return [self.lookup(p) for p in phases]

    # ── Stats ──────────────────────────────────────────────────────────────────
    def print_stats(self):
        mags = [e['mag'] for e in self.phase_table]
        print(f"\n{'='*50}")
        print(f" Unit Cell Database Statistics")
        print(f"{'='*50}")
        print(f"  Total records      = {len(self.records)}")
        print(f"  Usable records     = {len(self.all_a1)} (mag > {self.min_mag} dB)")
        print(f"  Phase range        = {self.phase_range[0]:.1f}° to {self.phase_range[1]:.1f}°")
        print(f"  Phase coverage     = {self.phase_range[1]-self.phase_range[0]:.1f}°")
        print(f"  Avg S21 in table   = {np.mean(mags):.2f} dB")
        print(f"  Min S21 in table   = {np.min(mags):.2f} dB")
        if self.phase_range[1] - self.phase_range[0] < 200:
            print(f"  ⚠ WARNING: Phase range < 200°. Consider more layers or larger elements.")
        else:
            print(f"  ✓ Phase coverage adequate for full Fresnel lens.")
        print(f"{'='*50}\n")


if __name__ == "__main__":
    db = PSSDatabase("unit_cell_results/hfss_s21_sweep.csv")
    a1, a2, mag = db.lookup(180.0)
    print(f"Phase 180° → a1={a1:.2f}mm, a2={a2:.2f}mm, |S21|={mag:.2f}dB")
