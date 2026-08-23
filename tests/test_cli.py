from __future__ import annotations

from rent_vs_buy_hk.cli import main


def test_cli_prints_verdict(capsys) -> None:
    main()
    out = capsys.readouterr().out
    assert "house price: HK$10,000,000" in out
    assert "starting monthly rent: HK$30,000" in out
    assert "buy net worth" in out
    assert "rent net worth" in out
    assert "rent better by" in out
