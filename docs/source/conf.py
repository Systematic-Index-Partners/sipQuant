import os
import sys
sys.path.insert(0, os.path.abspath('../..'))

project = 'sipQuant'
copyright = '2026, Systematic Index Partners Ltd.'
author = 'SIP Global (Systematic Index Partners Ltd.)'
release = '2.0.0'
version = '2.0'

extensions = [
    'sphinx.ext.autodoc',
    'sphinx.ext.napoleon',
    'sphinx.ext.viewcode',
    'sphinx.ext.intersphinx',
]

templates_path = []
exclude_patterns = []

autodoc_member_order = 'bysource'
autodoc_default_options = {'members': True}

html_theme = 'sphinx_rtd_theme'
html_title = 'sipQuant 2.0 | SIP Global'
html_static_path = ['_static']
html_css_files = ['sip.css']
html_logo = '_static/logo-light.png'
html_favicon = '_static/favicon.svg'
html_show_sphinx = False
html_theme_options = {
    'navigation_depth': 3,
    'titles_only': False,
    'logo_only': False,
    'style_nav_header_background': '#193244',
}

napoleon_google_docstring = False
napoleon_numpy_docstring = True

intersphinx_mapping = {
    'python': ('https://docs.python.org/3', None),
    'numpy': ('https://numpy.org/doc/stable', None),
}
