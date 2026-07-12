# PSS Transmitarray Lens Toolkit
## ANSYS HFSS 2024 R2 | 30 GHz Ka-Band | Horn Antenna Gain Enhancement

---

## WHAT THIS TOOLKIT DOES
Generates Phase-Shifting Surface (PSS) transmitarray lens layouts **as thin metal sheets only** (no substrate drawn) for ANSYS HFSS. The lens collimates your horn's spherical wavefront into a plane wave — boosting gain by +15 to +20 dB.

---

## DIRECTORY STRUCTURE

```
pss_lens_toolkit/
│
├── README.md                        ← YOU ARE HERE
│
├── unit_cell_results/
│   └── put_your_hfss_sweep_csv.csv  ← Drop your HFSS parametric sweep CSV here
│
├── utils/
│   ├── phase_calculator.py          ← Computes required phase at each cell
│   ├── database_builder.py          ← Builds lookup table from HFSS CSV
│   └── geometry_helpers.py          ← Helper functions for HFSS drawing
│
├── pss_types/
│   ├── 01_strip_3layer_fresnel.py   ← TYPE 1: 3-Layer Strip PSS (best gain, polarization sensitive)
│   ├── 02_square_3layer_polind.py   ← TYPE 2: 3-Layer Square PSS (polarization independent)
│   ├── 03_hybrid_2layer.py          ← TYPE 3: 2-Layer Hybrid PSS+FZP (simplest, good gain)
│   ├── 04_cross_element.py          ← TYPE 4: Cross/Jerusalem element (dual-band capable)
│   └── 05_circular_patch.py         ← TYPE 5: Circular patch PSS (wide-angle incidence)
│
├── analysis_plots/
│   └── quick_analysis.py            ← Run this for visual analysis of your design
│
└── docs/
    └── hfss_export_guide.md         ← How to export CSV from HFSS after unit cell sweep
```

---

## QUICK START — 5 STEPS

### STEP 1: Simulate Unit Cell in HFSS
1. Open HFSS 2024 R2 → New Driven Modal project
2. Draw single unit cell (3mm × 3mm × substrate thickness)
3. Set boundaries: PerfectE on XZ faces, PerfectH on YZ faces
4. Add Floquet ports top and bottom
5. Run parametric sweep: a1 = 0.1→2.9mm, a2 = 0.1→2.9mm (step 0.2mm)
6. Export S21 data (see docs/hfss_export_guide.md)

### STEP 2: Place CSV in unit_cell_results/
```
unit_cell_results/hfss_s21_sweep.csv
```
Format expected:
```
a1_mm, a2_mm, S21_mag_dB, S21_phase_deg
0.1, 0.1, -0.45, 12.3
0.1, 0.3, -0.52, 18.7
...
```

### STEP 3: Run Quick Analysis (Optional but Recommended)
```bash
python analysis_plots/quick_analysis.py
```
This generates plots showing phase coverage, amplitude map, and phase profile.

### STEP 4: Choose Your PSS Type and Run
```bash
# TYPE 1: Best gain, strips (start here)
python pss_types/01_strip_3layer_fresnel.py

# TYPE 2: Polarization independent, squares
python pss_types/02_square_3layer_polind.py

# TYPE 3: Simplest design, hybrid
python pss_types/03_hybrid_2layer.py
```

### STEP 5: Script Runs in HFSS Automatically
Each script connects to HFSS, draws the PSS metal sheets, and positions the horn. Then you run simulation normally in HFSS.

---

## KEY DESIGN PARAMETERS (Edit in each script)

| Parameter | Default Value | Description |
|-----------|--------------|-------------|
| FREQ_GHz | 30 | Design frequency |
| D_mm | 153 | Aperture diameter |
| F_over_D | 0.5 | Focal ratio |
| s_mm | 3.0 | Unit cell size |
| HORN_GAIN_dBi | 11 | Your horn's gain |

---

## EXPECTED GAIN IMPROVEMENT

| PSS Type | Expected Gain | Over Bare Horn |
|----------|--------------|----------------|
| 3-Layer Strip Fresnel | ~29.9 dBi | +18.9 dB |
| 3-Layer Square (pol-ind) | ~29.9 dBi | +18.9 dB |
| 2-Layer Hybrid | ~27.7 dBi | +16.7 dB |
| Cross Element | ~29.5 dBi | +18.5 dB |
| Circular Patch | ~29.0 dBi | +18.0 dB |

---

## TROUBLESHOOTING

**Script cannot connect to HFSS:**
→ Make sure HFSS is open with a project loaded before running the script
→ Run HFSS as Administrator on Windows

**Phase range < 200° in your database:**
→ Your unit cell needs more layers or larger element size range
→ Check substrate thickness = λ₀/10 total for 3-layer

**Gain doesn't improve after adding PSS:**
→ Horn phase center is NOT at focal point F = 76.5mm from PSS center
→ Verify F/D = 0.5 and recalculate F

**Elements look too small/large:**
→ Check HFSS model units match script units (all scripts use mm)

---

## REFERENCE
Gagnon, Petosa, McNamara — "Research and Development on Phase-Shifting Surfaces"
IEEE Antennas and Propagation Magazine, Vol. 55, No. 2, April 2013
