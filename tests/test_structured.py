"""Tests for sipQuant.pricing.structured."""

import numpy as np
import pytest

import sipQuant as sq

st = sq.pricing.structured


def test_participating_forward_atm_full_participation_is_free():
    res = st.participatingForward(100, 100, 1.0, 0.03, 0.3, 1.0)
    assert res['price'] == pytest.approx(0.0, abs=1e-9)


def test_participating_forward_zero_cost_strike_prices_to_zero():
    k = st.participatingForward(100, 100, 1.0, 0.03, 0.3, 0.5)['zeroCostStrike']
    assert st.participatingForward(100, k, 1.0, 0.03, 0.3, 0.5)['price'] == pytest.approx(0.0, abs=1e-6)


def test_participating_forward_bounds():
    res = st.participatingForward(100, 100, 1.0, 0.03, 0.3, 0.5)
    assert 0.0 < res['price'] < res['putPremium']


def test_three_way_collar_sides_mirror():
    args = (100, 100, 80, 120, 1.0, 0.03, 0.3)
    producer = st.threeWayCollar(*args, side='producer')
    consumer = st.threeWayCollar(*args, side='consumer')
    assert producer['price'] == pytest.approx(-consumer['price'])
    assert producer['delta'] == pytest.approx(-consumer['delta'])
    assert len(producer['legs']) == 3


def test_three_way_collar_net_premium_equals_leg_sum():
    res = st.threeWayCollar(100, 100, 80, 120, 1.0, 0.03, 0.3, notional=5.0)
    assert res['price'] == pytest.approx(sum(leg['premium'] for leg in res['legs']))


def test_three_way_collar_bad_side():
    with pytest.raises(ValueError):
        st.threeWayCollar(100, 100, 80, 120, 1.0, 0.03, 0.3, side='dealer')


def test_equal_strike_collar_is_forward():
    S, K, T, r = 100.0, 100.0, 1.0, 0.03
    res = sq.trading.otc.collar(S, K, K, T, r, 0.3)
    assert res['price'] == pytest.approx(S - K * np.exp(-r * T), abs=1e-8)


def test_knock_out_forward_reproducible_and_probability_bounded():
    a = st.knockOutForward(100, 95, 130, 1.0, 0.03, 0.3, nSims=2000, seed=7)
    b = st.knockOutForward(100, 95, 130, 1.0, 0.03, 0.3, nSims=2000, seed=7)
    assert a == b
    assert 0.0 <= a['knockoutProb'] <= 1.0
    assert a['stdErr'] > 0.0


def test_knock_out_forward_far_barrier_matches_forward():
    res = st.knockOutForward(100, 95, 1e6, 1.0, 0.03, 0.2, nSims=20000, seed=3)
    assert res['knockoutProb'] == 0.0
    assert res['price'] == pytest.approx((100 - 95) * np.exp(-0.03), abs=4 * res['stdErr'])


def test_accumulator_reproducible_and_probability_bounded():
    a = st.accumulator(100, 95, 115, 1.0, 0.03, 0.3, 10, 12, nSims=2000, seed=11)
    b = st.accumulator(100, 95, 115, 1.0, 0.03, 0.3, 10, 12, nSims=2000, seed=11)
    assert a == b
    assert 0.0 <= a['knockoutProb'] <= 1.0
    assert 0.0 <= a['expectedQuantity'] <= 10 * 12 * 2.0


def test_accumulator_unreachable_knockout_never_knocks_out():
    res = st.accumulator(100, 95, 1e9, 1.0, 0.03, 0.2, 10, 12, leverage=1.0, nSims=2000, seed=5)
    assert res['knockoutProb'] == 0.0
    assert res['expectedQuantity'] == pytest.approx(120.0)


def test_collared_swap_without_options_equals_swap():
    curve, sched = [100.0, 102.0, 104.0], [0.25, 0.5, 0.75]
    swap = sq.trading.otc.commoditySwap(101.0, curve, 1000.0, sched, 0.03)['npv']
    res = st.collaredSwap(101.0, curve, 1000.0, sched, 0.03, 0.3)
    assert res['price'] == pytest.approx(swap)
    assert res['optionValue'] == 0.0


def test_collared_swap_breakdown():
    curve, sched = [100.0, 102.0], [0.5, 1.0]
    res = st.collaredSwap(101.0, curve, 10.0, sched, 0.03, 0.3, cap=110.0, floor=90.0)
    assert len(res['periods']) == 2
    assert res['price'] == pytest.approx(res['swapNpv'] + res['optionValue'])
    assert all(p['capValue'] <= 0.0 <= p['floorValue'] for p in res['periods'])
