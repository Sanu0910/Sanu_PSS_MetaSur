"""
utils/phase_calculator.py
─────────────────────────
Computes the required phase shift at every unit cell of the PSS aperture.
Uses Gagnon et al. 2013, Equation (1).

Usage:
    from utils.phase_calculator import PSSPhaseCalculator
    calc = PSSPhaseCalculator(F_mm=76.5, D_mm=153, freq_GHz=30, s_mm=3.0)
    cells = calc.get_all_cells()   # list of dicts with xm, ym, phase_deg
"""

import numpy as np


class PSSPhaseCalculator:
    """
    Calculates the required phase shift at each unit cell position
    to convert a spherical wave from the horn focal point into
    a collimated plane wave (maximizing far-field gain).
    """

    def __init__(self, F_mm: float, D_mm: float, freq_GHz: float = 30.0,
                 s_mm: float = 3.0, shape: str = "circular"):
        """
        Parameters
        ----------
        F_mm      : Focal length (horn phase center to PSS center) in mm
        D_mm      : Aperture diameter in mm
        freq_GHz  : Design frequency in GHz
        s_mm      : Unit cell size (pitch) in mm
        shape     : 'circular' or 'square' aperture
        """
        self.F = F_mm
        self.D = D_mm
        self.freq = freq_GHz
        self.s = s_mm
        self.shape = shape

        self.c = 3e8                          # speed of light m/s
        self.lam0 = (self.c / (freq_GHz * 1e9)) * 1e3   # wavelength in mm
        self.k0 = 2 * np.pi / self.lam0      # wave number in 1/mm

        print(f"[PhaseCalc] f={freq_GHz} GHz | λ₀={self.lam0:.2f} mm | "
              f"F={F_mm} mm | D={D_mm} mm | F/D={F_mm/D_mm:.2f}")

    # ── Cell grid ──────────────────────────────────────────────────────────────
    def _make_grid(self):
        """Return (xm, ym) center positions of all unit cells in the aperture."""
        R = self.D / 2.0
        # Cell centers: integer multiples of s, shifted by s/2 to avoid center overlap
        n_half = int(np.ceil(R / self.s)) + 1
        coords = np.arange(-n_half, n_half + 1) * self.s + self.s / 2.0

        cells_x, cells_y = [], []
        for x in coords:
            for y in coords:
                if self.shape == "circular":
                    if np.sqrt(x**2 + y**2) <= R:
                        cells_x.append(x)
                        cells_y.append(y)
                else:   # square aperture
                    if abs(x) <= R and abs(y) <= R:
                        cells_x.append(x)
                        cells_y.append(y)

        return np.array(cells_x), np.array(cells_y)

    # ── Phase calculation ──────────────────────────────────────────────────────
    def required_phase_deg(self, xm: float, ym: float) -> float:
        """
        Required phase at cell (xm, ym) using:
            φ = (2π/λ₀) × (r - F)     where r = sqrt(xm²+ym²+F²)
        Equivalent to Gagnon Eq.(1) for small angles.
        Returned in degrees, wrapped to [0, 360).
        """
        r = np.sqrt(xm**2 + ym**2 + self.F**2)
        phase_rad = self.k0 * (r - self.F)
        phase_deg = np.degrees(phase_rad) % 360.0
        return phase_deg

    def incidence_angle_deg(self, xm: float, ym: float) -> float:
        """Angle of incidence (degrees) of the feed wave at cell (xm, ym)."""
        rho = np.sqrt(xm**2 + ym**2)
        return np.degrees(np.arctan2(rho, self.F))

    # ── Full aperture ──────────────────────────────────────────────────────────
    def get_all_cells(self) -> list:
        """
        Returns list of dicts, one per unit cell:
            {'xm': float, 'ym': float, 'phase_deg': float,
             'angle_deg': float, 'r_mm': float}
        """
        xs, ys = self._make_grid()
        cells = []
        for x, y in zip(xs, ys):
            cells.append({
                'xm':       float(x),
                'ym':       float(y),
                'phase_deg': self.required_phase_deg(x, y),
                'angle_deg': self.incidence_angle_deg(x, y),
                'r_mm':     float(np.sqrt(x**2 + y**2 + self.F**2)),
            })
        print(f"[PhaseCalc] Total cells in aperture: {len(cells)}")
        return cells

    # ── Summary stats ─────────────────────────────────────────────────────────
    def print_summary(self):
        cells = self.get_all_cells()
        phases = [c['phase_deg'] for c in cells]
        angles = [c['angle_deg'] for c in cells]
        print(f"\n{'='*50}")
        print(f" PSS Phase Profile Summary")
        print(f"{'='*50}")
        print(f"  Aperture D        = {self.D} mm = {self.D/self.lam0:.1f}λ₀")
        print(f"  Focal length F    = {self.F} mm = {self.F/self.lam0:.1f}λ₀")
        print(f"  Unit cell size s  = {self.s} mm = λ₀/{self.lam0/self.s:.1f}")
        print(f"  Total cells       = {len(cells)}")
        print(f"  Phase range       = {min(phases):.1f}° to {max(phases):.1f}°")
        print(f"  Max incidence     = {max(angles):.1f}°")
        print(f"  Phase cycles      = {(max(phases)-min(phases))/360:.1f}")
        print(f"{'='*50}\n")
        return cells


# ── Standalone test ───────────────────────────────────────────────────────────
if __name__ == "__main__":
    calc = PSSPhaseCalculator(F_mm=76.5, D_mm=153, freq_GHz=30, s_mm=3.0)
    calc.print_summary()
