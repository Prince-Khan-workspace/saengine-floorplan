# SAEngine Floor Plan

The engineer lays out the building here: grids, storeys, columns, beams, walls and slabs on each storey, and the line and point loads on them. Each storey can also carry 2D CAD drafting, annotation and an underlay from the architect. The architecture layer, with walls, doors, windows, rooms and roofs, is edited on the same grid.

> **Status: first export, 0.1.0.** This repository holds the code of SAEngine Floor Plan: its Python modules, its screens, its tests and its program definition; the history of its files comes from [saengine](https://github.com/Prince-Khan-workspace/saengine), at commit `78c2f2f9af95`. Exported files are edited there and arrive here with the next export; this repository's own files are described in [AGENTS.md](AGENTS.md).

## Tabs

| Tab | What is on it |
| --- | --- |
| **Plan** | Grids and storeys, member placing and editing tools, typical floors, the members table, member properties and releases, diaphragms, model checks, the architecture layer and coordination tools. |
| **Draft** | Drawing, modify, selection, block, constraint and layer commands, underlays, DXF, DWG, PDF and point cloud input, and conversion of drafted shapes into members. |
| **Loads** | Line and point loads on members, load zones and areas, and the snow, ponding, equipment and pattern load calculators. |
| **Annotate** | Text, dimensions, leaders, tables, centre marks and their styles. |

## What the code already does

These exist in the single app today and move here.

- Stores grids, storeys and members, with members placed relative to grid intersections so they follow a moved grid line. ([floorplan.py](https://github.com/Prince-Khan-workspace/saengine/blob/beta/python/src/saengine/library/floorplan.py))
- Places, moves, copies and deletes columns, beams, walls and slabs on a storey, with window selection and a command line. ([floorPlanEditor.ts](https://github.com/Prince-Khan-workspace/saengine/blob/beta/workbench/src/vs/workbench/contrib/saengineCad/browser/floorPlanEditor.ts))
- Repeats a typical floor on other storeys and applies later edits to all of them. ([floorPlanTypical.ts](https://github.com/Prince-Khan-workspace/saengine/blob/beta/workbench/src/vs/workbench/contrib/saengineCad/browser/floorPlanTypical.ts))
- Provides 2D drafting commands for drawing, modifying, blocks, hatches, dimensions, constraints and external references. ([COMMANDS.md](https://github.com/Prince-Khan-workspace/saengine/blob/beta/packages/cad-editor/COMMANDS.md))
- Keeps line and point loads on members in a separate loads file, including wall loads worked out from wall type and height. ([line_loads.py](https://github.com/Prince-Khan-workspace/saengine/blob/beta/python/src/saengine/library/line_loads.py))
- Edits walls, doors, windows, rooms, ceilings, roofs, ramps and other architectural elements on the floor plan's grid. ([architectureEditor.ts](https://github.com/Prince-Khan-workspace/saengine/blob/beta/workbench/src/vs/workbench/contrib/saengineCad/browser/architectureEditor.ts))
- Reads an architect's DXF plan, or a DWG through a separate converter, into the architecture layer. ([architecture_dxf.py](https://github.com/Prince-Khan-workspace/saengine/blob/beta/python/src/saengine/library/architecture_dxf.py))
- Turns the vector linework of a PDF page into a DXF underlay. ([pdf_underlay.py](https://github.com/Prince-Khan-workspace/saengine/blob/beta/python/src/saengine/library/pdf_underlay.py))
- Exports grids, storeys, members, sections and loads to an Excel workbook and reads the edited workbook back with a list of changes. ([workbook.py](https://github.com/Prince-Khan-workspace/saengine/blob/beta/python/src/saengine/library/workbook.py))

## Project files

**Edits or publishes**

- 05 Floor Plan/floor-plan.json (grids, storeys and members)
- 05 Floor Plan/loads.json (line and point loads)
- 05 Floor Plan/architecture.json (architecture layer)
- 05 Floor Plan/drafting/&lt;storey>.dxf and 05 Floor Plan/Underlays/
- 05 Floor Plan/construction-phases.json and 05 Floor Plan/exports/ (records of the plan tools)
- 11 Exports/Floor Plan/ (DXF floor plans) and 11 Exports/Architecture/ (schedules and exchange files)

**Reads, never edits**

| What | From |
| --- | --- |
| Object types in 04 Objects/objects.json and materials in 03 Materials/materials.json | [SAEngine Libraries](https://github.com/Prince-Khan-workspace/saengine-libraries) |
| Area loads, load patterns and code pack in 02 Project Settings/project-settings.json | [SAEngine Codes](https://github.com/Prince-Khan-workspace/saengine-codes) |
| Plot and setbacks in 01 Soil Report/soil-report.json, drawn on the plan | [SAEngine Soil](https://github.com/Prince-Khan-workspace/saengine-soil) |
| Building model in 06 BIM/bim.json, used by plan and architecture tools | [SAEngine 3D BIM](https://github.com/Prince-Khan-workspace/saengine-bim) |
| Services in 07 MEP/mep.json, for the plan coordination tools | [SAEngine Coordination](https://github.com/Prince-Khan-workspace/saengine-coordination) |
| Member results by load combination, for the load envelope tool | [SAEngine FEM](https://github.com/Prince-Khan-workspace/saengine-fem) |

## The work, in order

1. Move the load calculators and the environment calculations into the shared libraries, and the BCF writer into the core.
2. Replace the clash run and the load envelope tool with readers of the results that Coordination and FEM publish. Move the tools that link IFC models to Coordination, because they write its section of 07 MEP/mep.json.
3. Keep the floor plan, loads, architecture and grid geometry data models in [SAEngine Core](https://github.com/Prince-Khan-workspace/saengine-core), because the building model, analysis and drawings parse them. Move only the exchange modules listed here; the PDF converter stays in the core because the BOQ takeoff uses it too.
4. Take the Grids and Stories editor out of the saengineLibrary contribution, and replace the floor plan's import of the Soil contribution with the plot read from the project.
5. Move the shared pieces the editors use (editor frame, property sheet, member modifiers, ribbon controls) into [SAEngine Shell](https://github.com/Prince-Khan-workspace/saengine-shell).
6. Make this program the only writer of the 05 Floor Plan files: changes coming back from an exchange file in 3D BIM arrive as proposals to accept here, and section changes in the Excel workbook go to Libraries as proposals.
7. Build the program with its own ribbon and installer, and run the floor plan, grid, architecture and drafting tests in this repository.

## Done when

- [ ] A new building can be laid out on several storeys, loaded, drafted and saved with no other SAEngine program installed.
- [ ] The import check reports no import from the plan and architecture modules into another program.
- [ ] The Sample Frame project opens and saves with an unchanged floor-plan.json when nothing was edited.
- [ ] Selecting a member here selects it in an open 3D BIM window through the project store.

## What has to be untangled first

12 imports in this program's code reach into another program today.

| With | Imports | Repair |
| --- | ---: | --- |
| [SAEngine FEM](https://github.com/Prince-Khan-workspace/saengine-fem) (fem.load_checks, pattern_live, snow_load, combinations, result_tables, features.fem_common) | 6 | All six are in features/plan_plan_loads.py. Load checks, pattern live load, snow load and combinations move into the shared calculations. The load envelope tool reads a published member result from FEM instead of its result tables. |
| [SAEngine HVAC](https://github.com/Prince-Khan-workspace/saengine-hvac) (environment.service, solar, road_noise) | 4 | Move the solar position, daylight and road noise calculations into the shared calculations, since the architecture tools and the building model's studies use them as well as HVAC. |
| [SAEngine Coordination](https://github.com/Prince-Khan-workspace/saengine-coordination) (mep.coordination, mep.bcf) | 2 | Show the clash results that Coordination publishes in the project instead of running the tests here, and move the BCF file writer into [SAEngine Core](https://github.com/Prince-Khan-workspace/saengine-core). |

<details>
<summary>Code that moves in</summary>

| Path in the single app | What |
| --- | --- |
| [`workbench/src/vs/workbench/contrib/saengineCad`](https://github.com/Prince-Khan-workspace/saengine/tree/beta/workbench/src/vs/workbench/contrib/saengineCad) | Floor plan editor, CAD drawing editor, architecture editor, tables and drafting ribbon |
| [`packages/cad-editor`](https://github.com/Prince-Khan-workspace/saengine/tree/beta/packages/cad-editor) | The 2D CAD command package. Its viewer part moves to [SAEngine Shell](https://github.com/Prince-Khan-workspace/saengine-shell) if other programs open DXF files with it. |
| [`workbench/src/vs/workbench/contrib/saengineLibrary/browser/gridsEditor.ts`](https://github.com/Prince-Khan-workspace/saengine/blob/beta/workbench/src/vs/workbench/contrib/saengineLibrary/browser/gridsEditor.ts) | Grids and Stories editor |
| `python/src/saengine/features/plan_*.py` | Ribbon functions for grids, storeys, members, loads, zones, diaphragms, checks and coordination |
| `python/src/saengine/features/architecture*.py` | Ribbon functions for walls, rooms, envelope, finishes, environment, checks and exchange |
| [`python/src/saengine/library/architecture_dxf.py`](https://github.com/Prince-Khan-workspace/saengine/blob/beta/python/src/saengine/library/architecture_dxf.py) | Import of architects' drawings into the architecture layer. The import check counts the whole library package as shared today; this module serves only this program. |
| [`python/src/saengine/library/drafting_dxf.py`](https://github.com/Prince-Khan-workspace/saengine/blob/beta/python/src/saengine/library/drafting_dxf.py) | The drafting DXF of each storey. Counted as shared today; the AI assistant's drafting actions also import it and need another route. |
| [`python/src/saengine/library/workbook.py`](https://github.com/Prince-Khan-workspace/saengine/blob/beta/python/src/saengine/library/workbook.py) | Excel exchange of the floor plan. Counted as shared today. |
| [`python/tests/features_known_answers/test_plan.py`](https://github.com/Prince-Khan-workspace/saengine/blob/beta/python/tests/features_known_answers/test_plan.py) | Known-answer tests of the plan tools |
| [`docs/manual/05-floor-plan.md`](https://github.com/Prince-Khan-workspace/saengine/blob/beta/docs/manual/05-floor-plan.md) | User manual chapter |

</details>

## Not here

- The 3D building model, openings, stairs and IFC export of the model: in [SAEngine 3D BIM](https://github.com/Prince-Khan-workspace/saengine-bim)
- Section sizes and reinforcement of a member: in [SAEngine Libraries](https://github.com/Prince-Khan-workspace/saengine-libraries)
- Footings and piles: in [SAEngine Substructure](https://github.com/Prince-Khan-workspace/saengine-substructure)
- Floor area loads, load patterns and combinations: in [SAEngine Codes](https://github.com/Prince-Khan-workspace/saengine-codes)
- Printed drawing sheets: in [SAEngine Drawings](https://github.com/Prince-Khan-workspace/saengine-drawings)

## The suite

| | |
| --- | --- |
| Shared | [Core](https://github.com/Prince-Khan-workspace/saengine-core) · [Shell](https://github.com/Prince-Khan-workspace/saengine-shell) |
| Hub | [Hub](https://github.com/Prince-Khan-workspace/saengine-hub) |
| Setup | [Soil](https://github.com/Prince-Khan-workspace/saengine-soil) · [Codes](https://github.com/Prince-Khan-workspace/saengine-codes) · [Libraries](https://github.com/Prince-Khan-workspace/saengine-libraries) |
| Modeling | **Floor Plan** · [3D BIM](https://github.com/Prince-Khan-workspace/saengine-bim) |
| MEP | [Plumbing](https://github.com/Prince-Khan-workspace/saengine-plumbing) · [HVAC](https://github.com/Prince-Khan-workspace/saengine-hvac) · [Electrical](https://github.com/Prince-Khan-workspace/saengine-electrical) · [Fire](https://github.com/Prince-Khan-workspace/saengine-fire) · [Coordination](https://github.com/Prince-Khan-workspace/saengine-coordination) |
| Analysis | [FEM](https://github.com/Prince-Khan-workspace/saengine-fem) · [Substructure](https://github.com/Prince-Khan-workspace/saengine-substructure) |
| Deliverables | [BOQ](https://github.com/Prince-Khan-workspace/saengine-boq) · [Drawings](https://github.com/Prince-Khan-workspace/saengine-drawings) |

The programs install and run separately. They work on the same project folder.

## Licence

AGPL-3.0. See [LICENSE](LICENSE).
