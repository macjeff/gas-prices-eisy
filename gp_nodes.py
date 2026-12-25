"""Gas Prices: weekly U.S. retail fuel prices from the Energy Information Administration."""
import datetime
import re
import threading
import urllib.parse

import udi_interface

import kit
import gp_station
import wordbook

LOGGER = udi_interface.LOGGER
API = 'https://api.eia.gov/v2/petroleum/pri/gnd/data/?'
FUELS = (('EPMR', 'Regular Gas'), ('EPMM', 'Midgrade Gas'), ('EPMP', 'Premium Gas'), ('EPD2D', 'Diesel'))
STATES = ('CA', 'CO', 'FL', 'MA', 'MN', 'NY', 'OH', 'TX', 'WA')
REGIONS = {
    'R1X': 'CT ME MA NH RI VT', 'R1Y': 'DE DC MD NJ NY PA', 'R1Z': 'FL GA NC SC VA WV',
    'R20': 'IL IN IA KS KY MI MN MO NE ND OH OK SD TN WI', 'R30': 'AL AR LA MS NM TX',
    'R40': 'CO ID MT UT WY', 'R50': 'AK AZ CA HI NV OR WA'}
NAMES = {
    'NUS': 'United States', 'R1X': 'New England', 'R1Y': 'Central Atlantic', 'R1Z': 'Lower Atlantic',
    'R10': 'East Coast', 'R20': 'Midwest', 'R30': 'Gulf Coast', 'R40': 'Rocky Mountain', 'R50': 'West Coast',
    'SCA': 'California', 'SCO': 'Colorado', 'SFL': 'Florida', 'SMA': 'Massachusetts', 'SMN': 'Minnesota',
    'SNY': 'New York', 'SOH': 'Ohio', 'STX': 'Texas', 'SWA': 'Washington'}


class Fuel(udi_interface.Node):
    id = 'fuel'
    drivers = [
        {'driver': 'ST', 'value': 0, 'uom': 25, 'name': 'Price'},
        {'driver': 'GV1', 'value': 0, 'uom': 56, 'name': 'Price Per Gallon ($)'},
        {'driver': 'GV2', 'value': 0, 'uom': 56, 'name': 'Change In A Week ($)'},
        {'driver': 'GV3', 'value': 0, 'uom': 56, 'name': 'Change In A Month ($)'},
        {'driver': 'GV4', 'value': 0, 'uom': 56, 'name': 'Change In A Year ($)'},
        {'driver': 'GV5', 'value': 0, 'uom': 56, 'name': 'U.S. Average ($)'},
        {'driver': 'GV6', 'value': 0, 'uom': 25, 'name': 'Area'},
        {'driver': 'GV7', 'value': 0, 'uom': 25, 'name': 'Week Of'},
    ]
    commands = {}


def setup(ctl):
    kit.start_nodes(ctl, [(Fuel, 'fuel%d' % n, name) for n, (_code, name) in enumerate(FUELS)] +
                    [(gp_station.Station, a, name) for a, _grade, name in gp_station.GRADES])
    threading.Thread(target=gp_station.clock, args=(ctl,), daemon=True).start()


def region_of(state):
    return next((code for code, states in REGIONS.items() if state in states.split()), 'NUS')


def area_for(state, wanted):
    """The EIA area code: the typed one, else the state if EIA prices it, else its region."""
    wanted = str(wanted or '').strip().upper()
    if wanted in NAMES:
        return wanted
    if wanted in ('US', 'USA'):
        return 'NUS'
    state = wanted if re.fullmatch(r'[A-Z]{2}', wanted) else state
    return 'S' + state if state in STATES else region_of(state)


def query(key, areas):
    pairs = [('api_key', key), ('frequency', 'weekly'), ('data[0]', 'value'), ('sort[0][column]', 'period'),
             ('sort[0][direction]', 'desc'), ('length', 2000)]
    pairs += [('facets[duoarea][]', a) for a in areas]
    pairs += [('facets[product][]', code) for code, _name in FUELS]
    start = datetime.date.today() - datetime.timedelta(days=400)
    pairs.append(('start', start.isoformat()))
    return API + urllib.parse.urlencode(pairs)


def series(rows):
    """{(area, fuel): [(date, price)] newest first}"""
    out = {}
    for r in rows:
        try:
            out.setdefault((r['duoarea'], r['product']), []).append(
                (datetime.date.fromisoformat(r['period']), float(r['value'])))
        except (KeyError, TypeError, ValueError):
            continue
    return {k: sorted(v, reverse=True) for k, v in out.items()}


def change(prices, days):
    """Price now minus the price about this many days earlier."""
    newest = prices[0][0]
    for when, price in prices[1:]:
        if (newest - when).days >= days - 3:
            return round(prices[0][1] - price, 2)
    return 0.0


def fuel_values(data, fuel, areas):
    """Drivers for one fuel. areas: best first; the national average is used last."""
    area = next((a for a in areas if (a, fuel) in data), None)
    if area is None:
        return None
    prices = data[(area, fuel)]
    week = change(prices, 7)
    national = data.get(('NUS', fuel))
    return {'ST': 3 if week >= 0.01 else (1 if week <= -0.01 else 2), 'GV1': round(prices[0][1], 2), 'GV2': week,
            'GV3': change(prices, 28), 'GV4': change(prices, 364),
            'GV5': round(national[0][1], 2) if national else 0, 'area': NAMES.get(area, area),
            'week': prices[0][0].strftime('%b %-d, %Y')}


def refresh_now(ctl):
    def work(params):
        key = str(params.get('api_key') or '').strip()
        if not key:
            raise ValueError('get a free key at eia.gov/opendata and type it in api_key')
        wanted = str(params.get('area') or '').strip()
        state = ''
        if wanted.upper() not in NAMES and wanted.upper() not in ('US', 'USA'):
            if len(wanted) == 2:
                state = wanted.upper()
            else:
                _here, state = kit.location(ctl, params)
        area = area_for(state, wanted)
        areas = [area] + ([region_of(area[1:])] if area.startswith('S') else []) + ['NUS']
        try:
            # the EIA turns away custom client names, so Python's own is sent
            answer = kit.fetch_json(query(key, sorted(set(areas))), agent=None)
        except Exception as ex:
            # never let the address, which holds the key, reach the log
            code = getattr(ex, 'code', None)
            if code in (400, 401, 403):
                raise ValueError('the EIA did not accept the api_key')
            raise RuntimeError('cannot reach the EIA (%s)' % (code or type(ex).__name__))
        data = series((answer.get('response') or {}).get('data') or [])
        if not data:
            raise RuntimeError('no prices came back')
        for n, (fuel, _name) in enumerate(FUELS):
            v = fuel_values(data, fuel, areas)
            node = ctl._nodes['fuel%d' % n]
            for d in ('ST', 'GV1', 'GV2', 'GV3', 'GV4', 'GV5'):
                node.setDriver(d, v[d] if v else 0)
            wordbook.show(node, 'GV6', 'gp_text', v['area'] if v else '')
            wordbook.show(node, 'GV7', 'gp_text', v['week'] if v else '')
    kit.run(ctl, 'Gas Prices', work)
    if getattr(ctl, '_ready', False):
        gp_station.settings_changed(ctl)
