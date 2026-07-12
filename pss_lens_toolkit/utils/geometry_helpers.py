"""
utils/geometry_helpers.py
──────────────────────────
HFSS scripting helper functions for drawing PSS metal sheets.
All dimensions in millimetres. Sheets only — NO substrate drawn.

These functions use the ANSYS Electronics Desktop (AEDT) Python API
via the win32com COM interface that HFSS exposes when running scripts.
"""

import os
import sys


def connect_hfss():
    """
    Connect to a running HFSS instance.
    HFSS must already be open with a project loaded.
    Returns (oDesktop, oProject, oDesign, oEditor).
    """
    try:
        import win32com.client as win32
        oApp = win32.Dispatch("Ansoft.ElectronicsDesktop.2024.2")
        oApp.RestoreWindow()
        oDesktop = oApp.GetAppDesktop()
    except Exception:
        try:
            # Fallback: try direct HFSS COM object
            import win32com.client as win32
            oDesktop = win32.GetActiveObject("Ansoft.ElectronicsDesktop")
        except Exception as e:
            raise RuntimeError(
                f"Cannot connect to HFSS.\n"
                f"Make sure HFSS 2024 R2 is open with a project loaded.\n"
                f"Error: {e}"
            )

    oProject = oDesktop.GetActiveProject()
    oDesign  = oProject.GetActiveDesign()
    oEditor  = oDesign.SetActiveEditor("3D Modeler")
    print(f"[HFSS] Connected to project: {oProject.GetName()}")
    print(f"[HFSS] Active design: {oDesign.GetName()}")
    return oDesktop, oProject, oDesign, oEditor


def set_units_mm(oEditor):
    """Set HFSS model units to millimetres."""
    oEditor.SetModelUnits(["NAME:Units Parameter", "Units:=", "mm", "Rescale:=", False])


def delete_objects_by_prefix(oEditor, prefix: str):
    """Delete all HFSS objects whose name starts with prefix."""
    try:
        all_objs = oEditor.GetObjectsInGroup("Sheets")
        to_delete = [o for o in all_objs if o.startswith(prefix)]
        if to_delete:
            oEditor.Delete(["NAME:Selections", "Selections:=", ",".join(to_delete)])
            print(f"[HFSS] Deleted {len(to_delete)} existing objects with prefix '{prefix}'")
    except Exception:
        pass   # Nothing to delete


def draw_rectangle_sheet(oEditor, name: str, x_ctr: float, y_ctr: float,
                          width: float, height: float, z_pos: float,
                          material: str = "copper"):
    """
    Draw a single rectangular sheet (2D object) at z = z_pos.
    x_ctr, y_ctr : center position in mm
    width         : dimension along X in mm
    height        : dimension along Y in mm
    """
    x0 = x_ctr - width / 2.0
    y0 = y_ctr - height / 2.0

    oEditor.CreateRectangle(
        ["NAME:RectangleParameters",
         "IsCovered:=", True,
         "XStart:=",  f"{x0:.6f}mm",
         "YStart:=",  f"{y0:.6f}mm",
         "ZStart:=",  f"{z_pos:.6f}mm",
         "Width:=",   f"{width:.6f}mm",
         "Height:=",  f"{height:.6f}mm",
         "WhichAxis:=", "Z"],
        ["NAME:Attributes",
         "Name:=",       name,
         "Flags:=",      "",
         "Color:=",      "(255 128 0)",
         "Transparency:=", 0,
         "PartCoordinateSystem:=", "Global",
         "MaterialName:=",  material,
         "SolveInside:=", False]
    )


def draw_cross_sheet(oEditor, name: str, x_ctr: float, y_ctr: float,
                     arm_length: float, arm_width: float, z_pos: float,
                     material: str = "copper"):
    """
    Draw a cross/plus element as two overlapping rectangles.
    arm_length : full length of each arm in mm
    arm_width  : width of each arm in mm
    """
    # Horizontal bar
    draw_rectangle_sheet(oEditor, name + "_H", x_ctr, y_ctr,
                         arm_length, arm_width, z_pos, material)
    # Vertical bar
    draw_rectangle_sheet(oEditor, name + "_V", x_ctr, y_ctr,
                         arm_width, arm_length, z_pos, material)


