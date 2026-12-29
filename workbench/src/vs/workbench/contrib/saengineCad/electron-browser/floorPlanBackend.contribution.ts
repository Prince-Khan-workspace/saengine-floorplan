/*---------------------------------------------------------------------------------------------
 *  Copyright (c) SAEngine contributors. All rights reserved.
 *  Licensed under the AGPL-3.0-only license. See LICENSE in the repository root for license information.
 *--------------------------------------------------------------------------------------------*/

import '../../saengineProject/electron-browser/plotCheck.contribution.js';
import { URI } from '../../../../base/common/uri.js';
import { localize } from '../../../../nls.js';
import { CommandsRegistry } from '../../../../platform/commands/common/commands.js';
import { IFemSolverService, IStructureGeometry, IStructureScriptResult } from '../../../../platform/saengine/common/femSolver.js';
import { IWorkspaceTrustRequestService } from '../../../../platform/workspace/common/workspaceTrust.js';
import { resolvePython } from '../../saengineProject/electron-browser/pythonRuntime.js';
import { projectTexts } from '../../saengineProject/electron-browser/engineRequests.js';

/** What the Architecture editor asks the backend to adopt from an architect's IFC. */
interface IArchitectureImportRequest {
	/** Absolute path of the IFC file. */
	readonly path: string;
	readonly architectureText?: string;
	readonly floorPlanText: string;
}

/**
 * An architect's IFC (Revit, ArchiCAD) adopted into the architecture: `{architecture, summary}`
 * or `{problems}`. Internal: the Architecture editor calls it by id.
 */
CommandsRegistry.registerCommand('saengine.architecture.backend.importIfc', async (accessor, request: IArchitectureImportRequest) => {
	const python = resolvePython(accessor);
	return accessor.get(IFemSolverService).engine(python, 'architecture/importIfc', request);
});

/**
 * The architecture's ramps checked against the ramp rules of the project's code pack
 * (`{architectureText}` -> `{pack, ramps, failing}` or `{problems}`). Internal: the Architecture
 * editor calls it by id.
 */
CommandsRegistry.registerCommand('saengine.architecture.checkRamps', async (accessor, request: { readonly architectureText: string }) => {
	const python = resolvePython(accessor);
	const solver = accessor.get(IFemSolverService);
	const settingsText = await projectTexts(accessor)('settings');
	return solver.engine(python, 'architecture/ramps', { architectureText: request.architectureText, settingsText });
});

/**
 * An architect's DWG/DXF read for the layer-mapping step (`{path}` -> its layers, unit and a
 * preview, or `{problems}`). Internal: the Architecture editor calls it by id.
 */
CommandsRegistry.registerCommand('saengine.architecture.inspectDrawing', async (accessor, request: { readonly path: string }) => {
	const python = resolvePython(accessor);
	return accessor.get(IFemSolverService).engine(python, 'architecture/inspectDrawing', request);
});

/**
 * An architect's DWG/DXF plan adopted onto one story with the mapping and placement chosen
 * (`IArchitectureImportRequest` and `options`): `{architecture, summary}` or `{problems}`.
 */
CommandsRegistry.registerCommand('saengine.architecture.backend.importDrawing', async (accessor, request: IArchitectureImportRequest & { readonly options: object }) => {
	const python = resolvePython(accessor);
	return accessor.get(IFemSolverService).engine(python, 'architecture/importDrawing', request);
});

/**
 * Parametric shapes, geometry import and model scripts of the 3D structural modeller.
 * Internal: the modeller calls them by id.
 */
CommandsRegistry.registerCommand('saengine.structure.shapeGeometry', async (accessor, shape: object) => {
	const python = resolvePython(accessor);
	return accessor.get(IFemSolverService).shapeGeometry(python, shape);
});

CommandsRegistry.registerCommand('saengine.structure.importGeometry', async (accessor, file: URI, options: object, objectsText?: string) => {
	const python = resolvePython(accessor);
	return accessor.get(IFemSolverService).importGeometry(python, file.fsPath, options, objectsText);
});

CommandsRegistry.registerCommand('saengine.structure.insertGeometry', async (accessor, structureText: string, geometry: IStructureGeometry) => {
	const python = resolvePython(accessor);
	return accessor.get(IFemSolverService).insertGeometry(python, structureText, geometry);
});

CommandsRegistry.registerCommand('saengine.structure.runScript', async (accessor, structureText: string, script: URI): Promise<IStructureScriptResult> => {
	const python = resolvePython(accessor);
	const solver = accessor.get(IFemSolverService);
	// A script is code: only run it in a workspace the user trusts.
	const trusted = await accessor.get(IWorkspaceTrustRequestService).requestWorkspaceTrust({
		message: localize('structure.scriptTrust', "Model scripts run Python code from this project. Run them only if you trust its authors."),
	});
	if (!trusted) {
		return { error: localize('structure.scriptUntrusted', "The script was not run: the workspace is not trusted."), output: '' };
	}
	return solver.runStructureScript(python, structureText, script.fsPath);
});
