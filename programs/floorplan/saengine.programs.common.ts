/*---------------------------------------------------------------------------------------------
 *  Copyright (c) SAEngine contributors. All rights reserved.
 *  Licensed under the AGPL-3.0-only license. See LICENSE in the repository root for license information.
 *--------------------------------------------------------------------------------------------*/

/*
 * The screens of SAEngine Floor Plan. In its tree this file takes the place of the single app's list of
 * the same name (scripts/split/assemble.py). What every program has stays in workbench.common.main.ts.
 */

// The ribbon tools
import './contrib/saengineCad/browser/floorPlanRibbon.contribution.js';

// The editors that open a JSON file of the project in a form
import './contrib/saengineLibrary/browser/libraryEditors.contribution.js';

// The floor plan, the grids and storeys, the architecture and the structure modeller
import './contrib/saengineCad/browser/saengineCad.contribution.js';
import './contrib/saengineCad/browser/floorPlanDataPanels.contribution.js';
import './contrib/saengineLibrary/browser/grids.contribution.js';
import './contrib/saengineStructure/browser/saengineStructure.contribution.js';

// The Model Explorer
import './contrib/saengineModel/browser/saengineModel.contribution.js';

// Whether a project is open, its units and code pack, and the Properties panel
import './contrib/saengineModel/browser/projectState.contribution.js';

// No AI assistant yet, so no chat either
import './contrib/saengineProject/browser/noAssistant.contribution.js';
