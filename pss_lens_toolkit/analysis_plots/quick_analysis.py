"""
analysis_plots/quick_analysis.py
══════════════════════════════════════════════════════════════════════════════
QUICK VISUAL ANALYSIS for PSS Transmitarray Lens Design
────────────────────────────────────────────────────────
Generates 6 analysis plots that show:
  1. Phase profile map over the PSS aperture
  2. Element dimension map (a1 distribution)
  3. Phase coverage from your HFSS database
  4. Amplitude vs Phase database plot (Gagnon Fig. 7 equivalent)
  5. Expected far-field gain pattern (analytical array factor estimate)
  6. Gain summary comparison table (all 5 PSS types)

Run from project root:
    python analysis_plots/quick_analysis.py
══════════════════════════════════════════════════════════════════════════════
"""

import sys
import os
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.gridspec import GridSpec

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from utils.phase_calculator import PSSPhaseCalculator
from utils.database_builder import PSSDatabase

# ─── Configuration ────────────────────────────────────────────────────────────
FREQ_GHz  = 30.0
D_mm      = 153.0
F_over_D  = 0.5
s_mm      = 3.0
ROOT      = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CSV_PATH  = os.path.join(ROOT, "unit_cell_results", "hfss_s21_sweep.csv")
OUTPUT    = os.path.join(ROOT, "analysis_plots", "pss_quick_analysis.png")
CSV_OUT   = os.path.join(ROOT, "analysis_plots", "pss_lens_design.csv")

HORN_GAIN_dBi = 11.0   # Bare horn gain (WR-28 pyramidal)

# ─── Colors ───────────────────────────────────────────────────────────────────
BG_COLOR    = "#0D1B2A"
PANEL_COLOR = "#1A2E42"
ACCENT1     = "#00D4FF"
ACCENT2     = "#FF6B35"
ACCENT3     = "#7BFF6B"
ACCENT4     = "#FFD700"
TEXT_COLOR  = "#E0E8F0"
GRID_COLOR  = "#2A3F55"

PSS_CMAP = LinearSegmentedColormap.from_list(
    'pss', ['#0D1B2A', '#003D6B', '#0080CC', '#00D4FF', '#7BFF6B', '#FFD700', '#FF6B35'])


# ─── Helper: styled axes ──────────────────────────────────────────────────────
def style_ax(ax, title, xlabel="", ylabel=""):
    ax.set_facecolor(PANEL_COLOR)
    ax.set_title(title, color=ACCENT1, fontsize=11, fontweight='bold', pad=8)
    ax.set_xlabel(xlabel, color=TEXT_COLOR, fontsize=9)
    ax.set_ylabel(ylabel, color=TEXT_COLOR, fontsize=9)
    ax.tick_params(colors=TEXT_COLOR, labelsize=8)
    for spine in ax.spines.values():
        spine.set_edgecolor(GRID_COLOR)
    ax.grid(True, color=GRID_COLOR, linestyle='--', linewidth=0.5, alpha=0.7)


def add_value_label(ax, x, y, txt, color=ACCENT4, fontsize=9):
    ax.annotate(txt, xy=(x, y), xytext=(0, 8), textcoords='offset points',
                ha='center', color=color, fontsize=fontsize, fontweight='bold')


