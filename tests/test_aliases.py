"""
Tests for the 1.1.0 import paths kept as aliases.
"""
import importlib
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

import pytest
import sipQuant as sq

MOVED = {
    'options': 'pricing', 'bootstrap': 'pricing',
    'otc': 'trading', 'book': 'trading', 'liquidity': 'trading',
    'econometrics': 'quant', 'statespace': 'quant', 'factor': 'quant', 'ml': 'quant',
    'fit': 'quant', 'distributions': 'quant', 'sim': 'quant', 'dimension': 'quant',
    'commodity': 'physical',
}


@pytest.mark.parametrize('name,area', MOVED.items())
def test_legacy_path(name, area):
    new = importlib.import_module(f'sipQuant.{area}.{name}')
    assert importlib.import_module(f'sipQuant.{name}') is new
    assert getattr(sq, name) is new
    assert getattr(getattr(sq, area), name) is new


def test_from_import():
    from sipQuant.options import blackScholes
    from sipQuant.commodity import seasonality
    assert blackScholes is sq.pricing.options.blackScholes
    assert seasonality is sq.physical.commodity.seasonality


def test_metadata():
    assert sq.__version__ == '2.0.0'
    assert sq.__license__ == 'Apache-2.0'
