"""
Tests for sipQuant.physical (units, containers, landed, incoterms, hs, specs)
"""
import io
import json
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

import pytest
import sipQuant as sq

units = sq.physical.units
containers = sq.physical.containers
landed = sq.physical.landed
incoterms = sq.physical.incoterms
quality = sq.physical.quality
laytime = sq.physical.laytime
hs = sq.physical.hs
specs = sq.physical.specs


def test_convert_mass():
    r = units.convertMass(250, 'b60', 't')
    assert r['value'] == pytest.approx(15.0)
    assert r['kg'] == pytest.approx(15000.0)
    assert r['lb'] == pytest.approx(15000 / 0.45359237)
    assert units.convertMass(1, 'st', 'lb')['value'] == pytest.approx(2000.0)
    assert units.convertMass(1, 'lt', 'lb')['value'] == pytest.approx(2240.0)


def test_restate_price():
    r = units.restatePrice(1.80, 'lb', 't', qty=1000)
    assert r['perKg'] == pytest.approx(1.80 / 0.45359237)
    assert r['perTonne'] == pytest.approx(3968.3207, rel=1e-6)
    assert r['perLb'] == pytest.approx(1.80)
    assert r['perUnit'] == pytest.approx(r['perTonne'])
    assert r['value'] == pytest.approx(1800.0)


def test_unknown_unit():
    with pytest.raises(ValueError):
        units.convertMass(1, 'stone', 'kg')


def test_container_volume_limited():
    r = containers.loadContainer(120, 100, 120, 600, '40hc')
    assert (r['perLayer'], r['layers'], r['byVolume'], r['byWeight']) == (20, 2, 40, 44)
    assert r['units'] == 40 and r['limit'] == 'volume'
    assert r['shortKg'] == pytest.approx(26460 - 24000)
    assert r['payloadPct'] == pytest.approx(24000 / 26460 * 100)
    assert r['cubePct'] == pytest.approx(40 * 1.44 / (12.032 * 2.352 * 2.698) * 100)


def test_container_weight_limited():
    r = containers.loadContainer(120, 100, 120, 1500, '40hc')
    assert r['units'] == 17 and r['limit'] == 'weight' and r['unusedUnits'] == 23


def test_container_options():
    assert containers.loadContainer(120, 100, 60, 10, '40hc', maxLayers=2)['layers'] == 2
    assert containers.loadContainer(120, 100, 120, 10, '40hc', lossPct=50)['byVolume'] == 20
    assert containers.loadContainer(0, 100, 120, 600)['limit'] == 'incomplete'


def test_landed_cost_site_defaults():
    r = landed.landedCost(2400, 20, freight=1800, insurance=120, destinationCharges=900, dutyPct=5)
    assert r['goods'] == 48000 and r['fob'] == 48000 and r['cif'] == 49920
    assert r['duty'] == pytest.approx(2496.0)
    assert r['total'] == pytest.approx(53316.0)
    assert r['perUnit'] == pytest.approx(2665.8)
    assert r['upliftPct'] == pytest.approx((53316 / 48000 - 1) * 100)


def test_landed_cost_fob_basis_and_vat():
    r = landed.landedCost(100, 10, freight=50, insurance=10, originCharges=40, dutyPct=10, vatPct=20, basis='fob')
    assert r['customsValue'] == 1040 and r['duty'] == pytest.approx(104.0)
    assert r['vatBase'] == pytest.approx(1204.0) and r['vat'] == pytest.approx(240.8)
    assert landed.landedCost(0, 0)['perUnit'] is None
    with pytest.raises(ValueError):
        landed.landedCost(1, 1, basis='ddp')


def test_incoterms():
    assert len(incoterms.INCOTERMS) == 11
    assert incoterms.isOriginTerm('') and incoterms.isOriginTerm('fca')
    assert not incoterms.isOriginTerm('DAP')
    assert incoterms.namedPlace('FOB') == {'term': 'FOB', 'name': 'Free On Board', 'country': 'origin', 'kind': 'seaport'}
    assert incoterms.namedPlace('ddp')['kind'] == 'place'
    with pytest.raises(ValueError):
        incoterms.namedPlace('XYZ')


def test_hs_lookup_and_search():
    assert len(hs.records()) == 161
    r = hs.lookup('abaca')
    assert r['heading'][0] == '5305.00' and r['url'] == 'https://sipglobally.com/reference/abaca/'
    assert hs.lookup('ABACA') == r
    assert any(x['code'] == 'ABACA' for x in hs.search('5305'))
    cls = hs.classes()[0]
    assert all(x['className'] == cls for x in hs.search('', className=cls))
    with pytest.raises(KeyError):
        hs.lookup('nothing here')


def test_spec_commodities_and_tenors():
    rows = specs.commodities()
    assert len(rows) == 192 and set(rows[0]) == {'code', 'name', 'slug', 'className', 'grades'}
    t = specs.tenors({'market': {'tenorClass': 'hay-rental'}})
    assert t[-1] == {'structure': 'Storage & Rental', 'quoted': ['Prompt', '1-3M', '3-6M'], 'onRequest': ['6-12M', '12M+']}
    assert specs.tenors()[3]['quoted'] == []


