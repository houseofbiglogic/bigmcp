/** The A2UI basic catalog, under its own id, with the components Odoo screens need replaced or added. */
import {basicCatalog} from '@a2ui/web_core/v0_9/basic_catalog';
import {OdooChoicePicker} from './choice_picker.js';
import {LineEditor} from './line_editor.js';
import {LiveForm} from './live_form.js';
import {ErrorText, FieldList, LineTable, Link} from './record_card.js';
import {RecordPicker} from './record_combo.js';
import {RecordTable} from './record_table.js';
import {GroupTable, Stats} from './summary.js';

export const odooCatalog = basicCatalog.copyWith({
  components: [
    ...[...basicCatalog.components.values()].filter(component => component.name !== OdooChoicePicker.name),
    OdooChoicePicker,
    ErrorText,
    FieldList,
    GroupTable,
    LineEditor,
    LineTable,
    Link,
    LiveForm,
    RecordPicker,
    RecordTable,
    Stats,
  ],
});