def draw_circle_sheet(oEditor, name: str, x_ctr: float, y_ctr: float,
                      radius: float, z_pos: float, material: str = "copper"):
    """Draw a circular patch at z = z_pos."""
    oEditor.CreateCircle(
        ["NAME:CircleParameters",
         "IsCovered:=", True,
         "XCenter:=",  f"{x_ctr:.6f}mm",
         "YCenter:=",  f"{y_ctr:.6f}mm",
         "ZCenter:=",  f"{z_pos:.6f}mm",
         "Radius:=",   f"{radius:.6f}mm",
         "WhichAxis:=", "Z",
         "NumSegments:=", "0"],
        ["NAME:Attributes",
         "Name:=",       name,
         "MaterialName:=",  material,
         "SolveInside:=", False]
    )


def assign_perfect_e(oEditor, oModule, obj_names: list, boundary_name: str):
    """Assign PerfectE (lossless copper) boundary to a list of sheet objects."""
    oModule.AssignPerfectE(
        ["NAME:" + boundary_name,
         "Objects:=", obj_names,
         "InfGroundPlane:=", False]
    )


def unite_objects(oEditor, obj_names: list, keep_originals: bool = False):
    """Unite a list of HFSS objects into one. Useful after drawing a cross."""
    if len(obj_names) < 2:
        return
    oEditor.Unite(
        ["NAME:Selections", "Selections:=", ",".join(obj_names)],
        ["NAME:UniteParameters", "KeepOriginals:=", keep_originals]
    )


def progress_bar(current: int, total: int, prefix: str = "Progress"):
    """Simple console progress bar."""
    pct = int(100 * current / max(total, 1))
    bar = "█" * (pct // 5) + "░" * (20 - pct // 5)
    print(f"\r[HFSS] {prefix}: [{bar}] {pct:3d}% ({current}/{total})", end="", flush=True)
    if current == total:
        print()


def batch_draw_strips(oEditor, cells: list, s_mm: float,
                      z_positions: list, a1_key: str = 'a1', a2_key: str = 'a2',
                      prefix: str = "PSS"):
    """
    Draw strip elements for all cells across all layers.

    cells      : list of dicts with keys 'xm','ym','a1','a2'
    s_mm       : unit cell size (strip length = s_mm, strip width = a)
    z_positions: list of Z heights for each layer (e.g. [0.0, 0.5, 1.0] mm)
    prefix     : object name prefix
    """
    total = len(cells) * len(z_positions)
    count = 0
    obj_names = []

    for li, z in enumerate(z_positions):
        a_key = a1_key if li != 1 else a2_key   # middle layer uses a2
        for ci, cell in enumerate(cells):
            a_val = cell[a_key]
            name  = f"{prefix}_L{li+1}_C{ci:04d}"

            if a_val > 0.05:   # skip if element too small (essentially air)
                draw_rectangle_sheet(oEditor, name,
                                     x_ctr=cell['xm'],
                                     y_ctr=cell['ym'],
                                     width=a_val,      # strip width (variable)
                                     height=s_mm,      # strip length (constant)
                                     z_pos=z)
                obj_names.append(name)

            count += 1
            if count % 50 == 0:
                progress_bar(count, total, f"Drawing {prefix}")

    progress_bar(total, total, f"Drawing {prefix}")
    print(f"[HFSS] Drew {len(obj_names)} strip sheets across {len(z_positions)} layers.")
    return obj_names


def batch_draw_squares(oEditor, cells: list, z_positions: list,
                       prefix: str = "PSS"):
    """
    Draw square patch elements for all cells across all layers.
    For square elements: outer layers use a1, middle uses a2.
    """
    total = len(cells) * len(z_positions)
    count = 0
    obj_names = []

    for li, z in enumerate(z_positions):
        a_key = 'a1' if li != 1 else 'a2'
        for ci, cell in enumerate(cells):
            a_val = cell[a_key]
            name  = f"{prefix}_L{li+1}_C{ci:04d}"

            if a_val > 0.05:
                draw_rectangle_sheet(oEditor, name,
                                     x_ctr=cell['xm'],
                                     y_ctr=cell['ym'],
                                     width=a_val,
                                     height=a_val,   # square: both sides equal
                                     z_pos=z)
                obj_names.append(name)

            count += 1
            if count % 50 == 0:
                progress_bar(count, total, f"Drawing {prefix}")

    progress_bar(total, total, f"Drawing {prefix}")
    print(f"[HFSS] Drew {len(obj_names)} square sheets across {len(z_positions)} layers.")
    return obj_names
