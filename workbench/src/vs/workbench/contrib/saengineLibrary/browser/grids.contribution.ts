/*---------------------------------------------------------------------------------------------
 *  Copyright (c) SAEngine contributors. All rights reserved.
 *  Licensed under the AGPL-3.0-only license. See LICENSE in the repository root for license information.
 *--------------------------------------------------------------------------------------------*/

import { localize } from '../../../../nls.js';
import { SyncDescriptor } from '../../../../platform/instantiation/common/descriptors.js';
import { Registry } from '../../../../platform/registry/common/platform.js';
import { EditorPaneDescriptor, IEditorPaneRegistry } from '../../../browser/editor.js';
import { EditorExtensions } from '../../../common/editor.js';
import { GridsEditor } from './gridsEditor.js';
import { StructureEditor } from './structureEditor.js';
import { LibraryEditorInput } from './libraryEditorInput.js';
import { addLibraryKinds } from './libraryEditors.contribution.js';

/*
 * The forms of 05 Floor Plan and 05 Structural Model: grids and stories, and the structure's tables.
 */

Registry.as<IEditorPaneRegistry>(EditorExtensions.EditorPane).registerEditorPane(
	EditorPaneDescriptor.create(GridsEditor, LibraryEditorInput.GRIDS_EDITOR_ID, localize('gridsEditor', "SAEngine Grids and Stories Editor")),
	[new SyncDescriptor(LibraryEditorInput)]
);

Registry.as<IEditorPaneRegistry>(EditorExtensions.EditorPane).registerEditorPane(
	EditorPaneDescriptor.create(StructureEditor, LibraryEditorInput.STRUCTURE_EDITOR_ID, localize('structureEditorPane', "SAEngine Structural Model Editor")),
	[new SyncDescriptor(LibraryEditorInput)]
);

addLibraryKinds('floorPlan', 'structure');