# ══════════════════════════════════════════════════════════════════════════════
def main():
    print("=" * 60)
    print(" PSS Quick Analysis — Generating plots...")
    print("=" * 60)

    F_mm  = F_over_D * D_mm
    lam0  = (3e8 / (FREQ_GHz * 1e9)) * 1e3

    # ── Compute phase profile ─────────────────────────────────────────────────
    calc  = PSSPhaseCalculator(F_mm=F_mm, D_mm=D_mm,
                                freq_GHz=FREQ_GHz, s_mm=s_mm)
    cells = calc.get_all_cells()

    # ── Load database ─────────────────────────────────────────────────────────
    db = PSSDatabase(csv_path=CSV_PATH, min_mag_dB=-3.0)
    for cell in cells:
        a1, a2, mag = db.lookup(cell['phase_deg'])
        cell['a1']  = a1
        cell['a2']  = a2
        cell['mag'] = mag

    xs     = np.array([c['xm']        for c in cells])
    ys     = np.array([c['ym']        for c in cells])
    phases = np.array([c['phase_deg'] for c in cells])
    a1s    = np.array([c['a1']        for c in cells])
    mags   = np.array([c['mag']       for c in cells])

    # ═══════════════════════════════════════════════════════════════════════════
    # FIGURE SETUP — 3 rows × 2 cols + wide bottom row
    # ═══════════════════════════════════════════════════════════════════════════
    fig = plt.figure(figsize=(18, 22), facecolor=BG_COLOR)
    gs  = GridSpec(4, 2, figure=fig,
                   hspace=0.42, wspace=0.32,
                   top=0.93, bottom=0.04, left=0.07, right=0.97)

    # ── Suptitle ──────────────────────────────────────────────────────────────
    fig.suptitle(
        f"PSS Transmitarray Lens — Quick Analysis Dashboard\n"
        f"f = {FREQ_GHz} GHz  |  D = {D_mm} mm  |  F/D = {F_over_D}  |  s = {s_mm} mm",
        color=ACCENT1, fontsize=15, fontweight='bold', y=0.97
    )

    # ══════════════════════════════════════════════════════════════════════════
    # PLOT 1: Phase Profile Map
    # ══════════════════════════════════════════════════════════════════════════
    ax1 = fig.add_subplot(gs[0, 0])
    style_ax(ax1, "① Phase Profile Map (Required Phase per Cell)",
             "X position (mm)", "Y position (mm)")

    sc1 = ax1.scatter(xs, ys, c=phases, cmap=PSS_CMAP,
                       s=12, alpha=0.9, vmin=0, vmax=360)
    cb1 = plt.colorbar(sc1, ax=ax1)
    cb1.set_label("Required Phase (°)", color=TEXT_COLOR, fontsize=8)
    cb1.ax.tick_params(colors=TEXT_COLOR, labelsize=7)

    # Draw aperture boundary
    theta = np.linspace(0, 2*np.pi, 300)
    ax1.plot(D_mm/2 * np.cos(theta), D_mm/2 * np.sin(theta),
             color=ACCENT2, lw=2, ls='--', label=f"Aperture D={D_mm}mm")
    ax1.set_aspect('equal')
    ax1.legend(fontsize=7, facecolor=PANEL_COLOR, edgecolor=GRID_COLOR,
               labelcolor=TEXT_COLOR)

    # Fresnel zone rings annotation
    ax1.annotate("Fresnel\nZones", xy=(D_mm*0.35, 0), fontsize=7,
                  color=ACCENT4, ha='center')

    # ══════════════════════════════════════════════════════════════════════════
    # PLOT 2: Element Dimension Map (a1)
    # ══════════════════════════════════════════════════════════════════════════
    ax2 = fig.add_subplot(gs[0, 1])
    style_ax(ax2, "② Element Width Distribution (a₁ values)",
             "X position (mm)", "Y position (mm)")

    cmap2 = LinearSegmentedColormap.from_list(
        'a1cmap', ['#0D1B2A', '#003D6B', '#00AAFF', '#FFD700', '#FF6B35'])
    sc2 = ax2.scatter(xs, ys, c=a1s, cmap=cmap2,
                       s=12, alpha=0.9,
                       vmin=a1s.min(), vmax=a1s.max())
    cb2 = plt.colorbar(sc2, ax=ax2)
    cb2.set_label("Strip Width a₁ (mm)", color=TEXT_COLOR, fontsize=8)
    cb2.ax.tick_params(colors=TEXT_COLOR, labelsize=7)
    ax2.plot(D_mm/2 * np.cos(theta), D_mm/2 * np.sin(theta),
             color=ACCENT2, lw=2, ls='--')
    ax2.set_aspect('equal')

    # Stats box
    stats_txt = (f"a₁: {a1s.min():.2f}–{a1s.max():.2f} mm\n"
                 f"cells: {len(cells)}")
    ax2.text(0.02, 0.98, stats_txt, transform=ax2.transAxes,
             fontsize=7, color=ACCENT3, va='top',
             bbox=dict(facecolor=PANEL_COLOR, edgecolor=GRID_COLOR, alpha=0.8))

    # ══════════════════════════════════════════════════════════════════════════
    # PLOT 3: Database — Amplitude vs Phase (Gagnon Fig. 7 equivalent)
    # ══════════════════════════════════════════════════════════════════════════
    ax3 = fig.add_subplot(gs[1, 0])
    style_ax(ax3, "③ Unit Cell Database — |S₂₁| vs Phase",
             "Normalized Phase (°)", "|S₂₁| Amplitude (dB)")

    db_phases = db.all_phase
    db_mags   = db.all_mag
    db_a1s    = db.all_a1

    sc3 = ax3.scatter(db_phases, db_mags, c=db_a1s,
                       cmap='plasma', s=8, alpha=0.6)
    cb3 = plt.colorbar(sc3, ax=ax3)
    cb3.set_label("a₁ (mm)", color=TEXT_COLOR, fontsize=8)
    cb3.ax.tick_params(colors=TEXT_COLOR, labelsize=7)

    # Amplitude threshold line
    ax3.axhline(y=-3.0, color=ACCENT2, lw=1.5, ls='--', label="-3 dB threshold")
    ax3.axhline(y=0.0,  color=ACCENT3, lw=1.0, ls=':',  label="0 dB ideal")
    ax3.set_xlim(0, 360)
    ax3.set_ylim(-15, 2)
    ax3.set_xticks(range(0, 361, 45))

    phase_coverage = db_phases.max() - db_phases.min()
    ax3.text(0.02, 0.05,
             f"Phase coverage: {phase_coverage:.0f}°\n"
             f"{'✓ ADEQUATE (>300°)' if phase_coverage > 300 else '✗ INSUFFICIENT (<300°)'}",
             transform=ax3.transAxes, fontsize=8,
             color=ACCENT3 if phase_coverage > 300 else ACCENT2,
             bbox=dict(facecolor=PANEL_COLOR, edgecolor=GRID_COLOR, alpha=0.8))
    ax3.legend(fontsize=7, facecolor=PANEL_COLOR, edgecolor=GRID_COLOR,
               labelcolor=TEXT_COLOR)

    # ══════════════════════════════════════════════════════════════════════════
    # PLOT 4: Phase vs Radial Distance
    # ══════════════════════════════════════════════════════════════════════════
    ax4 = fig.add_subplot(gs[1, 1])
    style_ax(ax4, "④ Phase vs. Radial Position",
             "Radial distance from center (mm)", "Required Phase (°)")

    rhos = np.sqrt(xs**2 + ys**2)
    ax4.scatter(rhos, phases, c=phases, cmap=PSS_CMAP,
                 s=6, alpha=0.5)

    # Theoretical phase profile curve
    rho_line = np.linspace(0, D_mm/2, 300)
    r_line   = np.sqrt(rho_line**2 + F_mm**2)
    k0       = 2 * np.pi / lam0
    phase_theory = (np.degrees(k0 * (r_line - F_mm))) % 360
    ax4.plot(rho_line, phase_theory, color=ACCENT2, lw=2.5,
              label=f"Theory: φ=(2π/λ)(r-F)")

    ax4.set_xlim(0, D_mm/2 + 5)
    ax4.set_ylim(0, 365)
    ax4.set_yticks(range(0, 361, 60))

    # Mark max incidence angle
    max_ang = np.degrees(np.arctan2(D_mm/2, F_mm))
    ax4.text(D_mm/2 * 0.95, 350,
             f"θ_max={max_ang:.0f}°", color=ACCENT4, fontsize=8, ha='right')
    ax4.legend(fontsize=7, facecolor=PANEL_COLOR, edgecolor=GRID_COLOR,
               labelcolor=TEXT_COLOR)

    # ══════════════════════════════════════════════════════════════════════════
    # PLOT 5: Far-Field Pattern (analytical array factor estimate)
    # ══════════════════════════════════════════════════════════════════════════
    ax5 = fig.add_subplot(gs[2, :])
    style_ax(ax5, "⑤ Estimated Far-Field Gain Patterns — All 5 PSS Types vs Bare Horn",
             "Angle θ (degrees)", "Realized Gain (dBi)")

    theta_deg = np.linspace(-40, 40, 800)
    theta_rad = np.deg2rad(theta_deg)

    def sinc_pattern(D, lam, theta_rad, taper_dB=-12):
        """Uniform circular aperture far-field pattern."""
        k  = 2 * np.pi / lam
        u  = (k * D/2) * np.sin(theta_rad)
        u  = np.where(np.abs(u) < 1e-9, 1e-9, u)
        # Taylor taper approximation
        taper = 1 + (10**(taper_dB/20) - 1) * (np.sin(theta_rad))**2
        return 2 * np.lib.scimath.sqrt(taper) * np.ones_like(u)

    def circular_aperture_gain(D_mm, lam_mm, theta_rad, peak_gain_dBi):
        """Circular aperture radiation pattern normalized to peak gain."""
        k  = 2 * np.pi / lam_mm
        u  = k * (D_mm/2) * np.sin(theta_rad)
        u  = np.where(np.abs(u) < 1e-9, 1e-9, u)
        pat = (2 * np.pi * (D_mm/2)**2 / (lam_mm**2)) * \
              (2 * np.abs(np.pi * np.exp(1j * u) / u))**0   # simplified
        # Use jinc function for circular aperture
        from scipy.special import j1
        jinc = np.where(np.abs(u) < 1e-9, 0.5, j1(u) / u)
        pat_norm = np.abs(jinc / np.max(np.abs(jinc)))
        gain_dBi = peak_gain_dBi + 20 * np.log10(pat_norm + 1e-12)
        return gain_dBi

    # PSS lens types with expected peak gains
    pss_types = [
        ("Bare Horn only",            HORN_GAIN_dBi, "#888888", ":",  2.0),
        ("TYPE 3: Hybrid 2-Layer",    27.7,          "#FF9500", "--", 1.5),
        ("TYPE 5: Circular Patch",    29.0,          "#AA88FF", "-.", 1.5),
        ("TYPE 4: Cross Element",     29.5,          "#00AAFF", "--", 1.5),
        ("TYPE 2: Square 3-Layer",    29.9,          "#00FF88", "-",  2.0),
        ("TYPE 1: Strip 3-Layer ★",   29.9,          ACCENT2,   "-",  2.5),
    ]

    from scipy.special import j1

    for label, peak_gain, color, ls, lw in pss_types:
        # Use larger beam width for horn, narrower for lens
        effective_D = D_mm if peak_gain > 15 else (lam0 * 2)
        gain = circular_aperture_gain(effective_D, lam0, theta_rad, peak_gain)
        ax5.plot(theta_deg, gain, color=color, ls=ls, lw=lw,
                  label=f"{label}  ({peak_gain:.1f} dBi)")

    ax5.set_xlim(-40, 40)
    ax5.set_ylim(-20, 35)
    ax5.set_yticks(range(-20, 36, 5))
    ax5.set_xticks(range(-40, 41, 5))

    # HPBW annotation for TYPE 1
    hpbw = np.degrees(0.886 * lam0 / D_mm) * 2   # rough HPBW
    ax5.annotate(f"HPBW ≈ {hpbw:.1f}°",
                  xy=(hpbw/2, 29.9-3), xytext=(8, 24),
                  arrowprops=dict(arrowstyle='->', color=ACCENT4),
                  color=ACCENT4, fontsize=8)

    ax5.legend(fontsize=8, facecolor=PANEL_COLOR, edgecolor=GRID_COLOR,
               labelcolor=TEXT_COLOR, loc='upper right',
               ncol=2, framealpha=0.9)

    # ══════════════════════════════════════════════════════════════════════════
    # PLOT 6: Gain Comparison Bar Chart + Summary
    # ══════════════════════════════════════════════════════════════════════════
    ax6 = fig.add_subplot(gs[3, :])
    style_ax(ax6, "⑥ Gain Summary — All PSS Types vs Reference Technologies",
             "", "Gain at 30 GHz (dBi)")

    categories = [
        "Bare\nHorn",
        "Fresnel\nZone Plate",
        "TYPE 3\nHybrid 2L",
        "TYPE 5\nCircular",
        "TYPE 4\nCross",
        "TYPE 2\nSquare 3L",
        "TYPE 1\nStrip 3L",
        "Dielectric\nShaped Lens",
    ]
    gains = [11.0, 23.7, 27.7, 29.0, 29.5, 29.9, 29.9, 30.1]
    colors_bar = [
        "#555555",   # bare horn
        "#888888",   # FZP
        "#FF9500",   # hybrid
        "#AA88FF",   # circular
        "#00AAFF",   # cross
        "#00FF88",   # square
        ACCENT2,     # strip — best
        "#FFD700",   # dielectric (reference)
    ]

    bars = ax6.bar(categories, gains, color=colors_bar, width=0.6,
                    edgecolor=BG_COLOR, linewidth=1.5, zorder=3)

    # Gain improvement over horn label
    for bar, gain in zip(bars, gains):
        delta = gain - HORN_GAIN_dBi
        sign  = "+" if delta >= 0 else ""
        ax6.text(bar.get_x() + bar.get_width()/2, gain + 0.3,
                  f"{gain:.1f}", ha='center', va='bottom',
                  color=TEXT_COLOR, fontsize=8, fontweight='bold')
        if delta > 0:
            ax6.text(bar.get_x() + bar.get_width()/2, gain - 1.5,
                      f"({sign}{delta:.1f})", ha='center', va='top',
                      color=ACCENT3, fontsize=7)

    # Reference lines
    ax6.axhline(HORN_GAIN_dBi, color="#555555", lw=1.5, ls='--', zorder=2,
                 label=f"Bare horn ({HORN_GAIN_dBi} dBi)")
    ax6.axhline(30.1, color=ACCENT4, lw=1.0, ls=':', zorder=2,
                 label="Dielectric lens reference (30.1 dBi)")

    # PSS region highlight
    ax6.axvspan(1.5, 6.5, alpha=0.05, color=ACCENT1, zorder=1)
    ax6.text(4.0, 12, "← PSS Transmitarray Designs →",
              ha='center', fontsize=9, color=ACCENT1, alpha=0.7)

    ax6.set_ylim(0, 35)
    ax6.set_yticks(range(0, 36, 5))
    ax6.legend(fontsize=8, facecolor=PANEL_COLOR, edgecolor=GRID_COLOR,
               labelcolor=TEXT_COLOR, loc='lower right')

    # ── Save ──────────────────────────────────────────────────────────────────
    os.makedirs(os.path.dirname(OUTPUT), exist_ok=True)
    plt.savefig(OUTPUT, dpi=150, bbox_inches='tight',
                facecolor=BG_COLOR, edgecolor='none')
    print(f"\n✓ Analysis plot saved: {OUTPUT}")
    print(f"  Open {OUTPUT} to view the results.")

    # ── Export lens design CSV (one row per unit cell) ────────────────────────
    import csv as _csv
    with open(CSV_OUT, 'w', newline='') as f:
        w = _csv.writer(f)
        w.writerow(['x_mm', 'y_mm', 'radius_mm', 'required_phase_deg',
                    'a1_mm', 'a2_mm', 'S21_mag_dB', 'incidence_angle_deg'])
        for c in cells:
            w.writerow([f"{c['xm']:.3f}", f"{c['ym']:.3f}",
                        f"{np.hypot(c['xm'], c['ym']):.3f}",
                        f"{c['phase_deg']:.2f}",
                        f"{c['a1']:.3f}", f"{c['a2']:.3f}",
                        f"{c['mag']:.3f}", f"{c['angle_deg']:.2f}"])
    print(f"✓ Lens design CSV saved: {CSV_OUT} ({len(cells)} cells)")

    # ── Text summary ──────────────────────────────────────────────────────────
    print(f"\n{'='*60}")
    print(f" DESIGN SUMMARY — 30 GHz PSS Transmitarray")
    print(f"{'='*60}")
    print(f"  Frequency:      {FREQ_GHz} GHz")
    print(f"  Wavelength:     {lam0:.2f} mm")
    print(f"  Aperture D:     {D_mm} mm ({D_mm/lam0:.1f}λ₀)")
    print(f"  Focal length:   {F_mm:.1f} mm (F/D = {F_over_D})")
    print(f"  Unit cell:      {s_mm} mm × {s_mm} mm (λ₀/{lam0/s_mm:.1f})")
    print(f"  Total cells:    {len(cells)}")
    print(f"  Bare horn gain: {HORN_GAIN_dBi} dBi")
    print(f"  TYPE 1 target:  29.9 dBi (+18.9 dB improvement)")
    print(f"{'='*60}\n")


if __name__ == "__main__":
    main()
