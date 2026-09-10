# Configuration file for the Sphinx documentation builder.
#
# For the full list of built-in configuration values, see the documentation:
# https://www.sphinx-doc.org/en/master/usage/configuration.html

# -- Project information -----------------------------------------------------
# https://www.sphinx-doc.org/en/master/usage/configuration.html#project-information

import sys
from pathlib import Path

sys.path.append(str(Path("_ext").resolve()))

language = "pl"
locale_dirs = ["_locale/"]
gettext_compact = False

project = "TravelBlog"
copyright = "2025, Antoni Nowinowski"
author = "Antoni Nowinowski"

# -- General configuration ---------------------------------------------------
# https://www.sphinx-doc.org/en/master/usage/configuration.html#general-configuration

extensions = [
    "myst_parser",
    "sphinx_markdown_builder",
    "sphinx_sitemap",
    "sphinxext.opengraph",
    "sphinx_design",
    "sphinxcontrib.sass",
    "sphinx_design",
    "sphinx_subfigure",
    # "sphinxcontrib.images",
    "helloworld",
    "sphinxcontrib.lightbox2",
    # "sphinxcontrib.jquery",
    # "sphinxcontrib.lunrsearch",
]

ogp_site_url = "https://docs.example.org/"
html_baseurl = "https://my-site.com/docs/"
myst_enable_extensions = ["attrs_block", "attrs_inline", "colon_fence", "substitution"]
myst_substitutions = {
    "J25h": "https://immich-public-proxy.antollo.duckdns.org/share/photo/Gela_b8F14dJ9Gcyq5YXyO_IlCtnbNmiDh1T9vcHaipSZvlGUS0JO5g8hQuVOx5A06U/",
}

# substitutions_default_enabled = True
lightbox2_album_label = "Obraz %1 z %2"
lightbox2_fade_duration = 300
lightbox2_image_fade_duration = 300
lightbox2_resize_duration = 300
html_theme_options = {
    "top_of_page_buttons": [],
    "light_css_variables": {
        "font-stack": "Noto Serif",
        "font-stack--monospace": "Courier, monospace",
        "color-foreground-primary": "hsl(0, 0%, 12%)",
        "color-sidebar-search-border": "transparent",
        "color-sidebar-background-border": "transparent",
        "color-header-border": "transparent",
    },
    "dark_css_variables": {
        "color-background-primary": "hsl(0, 0%, 8%)",
        "color-background-secondary": "hsl(0, 0%, 12%)",
    },
}

# templates_path = ["_templates"]
exclude_patterns = ["_build", "Thumbs.db", ".DS_Store"]

language = "pl"

# -- Options for HTML output -------------------------------------------------
# https://www.sphinx-doc.org/en/master/usage/configuration.html#options-for-html-output

html_theme = "furo"
html_static_path = ["_static"]
html_title = "TravelBlog"

html_css_files = [
    "https://fonts.googleapis.com/css2?family=Roboto+Slab:wght@100..900&display=swap",
    "https://fonts.googleapis.com/css2?family=Noto+Serif:ital,wght@0,100..900;1,100..900&display=swap",
    "https://fonts.googleapis.com/css2?family=Merriweather:ital,opsz,wght@0,18..144,300..900;1,18..144,300..900&display=swap",
    "https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.7.2/css/fontawesome.min.css",
    "https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.7.2/css/solid.min.css",
    "https://cdn.jsdelivr.net/npm/@eonasdan/tempus-dominus@6.10.4/dist/css/tempus-dominus.min.css",
    "css/custom.css",
]

html_js_files = [
    "https://cdnjs.cloudflare.com/ajax/libs/moment.js/2.30.1/moment.min.js",
    "https://cdn.jsdelivr.net/npm/@popperjs/core@2.11.6/dist/umd/popper.min.js",
    "https://cdn.jsdelivr.net/npm/@eonasdan/tempus-dominus@6.10.4/dist/js/tempus-dominus.min.js",
    "js/custom.js",
]

sass_src_dir = "_sass"
sass_out_dir = "_static/css"
sass_targets = {"custom.scss": "custom.css"}

# images_config = {
#     "override_image_directive": True,
#     "download": False,
# }

# --color-sidebar-background
# --color-background-primary
# #151515
