# -*- coding: utf-8 -*-
{
    'name': 'BigMCP - Odoo MCP Server',
    'version': '19.0.2.0.23',
    'category': 'Biglogic',
    'summary': 'Expose the whole Odoo ORM to AI assistants over the Model Context Protocol',
    # No 'description': Odoo renders README.rst as the module description.
    'author': 'BigLogic',
    'website': 'https://biglogic.tech',
    'license': 'LGPL-3',
    'depends': ['api_doc', 'attachment_indexation'],
    'data': [
        'security/res_groups.xml',
        'security/ir.model.access.csv',
        'views/bigmcp_menus.xml',
        'models/mcp_note.xml',
        'views/mcp_card_layout_views.xml',
        'views/mcp_card_layout_templates.xml',
        'views/mcp_change_log_views.xml',
        'views/mcp_prompt_views.xml',
        'views/res_config_settings_views.xml',
        'data/mcp_note_data.xml',
        'data/ir_config_parameter_data.xml',
    ],
    'installable': True,
    'auto_install': False,
    'application': True,
}
