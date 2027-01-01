# -*- coding: utf-8 -*-
from odoo import models
from odoo.exceptions import UserError
from odoo.fields import Command

from .mcp_a2ui import MAX_LINE_COLUMNS, MERGED_PRODUCT_WIDGETS

# Satır düzenleyicisinde kullanılabilen alan türleri ve hücrede çizilen giriş biçimleri (a2ui_app/src/line_editor.js).
# Çoklu seçimler (ör. vergiler) dar bir hücreye sığmaz; yeni satırda onları Odoo ürüne göre doldurur.
CELL_KINDS = {
    'char': 'text', 'text': 'text', 'integer': 'number', 'float': 'number', 'monetary': 'number',
    'boolean': 'check', 'date': 'date', 'selection': 'choice', 'many2one': 'record',
}
# Bundan çok satırı olan kayıtların satırları sohbette düzenlenmez: bütün satırlar forma gömülür.
MAX_EDIT_LINES = 50
# Ürün taşımayan satırlar: bölüm başlıkları ve notlar. Bunların yalnızca metni değiştirilebilir.
TEXT_LINE_TYPES = ('line_section', 'line_subsection', 'line_note')


class McpLineForm(models.AbstractModel):
    """Karttaki düzenleme formunun satır bölümü: sipariş, fatura ya da sevkiyat satırlarını ekleme, değiştirme ve silme.

    Kartta gösterilen satır alanları (kart düzeninde seçilen one2many alanları) için çalışır. Hangi sütunun hangi
    satırda değiştirilebileceğini Odoo'nun kendi form görünümü belirler. mcp.form, formu açarken _editor ile satırları
    ve bileşeni alır, kaydederken _commands ile değişiklikleri x2many komutlarına çevirir. Tutarlar kaydedilince
    hesaplanır: fiyatı boş bırakılan yeni satırın fiyatını, Odoo'da olduğu gibi, ürün ve fiyat listesi belirler.
    """
    _name = 'mcp.line.form'
    _description = 'MCP Line Editor'

    def _editable_lines(self, record, layout):
        """Kaydın kartından düzenlenebilen satır alanlarını {alan adı: formdaki alan düğümü} olarak döndürür.

        Alan Odoo formunda o anda görünür ve yazılabilir olmalı, kullanıcı satır modeline yazabilmeli ve satır sayısı
        MAX_EDIT_LINES'ı aşmamalıdır.
        """
        A2ui = self.env['mcp.a2ui']
        if not layout['lines'] or not A2ui._can_edit(record, layout):
            return {}
        result = {}
        for name in layout['lines']:
            field = record._fields[name]
            if (field.readonly or not record._has_field_access(field, 'write') or len(record[name]) > MAX_EDIT_LINES
                    or not self.env[field.comodel_name].has_access('write')):
                continue
            nodes = layout['form'].xpath("//field[@name=$name][not(ancestor::field)][list]", name=name)
            node = next((node for node in nodes if A2ui._is_writable_node(node, record)), None)
            if node is not None and self._columns(record, name, node):
                result[name] = node
        return result

    # ------------------------------------------------------------------
    # Ekrana giden satırlar
    # ------------------------------------------------------------------
    def _editor(self, record, name, node, path):
        """Satır alanının (ekran satırları, LineEditor bileşeni) ikilisini döndürür.

        Ekran satırı {'id', 'section', 'cells': {sütun: giriş değeri}, 'labels': {sütun: seçili kaydın adı},
        'locked': [değiştirilemeyen sütunlar]} biçimindedir. Satırlar veri modelinde 'path' altında alanın adına
        bağlanır; yeni satırın başlangıcı 'newRow'dur.
        """
        Form = self.env['mcp.form']
        A2ui = self.env['mcp.a2ui']
        columns = self._columns(record, name, node)
        draft, template = self._template(record, name, node, columns)
        line_fields = draft._fields
        line_list = node.find('list')
        properties = []
        for column, column_node in columns.items():
            field = line_fields[column]
            kind = CELL_KINDS[field.type]
            properties.append({
                "name": column, "label": column_node.get('string') or field._description_string(self.env), "kind": kind,
                **({"options": Form._options(field, [])} if kind == 'choice' else {}),
                **({"model": field.comodel_name, "domain": A2ui._field_domain(field, column_node, draft, record)}
                   if kind == 'record' else {}),
            })
        key = f"{path}/{name}".strip('/').replace('/', '.')
        search = Form._search_properties(key, {"path": f"/search/{key}/model"}, {"path": f"/search/{key}/domain"})
        return [self._row(record, line, columns) for line in record[name]], {
            "component": "LineEditor",
            "label": record._fields[name]._description_string(self.env),
            "columns": properties,
            "rows": {"path": f"{path}/{name}"},
            "newRow": template,
            "canAdd": self._allows(line_list, 'create') and self.env[draft._name].has_access('create'),
            "canDelete": self._allows(line_list, 'delete') and self.env[draft._name].has_access('unlink'),
            "texts": {"add": self.env._("Add a line"), "remove": self.env._("Remove line"),
                      "hint": self.env._("Odoo fills in what you leave empty in a new line, such as the price. Totals are updated when you save.")},
            **search,
        }

    @staticmethod
    def _allows(line_list, operation):
        """Satır listesinin eklemeye ("create") ya da silmeye ("delete") açık olup olmadığını döndürür."""
        return line_list.get(operation) not in ('0', 'false', 'False')

    def _columns(self, record, name, node):
        """Satırlarda değiştirilebilecek sütunları {alan adı: listedeki düğüm} olarak, en fazla MAX_LINE_COLUMNS tane döndürür.

        Sütunlar formdaki satır listesinden gelir. Kullanıcının açmadıkça görmediği sütunlar alınmaz. Ürün sütunu
        bunun dışındadır: satış siparişi listesinde ürün şablonu görünür, ürünün kendisi gizlidir, ama satırı ürünün
        kendisi belirler; bu yüzden şablon yerine hep o sorulur. Sütunlar çoksa listede her zaman görünenler korunur.
        """
        A2ui = self.env['mcp.a2ui']
        Form = self.env['mcp.form']
        Line = self.env[record._fields[name].comodel_name]
        nodes = list(node.find('list').iterchildren('field'))
        has_product = any(column.get('name') == 'product_id' for column in nodes)
        columns = {}
        for column in nodes:
            column_name = column.get('name')
            field = Line._fields[column_name]
            is_product = column_name == 'product_id'
            if (column_name in columns or field.type not in CELL_KINDS or field.readonly or column.get('widget') == 'handle'
                    or column.get('readonly') in ('1', 'True') or not Line._has_field_access(field, 'write')
                    or not Form._can_list(field) or A2ui._node_holds(column, 'column_invisible', record, record)):
                continue
            if not is_product and (column.get('optional') == 'hide' or has_product and column.get('widget') in MERGED_PRODUCT_WIDGETS):
                continue
            columns[column_name] = column
        fixed = [column_name for column_name, column in columns.items()
                 if column_name == 'product_id' or not column.get('optional')][:MAX_LINE_COLUMNS]
        optional = [column_name for column_name in columns if column_name not in fixed][:MAX_LINE_COLUMNS - len(fixed)]
        return {column_name: column for column_name, column in columns.items() if column_name in fixed or column_name in optional}

    def _locked(self, record, line, columns):
        """Bu satırda o anda değiştirilemeyen sütunların adlarını döndürür (ör. faturalanmış satırın fiyatı)."""
        A2ui = self.env['mcp.a2ui']
        return [name for name, node in columns.items()
                if A2ui._node_holds(node, 'readonly', line, record) or A2ui._node_holds(node, 'invisible', line, record)]

    def _row(self, record, line, columns):
        """Var olan bir satırı ekran satırına çevirir; bölüm başlığı ve notların yalnızca metni ("name") vardır."""
        section = 'display_type' in line._fields and line['display_type'] in TEXT_LINE_TYPES
        names = ['name'] if section else list(columns)
        return {"id": line.id, "section": section, "locked": [] if section else self._locked(record, line, columns),
                **self._cells(line, names)}

    def _cells(self, line, names):
        """Satırın verilen alanlarının giriş değerlerini ve seçili kayıtların adlarını döndürür."""
        Form = self.env['mcp.form']
        return {"cells": {name: Form._to_input(line, name) for name in names},
                "labels": {name: line[name].display_name or '' for name in names if line._fields[name].type == 'many2one'}}

    def _line_context(self, record, node):
        """Formdaki satır alanının context'ini hesaplar; yeni satırların "default_" değerleri ondan gelir. Hesaplanamazsa boş döner."""
        A2ui = self.env['mcp.a2ui']
        expression = node.get('context') or '{}'
        try:
            return A2ui._evaluate(expression, A2ui._expression_values(expression, record))
        except Exception:  # noqa: BLE001 - ifade başka modüllerin görünümlerinden gelir, her türlü hata verebilir
            return {}

    def _template(self, record, name, node, columns):
        """Yeni satırın (kaydedilmemiş ORM kaydı, başlangıçtaki ekran satırı) ikilisini döndürür.

        Ekranda yalnızca gerçek varsayılanlar dolu gelir (ör. miktar 1). Odoo'nun ürüne göre hesapladığı değerler
        (fiyat, açıklama) boş bırakılır; yoksa ekrandaki "0" kullanıcının yazdığı fiyat sanılırdı.
        """
        Form = self.env['mcp.form']
        Line = self.env[record._fields[name].comodel_name].with_context(**self._line_context(record, node))
        defaults = {key: value for key, value in Line.default_get(list(columns)).items() if key in columns}
        draft = Line.new({**defaults, record._fields[name].inverse_name: record.id})
        cells = self._cells(draft, list(defaults))
        return draft, {
            "id": 0, "section": False, "locked": self._locked(record, draft, columns),
            "cells": {column: cells['cells'].get(column, Form._empty_input(Line._fields[column])) for column in columns},
            "labels": cells['labels'],
        }

    # ------------------------------------------------------------------
    # Ekrandan gelen satırlar
    # ------------------------------------------------------------------
    def _commands(self, record, name, node, rows, original):
        """Formdan gelen satırları, açılıştaki hallerine ('original') göre x2many komutlarına çevirir; değişiklik yoksa boş liste döner.

        Listeden çıkarılan satırlar silinir, değişenlerin yalnızca değişen hücreleri yazılır. Hücreler, kaydın kendi
        alanlarıyla aynı denetimlerden geçer (mcp.form._changed_values). Hiçbir hücresi doldurulmamış yeni satırlar
        atlanır.
        """
        Form = self.env['mcp.form']
        columns = self._columns(record, name, node)
        before = {row['id']: row for row in original}
        lines = {line.id: line for line in record[name]}
        commands = []
        kept = set()
        new_rows = []
        for row in rows:
            if not row.get('id'):
                new_rows.append(row)
                continue
            kept.add(row['id'])
            old = before.get(row['id'], {}).get('cells') or {}
            if row['cells'] == old:
                continue
            line = lines.get(row['id'])
            if line is None:
                raise UserError(self.env._("Someone else removed a line in the meantime. Cancel and press Edit again to see the current lines."))
            current = self._row(record, line, columns)
            editable = [column for column in current['cells'] if column not in current['locked']]
            values = Form._changed_values(line, row['cells'], old, editable)
            if values:
                commands.append(Command.update(line.id, values))
        removed = [line_id for line_id in before if line_id not in kept and line_id in lines]
        line_list = node.find('list')
        if (removed and not self._allows(line_list, 'delete')) or (new_rows and not self._allows(line_list, 'create')):
            raise UserError(self.env._("Lines cannot be added or removed here."))
        commands += [Command.delete(line_id) for line_id in removed]
        if new_rows:
            commands += self._create_commands(record, name, node, columns, new_rows)
        return commands

    def _create_commands(self, record, name, node, columns, rows):
        """Yeni satırların oluşturma komutlarını döndürür: kullanıcının doldurduğu hücreler ve form context'indeki varsayılanlar.

        Boş bırakılan hücreler komuta konmaz ki Odoo onları hesaplasın.
        """
        Form = self.env['mcp.form']
        draft, template = self._template(record, name, node, columns)
        editable = [column for column in columns if column not in template['locked']]
        defaults = {key[8:]: value for key, value in self._line_context(record, node).items() if key.startswith('default_')}
        defaults = {key: value for key, value in defaults.items()
                    if key in draft._fields and draft._fields[key].store and not draft._fields[key].related}
        commands = []
        for row in rows:
            filled = {column: value for column, value in row['cells'].items()
                      if Form._differs(value, template['cells'].get(column))}
            refused = [column for column in filled if column not in editable]
            if refused:
                raise UserError(self.env._("These fields can no longer be changed: %s", ", ".join(refused)))
            if filled:
                commands.append(Command.create({**defaults, **Form._form_values(draft.browse(), filled)}))
        return commands
