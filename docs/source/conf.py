"""Configuration file for the Sphinx documentation builder.

For the full list of built-in configuration values, see the documentation:
https://www.sphinx-doc.org/en/master/usage/configuration.html
"""

import sys
import tomllib
from importlib import metadata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

# -- Project information -----------------------------------------------------
# https://www.sphinx-doc.org/en/master/usage/configuration.html#project-information
pyproject_toml = tomllib.loads((ROOT / "pyproject.toml").read_text())

project = pyproject_toml["project"]["name"]
author = pyproject_toml["project"]["authors"][0]["name"]
copyright = f"2023-now, {author}"

# The version is not in pyproject.toml: hatch-vcs derives it from the git tag
# when the package is installed (`uv sync`), so read it from the metadata.
release = metadata.version(project)

# -- General configuration ---------------------------------------------------
# https://www.sphinx-doc.org/en/master/usage/configuration.html#general-configuration

extensions = ["myst_parser", "sphinx.ext.autodoc", "sphinx_autodoc_typehints"]

templates_path = ["_templates"]
exclude_patterns = []

# sphinx-autodoc-typehints cannot resolve some type aliases inside pydantic and
# aiohttp (e.g. AbstractSetIntStr), whose objects the modules re-export.
# Nothing to fix on our side.
suppress_warnings = ["sphinx_autodoc_typehints.forward_reference"]


# -- Options for HTML output -------------------------------------------------
# https://www.sphinx-doc.org/en/master/usage/configuration.html#options-for-html-output

html_theme = "furo"
html_static_path = ["_static"]
html_logo = "_static/images/qs_logo.svg"
