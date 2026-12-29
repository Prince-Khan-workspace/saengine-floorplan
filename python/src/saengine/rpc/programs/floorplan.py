# SAEngine: Structural Analysis Engine
# Copyright (C) 2026 SAEngine contributors
# SPDX-License-Identifier: AGPL-3.0-only
"""Floor Plan's JSON-RPC methods (registered by :mod:`saengine.rpc.host`).

- ``architecture/importIfc`` ``{path, architectureText?, floorPlanText}`` -> an architect's IFC
  walls, doors, windows and spaces adopted into the architecture, with what was skipped (in a
  worker thread)
- ``architecture/inspectDrawing`` ``{path}`` -> an architect's DWG/DXF: its layers, unit and a
  preview, for the layer-mapping step (in a worker thread)
- ``architecture/importDrawing`` ``{path, architectureText?, floorPlanText, options}`` -> an
  architect's DWG/DXF plan's walls, doors, windows and room names adopted onto one story, with
  what was skipped (in a worker thread)
- ``architecture/check`` ``{architectureText, floorPlanText?}`` -> the architecture's problems and
  its rooms' net outlines and areas
- ``architecture/ramps`` ``{architectureText, settingsText?}`` -> every ramp checked against the
  code pack's ramp rules (gradient, flight, width, landings, handrails)
- ``structure/shapeGeometry`` ``{shape}`` -> a parametric shape's members, areas and supports
- ``structure/importGeometry`` ``{path, options, objectsText?}`` -> a DXF, DWG, IFC or Rhino
  file's
- ``workbook/export`` ``{outPath, floorPlanText, objectsText?, loadsText?}`` -> ``{ok, path,
  sheets}``: grids, stories, members, sections and member loads as an Excel workbook;
  ``workbook/import`` ``{path, floorPlanText, objectsText?, loadsText?}`` -> ``{ok, problems,
  diff, texts, changed}``: an edited workbook validated, with the new files and what changed
  (``saengine.library.workbook``; in a worker thread)
- ``structure/insert`` ``{structureText, geometry}`` -> the structural model with them added
- ``structure/runScript`` ``{structureText, scriptPath}`` -> the model a script built
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from saengine.codes.report_clauses import in_force
from saengine.rpc.common import (
    _load_building,
    _load_objects,
    _messages,
    _pack_guard,
    _panel_json,
    register_components,
    register_drawing_files,
    register_plot_check,
)
from saengine.rpc.shared import _first_line, _read_text


def architecture_import_ifc(
    path: str, architecture_text: str | None, floor_plan_text: str
) -> dict[str, Any]:
    """Adopts an architect's IFC (walls, doors, windows, spaces) into the architecture:
    ``{"architecture": <json>, "summary": {"adopted", "skipped", "notes"}}`` or ``{"problems"}``.
    """
    from pydantic import ValidationError

    from saengine.bim.architecture_ifc import import_architecture
    from saengine.library.architecture import parse as parse_architecture
    from saengine.library.export import library_json
    from saengine.library.floorplan import FloorPlan

    try:
        architecture = parse_architecture(architecture_text)
        floor_plan = FloorPlan.model_validate_json(floor_plan_text)
    except (ValidationError, ValueError) as exc:
        return {"problems": [_first_line(exc)]}
    if not floor_plan.stories:
        return {"problems": ["The floor plan has no stories to put the architecture on."]}
    elevations = {s.id: s.elevation for s in floor_plan.stories}
    try:
        result, summary = import_architecture(path, architecture, elevations)
    except (OSError, RuntimeError, ValidationError, ValueError) as exc:
        return {"problems": [f"The IFC could not be read: {_first_line(exc)}"]}
    data = library_json(result)
    # The adopted items as the editor writes them: without their default values.
    for key in ("walls", "doors", "windows", "rooms", "separators"):
        data[key] = [
            item.model_dump(mode="json", by_alias=True, exclude_none=True, exclude_defaults=True)
            for item in getattr(result, key)
        ]
    return {"architecture": data, "summary": summary}


def architecture_inspect_drawing(path: str) -> dict[str, Any]:
    """An architect's DWG/DXF for the layer-mapping step: its layers (entity counts, block names,
    sample texts), unit and a preview (``saengine.library.architecture_dxf.inspect_drawing``), or
    ``{"problems"}``."""
    from saengine.library.architecture_dxf import inspect_drawing
    from saengine.library.dwg import DwgError

    try:
        return inspect_drawing(path)
    except (DwgError, OSError, ValueError) as exc:
        return {"problems": [f"The drawing could not be read: {_first_line(exc)}"]}
    except Exception as exc:  # noqa: BLE001 - ezdxf raises its own errors for broken files
        return {"problems": [f"The drawing could not be read: {_first_line(exc)}"]}


def architecture_import_drawing(
    path: str, architecture_text: str | None, floor_plan_text: str, options: dict[str, Any]
) -> dict[str, Any]:
    """Adopts an architect's DWG/DXF plan (walls, doors, windows, room names) onto one story:
    ``{"architecture": <json>, "summary": {"adopted", "skipped", "notes", "replaced"}}`` or
    ``{"problems"}``. ``options``: see ``saengine.library.architecture_dxf.import_drawing``."""
    from pydantic import ValidationError

    from saengine.library.architecture import parse as parse_architecture
    from saengine.library.architecture_dxf import import_drawing
    from saengine.library.dwg import DwgError
    from saengine.library.export import library_json
    from saengine.library.floorplan import FloorPlan

    try:
        architecture = parse_architecture(architecture_text)
        floor_plan = FloorPlan.model_validate_json(floor_plan_text)
    except (ValidationError, ValueError) as exc:
        return {"problems": [_first_line(exc)]}
    elevations = {s.id: s.elevation for s in floor_plan.stories}
    try:
        result, summary = import_drawing(path, architecture, elevations, options or {})
    except (DwgError, OSError, ValidationError, ValueError) as exc:
        return {"problems": [f"The drawing could not be imported: {_first_line(exc)}"]}
    data = library_json(result)
    # The adopted items as the editor writes them: without their default values.
    for key in ("walls", "doors", "windows", "rooms", "separators"):
        data[key] = [
            item.model_dump(mode="json", by_alias=True, exclude_none=True, exclude_defaults=True)
            for item in getattr(result, key)
        ]
    return {"architecture": data, "summary": summary}


def architecture_check(
    architecture_text: str, floor_plan_text: str | None, objects_text: str | None = None
) -> dict[str, Any]:
    """Problems of the architecture, with its rooms' net floor outlines and areas:
    ``{"problems", "rooms": {id: {"outline", "area"}}}`` (areas in m²). The floor plan's walls
    bound the rooms too, at the thicknesses of ``objects_text`` (04 Objects)."""
    from pydantic import ValidationError

    from saengine.library.architecture import check, parse, room_boundary, with_floor_plan_walls
    from saengine.library.floorplan import FloorPlan

    try:
        architecture = parse(architecture_text)
    except (ValidationError, ValueError) as exc:
        return {"problems": [_first_line(exc)], "rooms": {}}
    floor_plan = None
    if floor_plan_text:
        try:
            floor_plan = FloorPlan.model_validate_json(floor_plan_text)
        except (ValidationError, ValueError):
            floor_plan = None
    rooms: dict[str, Any] = {}
    if floor_plan is not None:
        objects = None
        if objects_text:
            try:
                objects = json.loads(objects_text)
            except ValueError:
                objects = None
        with_floor_plan_walls(architecture, floor_plan, objects)
        elevations = {s.id: s.elevation for s in floor_plan.stories}
        for room in architecture.rooms:
            boundary = room_boundary(architecture, room, elevations)
            if boundary is not None:
                rooms[room.id] = {
                    "outline": [list(p) for p in list(boundary[1].exterior.coords)[:-1]],
                    "area": boundary[1].area / 1e6,
                }
    return {"problems": check(architecture, floor_plan), "rooms": rooms}


def architecture_ramps(architecture_text: str, settings_text: str | None) -> dict[str, Any]:
    """Every ramp of the architecture checked against the ramp rules of the code pack the
    settings choose (``saengine.design.ramps.check_ramps``), or ``{"problems"}``."""
    from pydantic import ValidationError

    from saengine.design.ramps import check_ramps
    from saengine.library.architecture import parse
    from saengine.library.settings import ProjectSettings

    try:
        architecture = parse(architecture_text)
    except (ValidationError, ValueError) as exc:
        return {"problems": [_first_line(exc)], "ramps": []}
    settings = None
    if settings_text:
        try:
            settings = ProjectSettings.model_validate_json(settings_text)
        except (ValidationError, ValueError):
            settings = None
    return {"problems": [], **check_ramps(architecture, settings)}


def shape_geometry(shape: dict[str, Any]) -> dict[str, Any]:
    """The members, areas and supports of a parametric shape, to preview and insert.

    Returns the geometry (see ``saengine.library.shapes.Geometry.to_json``) or ``{"problems"}``.
    """
    from pydantic import ValidationError

    from saengine.library.shapes import ShapeInput
    from saengine.library.shapes import shape_geometry as build

    try:
        parsed = ShapeInput.model_validate({"shape": shape}).shape
    except ValidationError as exc:
        problems = []
        for e in exc.errors():
            field = ".".join(str(p) for p in e["loc"][2:])  # without "shape" and the kind
            message = e["msg"].removeprefix("Value error, ")
            problems.append(f"{field}: {message}" if field else message[:1].upper() + message[1:])
        return {"problems": problems}
    return build(parsed).to_json()


def import_geometry(path: str, options: dict[str, Any], objects_text: str | None) -> dict[str, Any]:
    """The geometry of a DXF, IFC or Rhino file, typed with the options and object types."""
    import json

    from pydantic import ValidationError

    from saengine.library.dwg import DwgError
    from saengine.library.importers import ImportOptions
    from saengine.library.importers import import_geometry as read

    try:
        parsed = ImportOptions.model_validate(options)
    except ValidationError as exc:
        return {"problems": _messages(exc, "Options")}
    kinds: dict[str, str] = {}
    try:
        objects = json.loads(objects_text) if objects_text else {}
        kinds = {
            o["id"]: o["kind"] for o in objects.get("objects", []) if "id" in o and "kind" in o
        }
    except (json.JSONDecodeError, AttributeError, TypeError):
        pass  # no layer-named types then
    try:
        return read(path, parsed, kinds).to_json()
    except DwgError as exc:  # names the file already
        return {"problems": [str(exc)]}
    except Exception as exc:  # noqa: BLE001 - unreadable files are reported to the user
        return {"problems": [f"{Path(path).name}: {exc}"]}


def workbook_export(
    out_path: str, floor_plan_text: str, objects_text: str | None, loads_text: str | None
) -> dict[str, Any]:
    """The model as an Excel workbook (``saengine.library.workbook``): ``{"ok", "path",
    "sheets"}`` or ``{"ok": False, "message"}``."""
    from saengine.library.workbook import export_workbook

    try:
        return {"ok": True, **export_workbook(out_path, floor_plan_text, objects_text, loads_text)}
    except (OSError, ValueError) as exc:
        return {"ok": False, "message": str(exc)}


def workbook_import(
    path: str, floor_plan_text: str, objects_text: str | None, loads_text: str | None
) -> dict[str, Any]:
    """An edited model workbook read against the current files: ``{"ok", "problems", "diff",
    "texts", "changed"}`` (``saengine.library.workbook.import_workbook``)."""
    from saengine.library.workbook import import_workbook

    try:
        return import_workbook(path, floor_plan_text, objects_text, loads_text)
    except (OSError, ValueError) as exc:
        return {"ok": False, "problems": [str(exc)], "diff": {}, "texts": {}, "changed": []}


def insert_geometry(structure_text: str, geometry: dict[str, Any]) -> dict[str, Any]:
    """The structural model with previewed geometry added: ``{"text", "ids", "skipped"}``."""
    import json

    from pydantic import ValidationError

    from saengine.library.shapes import Geometry, insert
    from saengine.library.structure import StructuralModel

    try:
        model = StructuralModel.model_validate_json(structure_text)
        result, ids, skipped = insert(model, Geometry.from_json(geometry))
    except ValidationError as exc:
        return {"problems": _messages(exc, "Structural model")}
    data = result.model_dump(mode="json", by_alias=True, exclude_none=True)
    return {
        "text": json.dumps(data, indent="\t", ensure_ascii=False) + "\n",
        "ids": ids,
        "skipped": skipped,
    }


def run_script(structure_text: str, script_path: str) -> dict[str, Any]:
    """Runs a structural model script (see ``saengine.library.script``)."""
    from pydantic import ValidationError

    from saengine.library.script import run_script as run

    try:
        return run(structure_text, script_path)
    except ValidationError as exc:
        return {"error": "; ".join(_messages(exc, "Structural model")), "output": ""}


def _load_arch(root: Path, notes: list[str]) -> Any:
    from saengine.library import architecture

    raw = _read_text(root / "05 Floor Plan/architecture.json")
    if raw is None:
        notes.append("05 Floor Plan/architecture.json not found; using empty architectural model.")
        return architecture.Architecture()
    try:
        return architecture.parse(raw)
    except Exception as exc:  # noqa: BLE001
        notes.append(f"Architecture parse warning: {_first_line(exc)}")
        return architecture.Architecture()


@_pack_guard
def architecture_rooms_check(project_root: str) -> dict[str, Any]:
    """Audit architectural rooms, enclosures, areas, doors/windows, and floor-plan alignment."""
    from saengine.bim import architecture_ifc
    from saengine.library import architecture

    root = Path(project_root)
    notes: list[str] = []
    arch = _load_arch(root, notes)
    building = _load_building(root, notes)
    fp = None
    fp_raw = _read_text(root / "05 Floor Plan/floor-plan.json")
    if fp_raw:
        try:
            from saengine.library.floorplan import FloorPlan

            fp = FloorPlan.model_validate_json(fp_raw)
        except Exception:  # noqa: BLE001
            fp = None

    issues = architecture.check(arch, floor_plan=fp)
    summary_counts = architecture_ifc.architecture_summary(arch)
    elevations = (
        {s.id: float(s.elevation) for s in building.stories} if building is not None else {}
    )

    room_rows: list[dict[str, Any]] = []
    for room in arch.rooms:
        area_m2 = None
        try:
            bnd = architecture.room_boundary(arch, room, elevations)
            if bnd and hasattr(bnd[0], "area"):
                area_m2 = float(bnd[0].area) / 1e6
        except Exception:  # noqa: BLE001
            area_m2 = None
        room_rows.append(
            {
                "id": room.id,
                "name": getattr(room, "name", room.id),
                "story": room.story,
                "areaM2": area_m2,
            }
        )

    return _panel_json(
        {
            "summary": {
                **summary_counts,
                "roomCount": len(arch.rooms),
                "issueCount": len(issues),
            },
            "rooms": room_rows,
            "problems": issues,
            "notes": notes,
        }
    )


@_pack_guard
def architecture_massing_floors(project_root: str) -> dict[str, Any]:
    """Compute conceptual mass volumes and floor-by-floor GFA areas and FAR summary."""
    from saengine.library import massing

    root = Path(project_root)
    notes: list[str] = []
    arch = _load_arch(root, notes)
    masses = list(arch.masses or [])
    if not masses:
        notes.append("No conceptual masses defined in Architecture; showing empty mass schedule.")
        return _panel_json(
            {"summary": {"massCount": 0, "totalVolumeM3": 0.0}, "masses": [], "notes": notes}
        )

    report = massing.mass_floor_area_report(masses)
    rows = [
        {
            "id": m.id,
            "name": m.name,
            "kind": m.kind,
            "heightMm": m.height,
            "volumeM3": massing.mass_volume_m3(m),
            "floors": len(massing.mass_floors(m)),
        }
        for m in masses
    ]
    return _panel_json(
        {
            "summary": {
                "massCount": len(masses),
                "totalVolumeM3": sum(r["volumeM3"] for r in rows),
                "totalFloorAreaM2": report.get("totalArea", 0.0)
                if isinstance(report, dict)
                else 0.0,
            },
            "masses": rows,
            "report": report,
            "notes": notes,
        }
    )


@_pack_guard
def architecture_roof_ceiling_curtain(project_root: str) -> dict[str, Any]:
    """Inspect roof face slopes/areas, suspended ceiling soffit voids, and curtain wall grids."""
    from saengine.library import architecture, roof_geometry

    root = Path(project_root)
    notes: list[str] = []
    arch = _load_arch(root, notes)
    building = _load_building(root, notes)
    _, objs = _load_objects(root, notes)
    elevations = (
        {s.id: float(s.elevation) for s in building.stories} if building is not None else {}
    )

    roof_rows: list[dict[str, Any]] = []
    for rf in arch.roofs:
        geom = roof_geometry.compute_roof_geometry(rf)
        roof_rows.append(
            {
                "id": rf.id,
                "kind": geom.kind,
                "faces": len(geom.faces),
                "planAreaM2": geom.plan_area / 1e6,
                "slopedAreaM2": geom.sloped_area / 1e6,
            }
        )

    ceiling_rows: list[dict[str, Any]] = []
    for cl in arch.ceilings:
        area = architecture.ceiling_area(arch, cl, elevations)
        vc = None
        if building is not None:
            try:
                vc = architecture.ceiling_void_check(arch, building, objs, cl.story)
            except Exception:  # noqa: BLE001
                vc = None
        ceiling_rows.append(
            {
                "id": cl.id,
                "story": cl.story,
                "areaM2": area / 1e6 if area > 500 else area,
                "voidMm": vc.void_depth if vc else None,
            }
        )

    curtain_rows: list[dict[str, Any]] = []
    for cw in arch.curtainWalls:
        lay = architecture.curtain_wall_layout(arch, cw, elevations)
        curtain_rows.append(
            {
                "id": cw.id,
                "panels": len(lay.panels) if lay else 0,
                "mullions": len(lay.mullions) if lay else 0,
                "areaM2": lay.area_m2 if lay else 0.0,
            }
        )

    if not roof_rows and not ceiling_rows and not curtain_rows:
        notes.append(
            "No roofs, ceilings, or curtain walls modeled in 05 Floor Plan/architecture.json."
        )

    return _panel_json(
        {
            "summary": {
                "roofCount": len(roof_rows),
                "ceilingCount": len(ceiling_rows),
                "curtainWallCount": len(curtain_rows),
            },
            "roofs": roof_rows,
            "ceilings": ceiling_rows,
            "curtainWalls": curtain_rows,
            "notes": notes,
        }
    )


@_pack_guard
def architecture_point_cloud_status(project_root: str, *, path: str = "") -> dict[str, Any]:
    """Scan project underlays for point clouds / DXF files and inspect header counts if given."""
    from saengine.library import point_cloud

    root = Path(project_root)
    notes: list[str] = []
    exts = {".ply", ".las", ".laz", ".xyz", ".pts", ".e57"}
    files: list[dict[str, Any]] = []
    underlay_dir = root / "05 Floor Plan/Underlays"
    search_dirs = [underlay_dir, root / "05 Floor Plan"]
    seen: set[Path] = set()
    for d in search_dirs:
        if d.is_dir():
            for f in sorted(d.iterdir()):
                if (
                    f.is_file()
                    and f not in seen
                    and (f.suffix.lower() in exts or f.suffix.lower() in {".dxf", ".pdf"})
                ):
                    seen.add(f)
                    files.append(
                        {
                            "name": f.name,
                            "ext": f.suffix.lower(),
                            "sizeKb": f.stat().st_size / 1024.0,
                        }
                    )

    loaded_pts = None
    if path.strip():
        target = Path(path.strip())
        if not target.is_absolute():
            target = root / target
        try:
            cloud = point_cloud.read_cloud(target)
            loaded_pts = len(cloud) if hasattr(cloud, "__len__") else None
        except Exception as exc:  # noqa: BLE001
            notes.append(f"Point cloud read error: {_first_line(exc)}")
    elif not any(f["ext"] in exts for f in files):
        notes.append("No .ply/.las/.xyz point cloud found in 05 Floor Plan/Underlays.")

    return _panel_json(
        {
            "summary": {"underlayFiles": len(files), "loadedPoints": loaded_pts},
            "files": files,
            "notes": notes,
        }
    )


@_pack_guard
def studies_plot_planning(project_root: str) -> dict[str, Any]:
    """Check site plot geometry, municipal setbacks, FAR/GC coverage, and encroachments."""
    from saengine.geo import planning, plot

    root = Path(project_root)
    notes: list[str] = []
    site_raw = _read_text(root / "05 Floor Plan/site.json")
    fp_raw = _read_text(root / "05 Floor Plan/floor-plan.json")
    obj_raw = _read_text(root / "04 Objects/objects.json")
    bim_raw = _read_text(root / "06 BIM/bim.json")
    set_raw = _read_text(root / "02 Project Settings/project-settings.json")

    site = None
    if site_raw:
        try:
            from saengine.library.settings import Site

            site = Site.model_validate_json(site_raw)
        except Exception:  # noqa: BLE001
            site = None

    desc = plot.describe(site) if site is not None else None
    enc = plot.encroachments(site, fp_raw, obj_raw) if site is not None else {}
    plan = None
    with in_force(root):
        fa = planning.floor_areas(bim_raw)
        if site is not None:
            plan = planning.check(site, bim_text=bim_raw, settings_text=set_raw)

    if site is None:
        notes.append("Site boundary (05 Floor Plan/site.json) not defined; computed BIM GFA only.")

    return _panel_json(
        {
            "summary": {
                "siteDefined": site is not None,
                "plotAreaM2": desc.get("areaM2") if isinstance(desc, dict) else None,
                "gfaM2": fa.get("totalM2") if isinstance(fa, dict) else None,
                "encroachmentCount": len(enc.get("encroachments", []))
                if isinstance(enc, dict)
                else 0,
            },
            "planning": plan or {},
            "floorAreas": fa or {},
            "notes": notes,
        }
    )


def register(server: Any) -> None:
    """Adds Floor Plan's methods."""
    from saengine.rpc.host import _in_worker, _plain

    register_drawing_files(server)
    register_components(server)
    register_plot_check(server)

    @server.feature("architecture/importIfc")
    @_in_worker  # IfcOpenShell meshes every wall, door, window and space
    def _architecture_import_ifc(params: Any) -> dict[str, Any]:
        args = _plain(params)
        return architecture_import_ifc(
            args["path"], args.get("architectureText"), args["floorPlanText"]
        )

    @server.feature("architecture/inspectDrawing")
    @_in_worker  # a DWG is converted first; a large plan takes seconds
    def _architecture_inspect_drawing(params: Any) -> dict[str, Any]:
        return architecture_inspect_drawing(_plain(params)["path"])

    @server.feature("architecture/importDrawing")
    @_in_worker
    def _architecture_import_drawing(params: Any) -> dict[str, Any]:
        args = _plain(params)
        return architecture_import_drawing(
            args["path"], args.get("architectureText"), args["floorPlanText"], args.get("options")
        )

    @server.feature("architecture/check")
    def _architecture_check(params: Any) -> dict[str, Any]:
        args = _plain(params)
        return architecture_check(
            args["architectureText"], args.get("floorPlanText"), args.get("objectsText")
        )

    @server.feature("architecture/ramps")
    def _architecture_ramps(params: Any) -> dict[str, Any]:
        args = _plain(params)
        return architecture_ramps(args["architectureText"], args.get("settingsText"))

    @server.feature("structure/shapeGeometry")
    def _shape_geometry(params: Any) -> dict[str, Any]:
        return shape_geometry(_plain(params)["shape"])

    @server.feature("structure/importGeometry")
    @_in_worker  # a DWG is converted first (seconds)
    def _import_geometry(params: Any) -> dict[str, Any]:
        args = _plain(params)
        return import_geometry(args["path"], args.get("options") or {}, args.get("objectsText"))

    @server.feature("workbook/export")
    @_in_worker
    def _workbook_export(params: Any) -> dict[str, Any]:
        args = _plain(params)
        return workbook_export(
            args["outPath"], args["floorPlanText"], args.get("objectsText"), args.get("loadsText")
        )

    @server.feature("workbook/import")
    @_in_worker
    def _workbook_import(params: Any) -> dict[str, Any]:
        args = _plain(params)
        return workbook_import(
            args["path"], args["floorPlanText"], args.get("objectsText"), args.get("loadsText")
        )

    @server.feature("structure/insert")
    def _insert_geometry(params: Any) -> dict[str, Any]:
        args = _plain(params)
        return insert_geometry(args["structureText"], args["geometry"])

    @server.feature("structure/runScript")
    def _run_script(params: Any) -> dict[str, Any]:
        args = _plain(params)
        return run_script(args["structureText"], args["scriptPath"])

    @server.feature("architecture/roomsCheck")
    def _architecture_rooms_check(params: Any) -> dict[str, Any]:
        args = _plain(params)
        return architecture_rooms_check(args["projectRoot"])

    @server.feature("architecture/massingFloors")
    def _architecture_massing_floors(params: Any) -> dict[str, Any]:
        args = _plain(params)
        return architecture_massing_floors(args["projectRoot"])

    @server.feature("architecture/roofCeilingCurtain")
    def _architecture_roof_ceiling_curtain(params: Any) -> dict[str, Any]:
        args = _plain(params)
        return architecture_roof_ceiling_curtain(args["projectRoot"])

    @server.feature("architecture/pointCloudStatus")
    def _architecture_point_cloud_status(params: Any) -> dict[str, Any]:
        args = _plain(params)
        return architecture_point_cloud_status(
            args["projectRoot"],
            path=str(args.get("path") or ""),
        )

    @server.feature("studies/plotPlanning")
    def _studies_plot_planning(params: Any) -> dict[str, Any]:
        args = _plain(params)
        return studies_plot_planning(args["projectRoot"])