def test_find_specs_offline():
    entries = [
        {'slug': 'a', 'serial': 'FIBR-ABACA-M1-PH-ALB', 'commodityCode': 'ABACA', 'commodity': 'Abaca',
         'countryCode': 'PH', 'country': 'Philippines', 'classCode': 'FIBR', 'className': 'Fibres',
         'gradeCode': 'M1', 'gradeLabel': 'M1', 'grade': 'M1'},
        {'slug': 'b', 'serial': 'AGRI-HAY-P-CA-AB', 'commodityCode': 'HAY', 'commodity': 'Hay',
         'countryCode': 'CA', 'country': 'Canada', 'classCode': 'AGRI', 'className': 'Agri',
         'gradeCode': 'P', 'gradeLabel': 'Premium', 'grade': 'Premium'},
    ]
    assert [e['slug'] for e in specs.findSpecs(commodity='abaca', entries=entries)] == ['a']
    assert [e['slug'] for e in specs.findSpecs(country='Canada', grade='premium', entries=entries)] == ['b']
    assert specs.spec('agri-hay-p-ca-ab', entries=entries)['slug'] == 'b'
    with pytest.raises(KeyError):
        specs.spec('zzz', entries=entries)


def test_catalog_fetch_url_override(monkeypatch):
    class Response(io.BytesIO):
        def __enter__(self):
            return self

        def __exit__(self, *args):
            self.close()

    seen = {}
    entries = [{'slug': 'abaca-m1-philippines', 'serial': 'FIBR-ABACA-M1-PH-ALB'}]

    def urlopen(request, timeout=None):
        seen['url'] = request.full_url
        return Response(json.dumps(entries).encode())

    monkeypatch.setattr('urllib.request.urlopen', urlopen)
    sq.physical.specs.catalog.cache_clear()
    try:
        rows = sq.physical.specs.catalog(url='https://example.test/catalog.json')
    finally:
        sq.physical.specs.catalog.cache_clear()
    assert seen['url'] == 'https://example.test/catalog.json'
    assert rows == entries


def test_settle_weight_site_defaults():
    r = quality.settleWeight(100, 16, 14, 300, 2.5, 2, 0.5)
    assert r['settlementWeight'] == pytest.approx(100 * (0.84 / 0.86) * 0.995 * 0.995)
    assert r['moistureFactor'] == pytest.approx(0.84 / 0.86)
    assert r['totalDeduction'] == pytest.approx(100 - r['settlementWeight'])
    assert r['priceAdjustment'] == pytest.approx(r['settlementValue'] - 30000)
    assert r['effectivePrice'] == pytest.approx(r['settlementValue'] / 100)


def test_settle_weight_credit_dry():
    assert quality.settleWeight(100, 12, 14)['settlementWeight'] == pytest.approx(100)
    r = quality.settleWeight(100, 12, 14, creditDry=True)
    assert r['settlementWeight'] == pytest.approx(100 * 0.88 / 0.86)
    assert r['moistureDeduction'] < 0


def test_settle_weight_zero_gross_and_errors():
    r = quality.settleWeight(0, 16, 14, 300)
    assert r['deductionPct'] is None and r['effectivePrice'] is None
    for bad in ({'moisturePct': 100}, {'basisMoisturePct': -1}, {'foreignPct': -1}, {'shrinkPct': -1}, {'gross': -1}):
        args = {'gross': 1, 'moisturePct': 10, 'basisMoisturePct': 10, **bad}
        with pytest.raises(ValueError):
            quality.settleWeight(**args)


def test_cost_split():
    exw = incoterms.costSplit('exw')
    assert exw['riskAfter'] is None and exw['sellerPays'] == []
    assert all(g['risk'] in ('buyer', None) for g in exw['legs'])
    fob = incoterms.costSplit('FOB')
    assert fob['riskAfter'] == 'originTerminal'
    assert fob['sellerPays'] == ['loading', 'exportClearance', 'preCarriage', 'originTerminal']
    assert [g['risk'] for g in fob['legs']][:5] == ['seller'] * 4 + ['buyer']
    cif = incoterms.costSplit('CIF')
    assert 'insurance' in cif['sellerPays'] and 'destinationTerminal' in cif['buyerPays']
    assert next(g for g in cif['legs'] if g['key'] == 'insurance')['risk'] is None
    dpu = incoterms.costSplit('DPU')
    assert dpu['riskAfter'] == 'unloading' and dpu['buyerPays'] == ['importClearance', 'dutyTax']
    ddp = incoterms.costSplit('DDP')
    assert ddp['buyerPays'] == ['unloading'] and ddp['riskAfter'] == 'onCarriage'
    assert len(ddp['legs']) == 11
    with pytest.raises(ValueError):
        incoterms.costSplit('XYZ')


def test_laytime_site_defaults():
    r = laytime.laytime(50000, 10000, 156, 12, 24, 18000, 9000)
    assert r['allowedHours'] == 120 and r['usedHours'] == 120
    assert r['net'] == 0 and r['expiresAfterHours'] == 156
    assert r['allowedDays'] == 5 and r['usedDays'] == 5


def test_laytime_demurrage_and_despatch():
    d = laytime.laytime(50000, 10000, 180, 12, 24, 18000)
    assert d['overHours'] == 24 and d['demurrage'] == pytest.approx(18000) and d['net'] == pytest.approx(18000)
    s = laytime.laytime(50000, 10000, 132, 12, 24, 18000)
    assert s['savedHours'] == 24 and s['despatchRate'] == 9000
    assert s['despatch'] == pytest.approx(9000) and s['net'] == pytest.approx(-9000)


def test_laytime_validation():
    for args in ((1, 0, 1), (-1, 1, 1), (1, 1, -1)):
        with pytest.raises(ValueError):
            laytime.laytime(*args)
    with pytest.raises(ValueError):
        laytime.laytime(1, 1, 1, exceptedHours=-1)
