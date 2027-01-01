# -*- coding: utf-8 -*-
from odoo import models
from odoo.exceptions import UserError
from odoo.tools import format_date, format_datetime, formatLang

from .mcp_a2ui import A2UI_CATALOG_ID, A2UI_VERSION, SURFACE_ID

# Bir özet ekranındaki bölüm sayısının ve bir bölümde gösterilen grup sayısının sınırları: ekran sohbete sığmalıdır.
MAX_BLOCKS = 6
MAX_GROUPS = 30
DEFAULT_GROUPS = 10
# Bir gruba tıklanınca açılan tablonun sayfa boyu.
DETAIL_LIMIT = 10
COUNT_MEASURE = '__count'
MEASURE_FUNCTIONS = ('sum', 'avg', 'min', 'max', 'count', 'count_distinct')
BLOCK_KEYS = frozenset({'title', 'model', 'domain', 'groupby', 'measures', 'order', 'limit'})


class McpSummary(models.AbstractModel):
    """Sohbet içindeki özet ekranı: sayılar ve gruplar, tıklanınca arkalarındaki kayıtlar.

    odoo_summary aracı için Claude yalnızca neyin özetleneceğini söyler (model, domain, gruplama, ölçüler); rakamları
    Odoo hesaplar ve ekranı burası kurar. Böylece ekrandaki hiçbir sayı Claude'un yazdığı bir sayı değildir. Bütün
    sorgular kullanıcının kendi erişim hakları ve kayıt kurallarıyla çalışır.
    """
    _name = 'mcp.summary'
    _description = 'MCP Summary View'

    def _build(self, title, blocks):
        """Özet ekranını hazırlar; (asistana gidecek sonuç, A2UI mesajları) ikilisini döndürür.

        Her bölüm bir kutudur. Gruplama yoksa ölçüler büyük sayılar olarak, varsa grup başına bir satır olarak
        gösterilir. Bölümün altında kayıtların açılacağı boş bir yer bulunur (bkz. mcp.a2ui._page_messages).
        """
        A2ui = self.env['mcp.a2ui']
        if not 1 <= len(blocks) <= MAX_BLOCKS:
            raise UserError(self.env._("A summary needs between 1 and %s blocks.", MAX_BLOCKS))
        components = [{"id": "summary_title", "component": "Text", "text": title, "variant": "h3"}]
        children = ["summary_title"]
        results = []
        for index, block in enumerate(blocks):
            result, parts = self._block(f"block{index}", block)
            results.append(result)
            components += parts
            children.append(f"block{index}")
        components.insert(0, {"id": "root", "component": "Column", "children": children})
        return {'title': title, 'blocks': results}, [
            {"version": A2UI_VERSION, "createSurface": {"surfaceId": SURFACE_ID, "catalogId": A2UI_CATALOG_ID}},
            A2ui._components_message(components),
            A2ui._data_message("/", {"records": {}, "page": {}, "notice": {}}),
        ]

    def _block(self, block_id, block):
        """Tek bir bölümün (asistana gidecek sonucu, A2UI bileşenleri) ikilisini döndürür."""
        Model, domain, groupby, measures, order, limit = self._read_block(block)
        currencies = self._currency_aggregates(Model, measures)
        aggregates = list(dict.fromkeys([*(measure['spec'] for measure in measures), *currencies.values()]))
        total = Model.formatted_read_group(domain, [], aggregates)[0]
        title = block.get('title') or self.env['ir.model']._get(Model._name).name
        slot = f"{block_id}_records"
        result = {'title': title, 'total': {measure['spec']: total[measure['spec']] for measure in measures}}
        components = []
        if groupby:
            # Bir fazlası istenir: listenin kesilip kesilmediği böyle anlaşılır.
            groups = Model.formatted_read_group(domain, [groupby], aggregates, limit=limit + 1, order=order)
            shown = groups[:limit]
            labels = [self._group_label(Model, groupby, group[groupby]) for group in shown]
            highest = max((group[measures[0]['spec']] or 0 for group in shown if measures[0]['numeric']), default=0)
            components.append({
                "id": f"{block_id}_table", "component": "GroupTable",
                "columns": [{"label": Model._fields[groupby.split(':')[0]]._description_string(self.env), "numeric": False},
                            *({"label": measure['label'], "numeric": measure['numeric']} for measure in measures)],
                "rows": [{
                    "cells": [label, *self._cells(Model, group, measures, currencies)],
                    "share": max(group[measures[0]['spec']] or 0, 0) / highest if highest > 0 else 0,
                    "action": self._open_records(Model, [*domain, *group['__extra_domain']], slot),
                } for label, group in zip(labels, shown)],
                "total": [self.env._("Total"), *self._cells(Model, total, measures, currencies)],
            })
            result['groups'] = [{'group': label, **{measure['spec']: group[measure['spec']] for measure in measures}}
                                for label, group in zip(labels, shown)]
            if len(groups) > limit:
                components.append({"id": f"{block_id}_more", "component": "Text", "variant": "caption", "text": self.env._(
                    "Only %s groups are shown; the total covers all of them.", limit)})
                result['more_groups'] = True
        else:
            components.append({
                "id": f"{block_id}_stats", "component": "Stats",
                "items": [{"label": measure['label'], "value": value}
                          for measure, value in zip(measures, self._cells(Model, total, measures, currencies))],
                "action": self._open_records(Model, domain, slot)})
        if any(len(total[spec] or []) > 1 for spec in currencies.values()):
            components.append({"id": f"{block_id}_currency", "component": "Text", "variant": "caption", "text": self.env._(
                "These amounts add up different currencies.")})
            result['mixed_currencies'] = True
        children = [f"{block_id}_title", *(component["id"] for component in components), slot]
        return result, [
            {"id": block_id, "component": "Card", "child": f"{block_id}_column"},
            {"id": f"{block_id}_column", "component": "Column", "children": children},
            {"id": f"{block_id}_title", "component": "Text", "text": title, "variant": "h4"},
            *components,
            {"id": slot, "component": "Column", "children": []},
        ]

    def _open_records(self, Model, domain, slot):
        """Tıklanınca bu domain'deki kayıtları bölümün altında tablo olarak açan olay (list_page aracı)."""
        return {"event": {"name": "list_page", "context": {
            "model": Model._name, "domain": self.env['mcp.a2ui']._plain_domain(domain),
            "limit": DETAIL_LIMIT, "offset": 0, "order": "", "slot": slot}}}

    # ------------------------------------------------------------------
    # Bölüm tanımının okunması
    # ------------------------------------------------------------------
    def _read_block(self, block):
        """Claude'un verdiği bölüm tanımını denetler; (model, domain, gruplama, ölçüler, sıralama, grup sayısı) döndürür.

        Tarih alanları aylık gruplanır, aralık verilmişse o geçerlidir. Sıralama verilmezse tarih grupları zamana göre,
        diğerleri ilk ölçüye göre büyükten küçüğe sıralanır.
        """
        if not isinstance(block, dict) or not isinstance(block.get('model'), str):
            raise UserError(self.env._("Each block must be an object with a 'model'."))
        unknown = set(block) - BLOCK_KEYS
        if unknown:
            raise UserError(self.env._("Unknown keys in a summary block: %s", ", ".join(sorted(unknown))))
        Model = self.env['mcp.server']._model(block['model'])
        measures = [self._measure(Model, spec) for spec in block.get('measures') or [COUNT_MEASURE]]
        groupby = block.get('groupby') or ''
        order = block.get('order') or None
        if groupby:
            name, _sep, granularity = groupby.partition(':')
            field = Model._fields.get(name.split('.')[0])
            if field is None:
                raise UserError(self.env._("Model %(model)s has no such fields: %(names)s", model=Model._name, names=name))
            is_date = field.type in ('date', 'datetime')
            if is_date and not granularity:
                groupby = f"{name}:month"
            if not order and not is_date:
                order = f"{measures[0]['spec']} desc"
        limit = max(1, min(int(block.get('limit') or DEFAULT_GROUPS), MAX_GROUPS))
        return Model, block.get('domain') or [], groupby, measures, order, limit

    def _measure(self, Model, spec):
        """Bir ölçüyü ("amount_total:sum", "__count") {'spec', 'label', 'numeric', 'field', 'function'} olarak çözer.

        İşlev verilmezse alanın Odoo'daki toplama yöntemi, o da yoksa "sum" kullanılır.
        """
        if spec == COUNT_MEASURE:
            return {'spec': spec, 'label': self.env._("Count"), 'numeric': True, 'field': None, 'function': 'count'}
        name, _sep, function = str(spec).partition(':')
        field = Model._fields.get(name)
        if field is None:
            raise UserError(self.env._("Model %(model)s has no such fields: %(names)s", model=Model._name, names=name))
        function = function or field.aggregator or 'sum'
        if function not in MEASURE_FUNCTIONS:
            raise UserError(self.env._("Unknown measure '%(measure)s': use __count or field:function with one of %(functions)s.",
                                       measure=spec, functions=", ".join(MEASURE_FUNCTIONS)))
        suffix = {'avg': self.env._("average"), 'min': self.env._("lowest"), 'max': self.env._("highest"),
                  'count': self.env._("count"), 'count_distinct': self.env._("distinct")}.get(function)
        label = field._description_string(self.env)
        return {'spec': f"{name}:{function}", 'label': f"{label} ({suffix})" if suffix else label,
                'numeric': function.startswith('count') or self.env['mcp.a2ui']._is_numeric(field),
                'field': field, 'function': function}

    # ------------------------------------------------------------------
    # Değerlerin gösterimi
    # ------------------------------------------------------------------
    @staticmethod
    def _currency_aggregates(Model, measures):
        """Tutar ölçülerinin para birimlerini toplayan ek ölçüleri {ölçü: para birimi ölçüsü} olarak döndürür.

        Tutar ancak bütün kayıtlar aynı para birimindeyse simgesiyle yazılabilir. Para birimi veritabanında tutulmayan
        modellerde bu bilinemez; orada tutarlar simgesiz kalır.
        """
        result = {}
        for measure in measures:
            if measure['field'] is not None and measure['field'].type == 'monetary' and not measure['function'].startswith('count'):
                currency_name = measure['field'].get_currency_field(Model)
                if currency_name and Model._fields[currency_name].store:
                    result[measure['spec']] = f"{currency_name}:array_agg_distinct"
        return result

    def _cells(self, Model, group, measures, currencies):
        """Bir grubun (ya da toplamın) ölçülerini kullanıcının dilinde biçimlenmiş metinler olarak döndürür."""
        cells = []
        for measure in measures:
            value = group[measure['spec']]
            field = measure['field']
            currency_ids = [res_id for res_id in group.get(currencies.get(measure['spec'])) or [] if res_id]
            if value is None or value is False:
                cells.append('')
            elif measure['function'].startswith('count'):
                cells.append(formatLang(self.env, value, digits=0))
            elif len(currency_ids) == 1:
                cells.append(formatLang(self.env, value, currency_obj=self.env['res.currency'].browse(currency_ids)))
            elif field.type in ('float', 'monetary') or field.type == 'integer' and measure['function'] == 'avg':
                digits = field.get_digits(self.env) if field.type == 'float' else None
                cells.append(formatLang(self.env, value, digits=digits[1] if digits else 2))
            elif field.type == 'integer':
                cells.append(formatLang(self.env, value, digits=0))
            elif field.type == 'datetime':
                cells.append(format_datetime(self.env, value))
            elif field.type == 'date':
                cells.append(format_date(self.env, value))
            else:
                cells.append(str(value))
        return cells

    def _group_label(self, Model, groupby, value):
        """Grubun adını döndürür: ilişki ve tarih grupları adlarıyla, seçimler etiketleriyle, boş değer "Not set" olarak yazılır."""
        field = Model._fields[groupby.partition(':')[0].split('.')[0]]
        if field.type == 'boolean':
            return self.env._("Yes") if value else self.env._("No")
        if isinstance(value, (list, tuple)):
            value = value[1]
        if value is False or value is None or value == '':
            return self.env._("Not set")
        if field.type == 'selection':
            return dict(field._description_selection(self.env)).get(value, value)
        return str(value)
