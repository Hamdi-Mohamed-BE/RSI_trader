from buy_hold import compare


def row(ret, dd):
    return dict(return_pct=ret, max_dd_pct=dd)


def test_beats_on_both():
    c = compare(row(50, 10), row(30, 20))
    assert c['verdict'] == 'BEATS on return and return/DD' and c['excess_return_pct'] == 20 and c['strategy_return_dd'] == 5.0 and c['hold_return_dd'] == 1.5


def test_higher_return_with_much_bigger_drawdown_is_not_a_clean_win():
    assert compare(row(60, 50), row(40, 20))['verdict'] == 'BEATS on return only, at a worse return/DD'


def test_lower_return_but_far_less_risk():
    assert compare(row(20, 5), row(40, 30))['verdict'] == 'LAGS on return, better return/DD'


def test_lags_on_both():
    assert compare(row(10, 20), row(40, 20))['verdict'] == 'LAGS on return and return/DD'


def test_find_cached_matches_only_identical_runs(tmp_path, monkeypatch):
    import json as _json
    import buy_hold as bh
    pkg = tmp_path / 'pkg'; d = pkg / 'Study A' / 'buy-hold-native' / 'nw-USTEC-BUYHOLD-1y'; d.mkdir(parents=True)
    (d / 'run.json').write_text(_json.dumps(dict(ok=True, input_mismatches=[])), encoding='utf-8')
    (d / 'tester.ini').write_text('Symbol=USTEC\nPeriod=H1\nDeposit=10000\nModel=4\nExecutionMode=150\nLeverage=1:2000\nServer=Exness-MT5Trial16\n'
                                  'FromDate=2025.11.28\nToDate=2026.11.28\n', encoding='utf-8')
    (d / 'x.set').write_text('InpNotionalMultiple=1.0\nInpMagic=99000001\n', encoding='utf-8')
    monkeypatch.setattr(bh, 'PACKAGE', pkg); monkeypatch.setattr(bh, 'EA_SOURCE', tmp_path / 'missing.mq5')
    assert bh.find_cached('USTEC', '2025-11-28', '2026-11-28') == d
    assert bh.find_cached('USTEC', '2025-11-27', '2026-11-28') is None          # other start
    assert bh.find_cached('USTEC', '2025-11-28', '2026-11-28', period='M1') is None
    assert bh.find_cached('US500', '2025-11-28', '2026-11-28') is None
    assert bh.find_cached('USTEC', '2025-11-28', '2026-11-28', exclude=pkg / 'Study A') is None
    (d / 'cache_source.json').write_text('{}', encoding='utf-8')
    assert bh.find_cached('USTEC', '2025-11-28', '2026-11-28') is None          # copies are never used as a source
