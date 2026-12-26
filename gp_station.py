"""Cheapest gas of each grade near the ZIP code, from Google's Places API (New).

Nothing about a station is written to a file or the log. Only the number of
lookups and the date are kept, so the limits survive a restart."""
import datetime
import json
import os
import re
import threading
import time
import urllib.error
import urllib.request

import udi_interface

import kit
import wordbook

LOGGER = udi_interface.LOGGER
URL = 'https://places.googleapis.com/v1/places:searchText'
FIELDS = 'places.displayName,places.formattedAddress,places.location,places.fuelOptions'
HOURS = (8, 17)
DAY_LIMIT = 4
MONTH_LIMIT = 100
STATES = ('No Key Entered', 'Waiting Until 8 AM Or 5 PM', 'Price Found', 'No Station Has A Price',
          'Google Refused The Key', 'Google Daily Limit Reached', 'Cannot Reach Google', 'Enter Your ZIP Code',
          'Plugin Limit Reached', 'Call Counter Unreadable')
NO_KEY, WAITING, FOUND, NO_PRICE, REFUSED, LIMITED, UNREACHABLE, NO_ZIP, CAPPED, NO_COUNT = range(10)
LOCK = threading.Lock()
# one node per grade, all filled from the same single lookup
GRADES = (('station', 'REGULAR_UNLEADED', 'Cheapest Gas'), ('station1', 'MIDGRADE', 'Cheapest Midgrade'),
          ('station2', 'PREMIUM', 'Cheapest Premium'), ('station3', 'DIESEL', 'Cheapest Diesel'))


class Station(udi_interface.Node):
    id = 'station'
    drivers = [
        {'driver': 'ST', 'value': 0, 'uom': 25, 'name': 'Status'},
        {'driver': 'GV1', 'value': 0, 'uom': 56, 'name': 'Price Per Gallon ($)'},
        {'driver': 'GV2', 'value': 0, 'uom': 25, 'name': 'Station'},
        {'driver': 'GV3', 'value': 0, 'uom': 25, 'name': 'Address'},
        {'driver': 'GV4', 'value': 0, 'uom': 116, 'name': 'Miles Away'},
        {'driver': 'GV5', 'value': 0, 'uom': 20, 'name': 'Price Age'},
        {'driver': 'GV6', 'value': 0, 'uom': 25, 'name': 'Source'},
        {'driver': 'GV7', 'value': 0, 'uom': 56, 'name': 'Lookups This Month'},
    ]
    commands = {}


def cheapest(places, now, grade='REGULAR_UNLEADED'):
    """The lowest price for one grade in Google's answer, or None."""
    best = None
    for place in places:
        for fuel in ((place.get('fuelOptions') or {}).get('fuelPrices') or []):
            money = fuel.get('price') or {}
            if fuel.get('type') != grade or money.get('currencyCode', 'USD') != 'USD':
                continue
            price = int(money.get('units') or 0) + int(money.get('nanos') or 0) / 1e9
            if price <= 0 or (best and price >= best['price']):
                continue
            try:
                # Google may send more decimals than Python reads
                when = re.sub(r'\.\d+', '', fuel.get('updateTime') or '')
                hours = max(0, int((now - kit.stamp(when)) // 3600))
            except ValueError:
                hours = 0
            spot = place.get('location') or {}
            best = {'price': price, 'hours': hours, 'name': (place.get('displayName') or {}).get('text') or '',
                    'address': (place.get('formattedAddress') or '').replace(', USA', ''),
                    'spot': (spot.get('latitude'), spot.get('longitude'))}
    return best


def search(key, zip_code):
    body = {'textQuery': 'gas stations near %s' % zip_code, 'includedType': 'gas_station', 'pageSize': 20}
    req = urllib.request.Request(URL, data=json.dumps(body).encode(), method='POST', headers={
        'Content-Type': 'application/json', 'X-Goog-Api-Key': key, 'X-Goog-FieldMask': FIELDS,
        'User-Agent': kit.AGENT})
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read(2000000).decode('utf-8', 'replace')).get('places') or []


def counter_path(ctl):
    return os.path.join(ctl.persist_dir, 'station_calls.json')


def save_counter(ctl, used):
    tmp = counter_path(ctl) + '.tmp'
    with open(tmp, 'w') as f:
        json.dump(used, f)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, counter_path(ctl))


