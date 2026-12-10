# Development tasks. Run `just` to list them.
# Needs uv (https://docs.astral.sh/uv/) and just (https://just.systems/).

pkg := "seismiq_client"

# datamodel-code-generator itself needs pydantic v2, while this package targets
# pydantic v1, so it runs in an isolated environment via uvx. The generated
# models stay on pydantic v1 through --output-model-type pydantic.BaseModel.
#
# 0.54.1 is the last release that can write pydantic v1 models; 0.55 dropped
# them. It has published advisories (code injection, file reads, SSRF), but all
# of them need an attacker-controlled schema. Only run it on the schemas in
# pydantic_schemas/, which come from our own models.
codegen := "uvx --from 'datamodel-code-generator==0.54.1' datamodel-codegen --input-file-type jsonschema --output-model-type pydantic.BaseModel --target-python-version 3.11"

[private]
default:
    @just --list

# Remove build, test and docs output
clean:
    rm -rf .pytest_cache build dist docs/build docs/source/modules htmlcov .coverage *.egg-info

# Install the locked dependencies and the git hooks
install: install_dependencies install_pre_commit

# Create .venv with the locked dependencies, dev tools included
install_dependencies:
    uv sync --locked

# Install the pre-commit hooks into .git/hooks
install_pre_commit:
    uv run prek install

# Build the sdist and the wheel into dist/
build:
    uv build

# Run all pre-commit hooks on all files
lint:
    uv run prek run --all-files

# Format the code and apply ruff's fixes
format:
    uv run ruff format .
    uv run ruff check --fix .

# The cloud tests need TEST_CLIENT_EMAIL, TEST_CLIENT_PASSWORD and
# TEST_CLIENT_DOMAIN. The local tests run only with --runlocal and need a
# sensor on localhost:5533.
[doc("Run the tests; extra arguments go to pytest")]
[positional-arguments]
test *args:
    uv run pytest -vv --cov-report html --cov={{ pkg }} -s "$@"

# Build the HTML docs into docs/build/html
docs: clean
    uv run sphinx-apidoc -o docs/source/modules {{ pkg }}
    uv run sphinx-build -M html docs/source docs/build

# The examples need SEISMIQ_USERNAME, SEISMIQ_PASSWORD and SEISMIQ_SENSOR_UID.
[doc("Render the figures of examples/ for the docs; pass names to render only those")]
[positional-arguments]
example_figures *examples:
    uv run python docs/example_figures.py "$@"

# Copies of sensor_actions and sensor_configs are deleted: nothing uses the
# first, and sensor_state already contains the config.
#
# The sensor state models are lenient, because the fleet runs many firmware
# versions and the schema describes only the newest: extra fields from newer
# firmware are kept, enum values are not checked, and every field may be missing
# or null (pydantic v1 drops "nullable" when it writes a schema). Strict models
# made get_sensor fail for every sensor whose state differed in one field.
[doc("Regenerate the pydantic models from pydantic_schemas/")]
generate_models:
    rm -f pydantic_schemas/sensor_actions.schema.json pydantic_schemas/sensor_configs.schema.json
    {{ codegen }} --input pydantic_schemas/data_products.schema.json --output {{ pkg }}/models/data_products.py
    {{ codegen }} --extra-fields allow --ignore-enum-constraints --force-optional --input pydantic_schemas/sensor_state.schema.json --output {{ pkg }}/models/sensor_state.py
    uv run ruff format {{ pkg }}/models/data_products.py {{ pkg }}/models/sensor_state.py
