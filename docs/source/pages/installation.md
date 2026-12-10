## Installation

The client needs Python 3.11 or newer. Install it with
[uv](https://docs.astral.sh/uv/getting-started/installation/).

### Add it to a uv project

```shell
uv add seismiq-client
```

### Install it into a virtual environment

```shell
uv venv
uv pip install seismiq-client
```

### Run a script without a project

```shell
uv run --with seismiq-client example.py
```

### Command-line tool

To work with your sensors from the terminal, we recommend
[sqcli](https://github.com/seismiq-net/sqcli). It is a standalone program for
Linux, macOS and Windows and does much more than this package's command-line
tool: it lists the sensors of your account, downloads their waveforms, shows
live waveforms in the terminal, sends actions such as a reboot to a sensor and
finds sensors on your local network.

This package's own command-line tool, `sq-client`, only finds sensors on your
local network. To install it on its own:

```shell
uv tool install seismiq-client
sq-client detect
```

### Development version

```shell
uv add git+https://github.com/seismiq-net/seismiq-client
```

### Coming from quakesaver-client

The package used to be called `quakesaver-client`. Versions up to 1.2.0 are
still on PyPI under that name. When you switch, change the imports from
`quakesaver_client` to `seismiq_client` and `QSCloudClient` to
`SQCloudClient`. The command-line tool is now `sq-client` instead of
`qs-client`.