def read_counter(ctl, today):
    """{day, count, month, month_count} brought up to today. Raises when it cannot be trusted."""
    try:
        with open(counter_path(ctl)) as f:
            used = json.load(f)
    except FileNotFoundError:
        used = {'day': '', 'count': 0, 'month': '', 'month_count': 0}
    day, month = today.isoformat(), today.strftime('%Y-%m')
    count, month_count = int(used['count']), int(used['month_count'])
    return {'day': day, 'count': count if used['day'] == day else 0,
            'month': month, 'month_count': month_count if used['month'] == month else 0}


def allowed(ctl):
    """Counts one lookup before it is made. None when it may be made, else why not."""
    today = datetime.date.today()
    try:
        used = read_counter(ctl, today)
    except (ValueError, KeyError, TypeError):
        # a damaged counter counts as a full month, so it clears by itself next month
        try:
            save_counter(ctl, {'day': today.isoformat(), 'count': DAY_LIMIT,
                               'month': today.strftime('%Y-%m'), 'month_count': MONTH_LIMIT})
        except OSError:
            pass
        return NO_COUNT, 'the lookup counter was damaged, so no more lookups this month'
    except OSError:
        return NO_COUNT, 'the lookup counter cannot be read, so no lookup was made'
    if used['month_count'] >= MONTH_LIMIT:
        return CAPPED, 'the plugin reached its limit of %d lookups this month' % MONTH_LIMIT
    if used['count'] >= DAY_LIMIT:
        return CAPPED, 'the plugin reached its limit of %d lookups today' % DAY_LIMIT
    used['count'] += 1
    used['month_count'] += 1
    try:
        save_counter(ctl, used)
    except OSError:
        return NO_COUNT, 'the lookup counter cannot be saved, so no lookup was made'
    return None


def month_used(ctl):
    try:
        return read_counter(ctl, datetime.date.today())['month_count']
    except (OSError, ValueError, KeyError, TypeError):
        return None


def clean(text):
    # the screen shows & as &amp;, so spell it out
    return str(text).replace('&', 'and').translate(wordbook.LOOKALIKE).encode('utf-8')[:240].decode('utf-8', 'ignore')


def word_base(ctl, texts):
    """The eisy screen keeps the first name it saw for a list number, so new names get new numbers.
    Only the running number is saved, never a name."""
    if texts == getattr(ctl, '_station_texts', None):
        return ctl._station_base
    path = os.path.join(ctl.persist_dir, 'station_words.json')
    try:
        with open(path) as f:
            turn = int(json.load(f)['turn'])
    except (OSError, ValueError, KeyError, TypeError):
        turn = 0
    turn = turn % 500 + 1
    try:
        with open(path, 'w') as f:
            json.dump({'turn': turn}, f)
    except OSError as ex:
        LOGGER.warning('Name counter not saved: %s', ex)
    ctl._station_texts, ctl._station_base = texts, turn * 10
    return ctl._station_base


def show(ctl, state, founds=(), miles=()):
    """state: for every grade when the lookup failed. founds: one result or None per grade."""
    texts = []
    for found in founds:
        texts.append((clean(found['name']) or 'Unnamed') if found else '')
        texts.append((clean(found['address']) or 'No Address') if found else '')
    numbers, words = [0] * len(texts), {'0': 'None'}
    if any(founds):
        base = word_base(ctl, texts)
        for k, text in enumerate(texts):
            if text:
                numbers[k] = base + k + 1
                words[str(numbers[k])] = text
        # these words live only in memory and are replaced at the next lookup
        wordbook.live(ctl._nodes['station'].poly, 'gp_live', words)
    used = month_used(ctl)
    for n, (address, _grade, _name) in enumerate(GRADES):
        node = ctl._nodes[address]
        found = founds[n] if founds else None
        node.setDriver('GV1', round(found['price'], 2) if found else 0)
        for driver, k in (('GV2', 2 * n), ('GV3', 2 * n + 1)):
            node.setDriver(driver, numbers[k] if found else 0, uom=25, text=texts[k] if found else 'None', force=True)
        node.setDriver('GV4', miles[n] if miles else 0)
        node.setDriver('GV5', found['hours'] if found else 0)
        node.setDriver('GV6', 1 if found else 0)
        if used is not None:
            node.setDriver('GV7', used)
        node.setDriver('ST', NO_PRICE if state == FOUND and not found else state)


