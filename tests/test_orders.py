"""
Tests for sipQuant.trading.orders
"""
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

import sipQuant as sq

orders = sq.trading.orders


def test_enums_loaded():
    assert orders.values('side') == ['bid', 'offer']
    assert len(orders.ENUMS['incoterm']) == 11
    assert 'USD' in orders.values('currency')
    assert orders.MASS == ('MT', 'kg', 'lb', 'bale')
    assert orders.ORIGIN_TERMS == ('EXW', 'FCA', 'FAS', 'FOB')
    assert orders.SEA_TERMS == ('FAS', 'FOB', 'CFR', 'CIF')
    assert orders.MAX['notes'] == 1000


def test_label_and_valid():
    assert orders.label('incoterm', 'FOB') == 'FOB, Free On Board'
    assert orders.label('unit', 'zzz') == 'zzz'
    assert orders.valid('side', 'bid') and not orders.valid('side', 'buy')


def test_norm_unit():
    assert orders.normUnit('Per kg') == 'kg'
    assert orders.normUnit(' tonne ') == 'MT'
    assert orders.normUnit('litre (bulk)') == 'L'
    assert orders.normUnit('pieces') == 'piece'
    assert orders.normUnit('sq ft') == 'sq_ft'
    assert orders.normUnit(None) == 'MT'
    assert orders.normUnit('something else') == 'MT'


def test_units_for():
    assert orders.unitsFor('kg') == ['MT', 'kg', 'lb', 'bale']
    assert orders.unitsFor('carat') == ['carat']
    assert all(orders.UNIT_CODES[u] for u in ('MT', 'kg', 'lb', 'carat', 'piece', 'L', 'm3', 'sq_ft', 'unit'))
