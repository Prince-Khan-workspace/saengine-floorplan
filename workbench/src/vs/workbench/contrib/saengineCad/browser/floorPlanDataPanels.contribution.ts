/*---------------------------------------------------------------------------------------------
 *  Copyright (c) SAEngine contributors. All rights reserved.
 *  Licensed under the AGPL-3.0-only license. See LICENSE in the repository root for license information.
 *--------------------------------------------------------------------------------------------*/

import { localize } from '../../../../nls.js';
import { registerU6ePanels } from '../../saengineRibbon/browser/u6ePanels.js';

registerU6ePanels([
	{ id: 'architecture.roomsCheck', method: 'architecture/roomsCheck', part: 'architecture', title: localize('u6e.arch.roomsCheck', "Rooms Check") },
	{ id: 'architecture.massingFloors', method: 'architecture/massingFloors', part: 'architecture', title: localize('u6e.arch.massingFloors', "Massing & Floors") },
	{ id: 'architecture.roofCeilingCurtain', method: 'architecture/roofCeilingCurtain', part: 'architecture', title: localize('u6e.arch.roofCeilingCurtain', "Roof, Ceiling & Curtain Wall") },
	{ id: 'architecture.pointCloudStatus', method: 'architecture/pointCloudStatus', part: 'architecture', title: localize('u6e.arch.pointCloudStatus', "Point Cloud Status") },
	{ id: 'studies.plotPlanning', method: 'studies/plotPlanning', part: 'studies', title: localize('u6e.studies.plotPlanning', "Plot Planning") },
]);