def keep(ctl, state):
    """No lookup was made: what is on screen stays, only the status changes."""
    for address, _grade, _name in GRADES:
        ctl._nodes[address].setDriver('ST', state)


def page(ctl):
    """The page message for a station problem, beside the price message."""
    text = getattr(ctl, '_station_note', '')
    # post a message once: one the user has cleared must not come back
    if text == getattr(ctl, '_station_posted', None):
        return
    ctl._station_posted = text
    try:
        if text:
            ctl.poly.Notices['station'] = text
        elif 'station' in ctl.poly.Notices:
            ctl.poly.Notices.delete('station')
    except Exception as ex:
        LOGGER.warning('Notice failed: %s', ex)


def update(ctl):
    """One lookup, any time of day. The callers decide when."""
    with LOCK:
        params = getattr(ctl, '_params', {}) or {}
        key = str(params.get('google_key') or '').strip()
        zip_code = str(params.get('zip_code') or '').strip()[:5]
        founds, miles, note = [], [], ''
        if not key:
            state = NO_KEY
        elif not re.fullmatch(r'\d{5}', zip_code):
            state, note = NO_ZIP, 'Cheapest station: enter your 5 digit ZIP code in zip_code.'
        elif (stop := allowed(ctl)):
            state, note = stop[0], 'Cheapest station: %s. The averages keep working.' % stop[1]
            keep(ctl, state)
            # reaching our own limit is normal: Status says it, no page message
            ctl._station_note = '' if state == CAPPED else note
            page(ctl)
            return
        else:
            try:
                places = search(key, zip_code)
                founds = [cheapest(places, time.time(), grade) for _a, grade, _n in GRADES]
                state = FOUND if any(founds) else NO_PRICE
            except urllib.error.HTTPError as ex:
                # the code only: the answer and the request are never logged
                LOGGER.warning('Cheapest station: Google answered %s', ex.code)
                if ex.code in (400, 401, 403):
                    state, note = REFUSED, ('Cheapest station: Google refused google_key. Check the key, that '
                                            'Places API (New) is enabled and that billing is set up.')
                elif ex.code == 429:
                    state, note = LIMITED, 'Cheapest station: the Google daily limit is used up.'
                else:
                    state, note = UNREACHABLE, 'Cheapest station: Google answered with error %s.' % ex.code
            except Exception as ex:
                LOGGER.warning('Cheapest station: %s', type(ex).__name__)
                state, note = UNREACHABLE, 'Cheapest station: cannot reach Google.'
        here = None
        if any(founds):
            try:
                here, _state = kit.location(ctl, params)
            except Exception as ex:
                LOGGER.warning('Cheapest station distance: %s', type(ex).__name__)
        miles = [round(kit.miles(here, f['spot']), 1) if here and f and None not in f['spot'] else 0 for f in founds]
        show(ctl, state, founds, miles)
        ctl._station_note = note
        page(ctl)


def daytime(hour):
    return HOURS[0] <= hour <= HOURS[1]


def settings_changed(ctl):
    """At start, and when the key or ZIP code changes: one check, in the daytime only."""
    params = getattr(ctl, '_params', {}) or {}
    now = (str(params.get('google_key') or '').strip(), str(params.get('zip_code') or '').strip())
    if now == getattr(ctl, '_station_for', None):
        page(ctl)
        return
    ctl._station_for = now
    moment = datetime.datetime.now()
    if not now[0] or daytime(moment.hour):
        if moment.hour in HOURS:
            ctl._station_slot = (moment.date(), moment.hour)
        update(ctl)
    else:
        ctl._station_note = ''
        show(ctl, WAITING)
        page(ctl)


def due(ctl, moment):
    """True once at 8 AM and once at 5 PM."""
    slot = (moment.date(), moment.hour)
    if moment.hour not in HOURS or slot == getattr(ctl, '_station_slot', None):
        return False
    ctl._station_slot = slot
    return True


def clock(ctl):
    while True:
        time.sleep(60)
        try:
            if getattr(ctl, '_ready', False) and due(ctl, datetime.datetime.now()):
                update(ctl)
        except Exception as ex:
            LOGGER.warning('Cheapest station: %s', type(ex).__name__)
