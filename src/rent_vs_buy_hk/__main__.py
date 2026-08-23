"""Launch the Streamlit UI: ``uv run rent-vs-buy-ui`` or ``uv run python -m rent_vs_buy_hk``."""

from __future__ import annotations

import sys
from importlib.resources import files


def main() -> None:
    from streamlit.web import cli as stcli

    app = files("rent_vs_buy_hk").joinpath("app.py")
    extra = sys.argv[1:]
    sys.argv = ["streamlit", "run", str(app), *extra]
    raise SystemExit(stcli.main())


if __name__ == "__main__":
    main()
