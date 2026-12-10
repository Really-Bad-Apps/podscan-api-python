# podscan-api-python

Typed Python client for the [Podscan.fm](https://podscan.fm) REST API
([API docs](https://podscan.fm/docs/rest-api)).

This is an independent, community-maintained client. It is not an official
Podscan product.

## Installation

```bash
pip install git+https://github.com/Really-Bad-Apps/podscan-api-python.git
```

### As a dependency in pyproject.toml
```toml
dependencies = [
    "podscan-api-python @ git+https://github.com/Really-Bad-Apps/podscan-api-python.git",
]
```

### As a dependency in requirements.txt
```
podscan-api-python @ git+https://github.com/Really-Bad-Apps/podscan-api-python.git
```

## Configuration

Get an API key from your [Podscan dashboard](https://podscan.fm/user/api-tokens).

| Variable | Purpose |
|---|---|
| `PODSCAN_API_KEY` | API key, sent as `Authorization: Bearer <key>` |
| `PODSCAN_TEAM_ID` | Team ID (`te_…`), needed for team endpoints (alerts, lists, reports) |

## Usage

```python
import podscan_api

# Usage examples will be added as the client is built.
```

## Development

### Setup

> **Note (Python 3.13+):** `python3 -m venv .` writes a `.gitignore` with `*`
> into the venv root, which is the project root under this convention, so
> re-creating the venv here **overwrites this project's `.gitignore`**. If you
> re-create the venv, restore the tracked file immediately:
> `git checkout .gitignore`.

```bash
# Create virtual environment (Python 3.13+)
python3.13 -m venv .

# Activate virtual environment
source bin/activate  # On Windows: Scripts\activate

# Install dependencies
pip install --upgrade -r requirements.txt
pip install -e .

# Run tests
pytest
```

The test suite mocks HTTP and never calls the live Podscan API.

## License

MIT

## Author

Jason Byteforge
