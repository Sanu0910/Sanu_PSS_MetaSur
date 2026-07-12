# How to Export Unit Cell S21 Data from HFSS

## After Running the Parametric Sweep:

1. In HFSS, go to: **Results → Create Modal Solution Data Report → Rectangular Plot**

2. Set:
   - Category: S Parameter
   - Quantity: S(Port2, Port1)  [this is S21 — transmission]
   - Function: dB  (for magnitude)
   
3. Click **New Report** → you get the S21 magnitude plot

4. For Phase: Repeat above but set Function: **ang_deg**

5. To export: Right-click the plot → **Export to File** → choose CSV

6. Repeat for both Magnitude and Phase, or use the combined export below.

## Recommended: Combined Export via HFSS Macro

In HFSS: Tools → Run Script → paste this:

```python
import ScriptEnv
ScriptEnv.Initialize("Ansoft.ElectronicsDesktop")
oDesktop = ScriptEnv.GetDesktop()
oProject = oDesktop.GetActiveProject()
oDesign = oProject.GetActiveDesign()
oModule = oDesign.GetModule("ReportSetup")

# Export S21 magnitude and phase together
oModule.ExportToFile("S21_sweep", "C:/your_path/hfss_s21_sweep.csv")
```

## CSV Format Required by This Toolkit

```
a1_mm,a2_mm,S21_mag_dB,S21_phase_deg
0.1,0.1,-0.45,12.3
0.1,0.3,-0.52,18.7
0.1,0.5,-0.61,25.1
...
```

## If Your HFSS CSV Has Different Column Names

Open `utils/database_builder.py` and edit the column name mappings at the top of the file.
