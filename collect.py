#!/usr/bin/env python3
"""يجلب رصد محطات ليبيا (WIS2 / LNMC) من الروابط العامة ويحفظه كأرشيف JSON.
data/latest.json = آخر قراءة لكل محطة | data/archive/YYYY-MM-DD.json = أرشيف اليوم"""
import json, os, sys, urllib.request, datetime as dt
import eccodes
from concurrent.futures import ThreadPoolExecutor

BASE = ('https://wis2data.kma.go.kr/data/{d}/cache/a/wis2/ly-lnmc/data/core/weather/'
        'surface-based-observations/synop/WIGOS_{w}_{t}.bufr4')
STATIONS = ['0-20000-0-62002','0-20000-0-62007','0-20000-0-62008','0-434-0-62009','0-20000-0-62011',
 '0-20000-0-62012','0-20000-0-62014','0-20000-0-62016','0-20000-0-62018','0-20000-0-62019',
 '0-20000-0-62054','0-20000-0-62055','0-434-0-62057','0-434-0-62058','0-434-0-62061','0-434-0-62063',
 '0-20000-0-62103','0-20000-0-62120','0-20000-0-62124','0-20000-0-62131','0-20000-0-62161',
 '0-20000-0-62200','0-434-0-62225','0-20000-0-62271']
HOURS_BACK = 8
BAD = lambda v: isinstance(v, (int, float)) and (abs(v) > 1e90 or v == 2147483647)

def decode(raw):
    h = eccodes.codes_new_from_message(raw)
    try:
        eccodes.codes_set(h, 'unpack', 1)
        def g(k):
            try: v = eccodes.codes_get(h, k)
            except Exception: return None
            return None if BAD(v) else v
        c = lambda x: None if x is None else round(x - 273.15, 1)
        r1 = lambda x: None if x is None else round(x, 1)
        p, m = g('#1#nonCoordinatePressure'), g('#1#pressureReducedToMeanSeaLevel')
        return dict(
            wigos='0-%s-%s-%s' % (g('#1#wigosIssuerOfIdentifier'), g('#1#wigosIssueNumber'), g('#1#wigosLocalIdentifierCharacter')),
            time='%04d-%02d-%02dT%02d:%02d:00Z' % (g('#1#year'), g('#1#month'), g('#1#day'), g('#1#hour'), g('#1#minute') or 0),
            name=(g('#1#stationOrSiteName') or '').strip(), lat=g('#1#latitude') and round(g('#1#latitude'), 4),
            lon=g('#1#longitude') and round(g('#1#longitude'), 4), elev=g('#1#heightOfStationGroundAboveMeanSeaLevel'),
            temp=c(g('#1#airTemperature')), dew=c(g('#1#dewpointTemperature')), rh=g('#1#relativeHumidity'),
            p_station=None if p is None else round(p / 100, 1), p_msl=None if m is None else round(m / 100, 1),
            wind_dir=g('#1#windDirection'), wind_ms=r1(g('#1#windSpeed')), vis_m=g('#1#horizontalVisibility'),
            cloud_pct=g('#1#cloudCoverTotal'), rain_mm=g('#1#totalPrecipitationOrTotalWaterEquivalent'))
    finally:
        eccodes.codes_release(h)

def fetch(url):
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'libya-weather-data'}), timeout=10) as r:
            b = r.read()
            return b if b[:4] == b'BUFR' and b[-4:] == b'7777' else None
    except Exception:
        return None

def load(path, default):
    try:
        return json.load(open(path, encoding='utf-8'))
    except Exception:
        return default

def main():
    now = dt.datetime.now(dt.timezone.utc).replace(minute=0, second=0, microsecond=0)
    os.makedirs('data/archive', exist_ok=True)
    new = {}
    def job(a):
        t, w = a
        ts = t.strftime('%Y%m%dT%H0000')
        for d in (t, t + dt.timedelta(days=1)):
            raw = fetch(BASE.format(d=d.strftime('%Y-%m-%d'), w=w, t=ts))
            if raw: return raw, w, ts
        return None, w, ts
    tasks = [(now - dt.timedelta(hours=i), w) for i in range(HOURS_BACK + 1) for w in STATIONS]
    with ThreadPoolExecutor(16) as ex:
        for raw, w, ts in ex.map(job, tasks):
            if not raw: continue
            try: o = decode(raw)
            except Exception as e:
                print('decode error', w, ts, e, file=sys.stderr); continue
            new[(o['wigos'], o['time'])] = o
    print('fetched', len(new), 'observations')
    by_day = {}
    for (w, t), o in new.items(): by_day.setdefault(t[:10], []).append(o)
    for day, obs in by_day.items():
        p = 'data/archive/%s.json' % day
        old = {(o['wigos'], o['time']): o for o in load(p, [])}
        old.update({(o['wigos'], o['time']): o for o in obs})
        json.dump(sorted(old.values(), key=lambda o: (o['time'], o['wigos'])), open(p, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    allobs = {}
    for f in sorted(os.listdir('data/archive'))[-3:]:
        for o in load('data/archive/' + f, []):
            k = o['wigos']
            if k not in allobs or o['time'] > allobs[k]['time']: allobs[k] = o
    json.dump({'updated': now.strftime('%Y-%m-%dT%H:%M:%SZ'), 'stations': sorted(allobs.values(), key=lambda o: o['wigos'])},
              open('data/latest.json', 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))

if __name__ == '__main__':
    main()
#!/usr/bin/env python3
"""يجلب رصد محطات ليبيا (WIS2 / LNMC) من الروابط العامة ويحفظه كأرشيف JSON.
data/latest.json = آخر قراءة لكل محطة | data/archive/YYYY-MM-DD.json = أرشيف اليوم"""
import json, os, sys, urllib.request, datetime as dt
import eccodes

BASE = ('https://wis2data.kma.go.kr/data/{d}/cache/a/wis2/ly-lnmc/data/core/weather/'
        'surface-based-observations/synop/WIGOS_{w}_{t}.bufr4')
STATIONS = ['0-20000-0-62002','0-20000-0-62007','0-20000-0-62008','0-434-0-62009','0-20000-0-62011',
 '0-20000-0-62012','0-20000-0-62014','0-20000-0-62016','0-20000-0-62018','0-20000-0-62019',
 '0-20000-0-62054','0-20000-0-62055','0-434-0-62057','0-434-0-62058','0-434-0-62061','0-434-0-62063',
 '0-20000-0-62103','0-20000-0-62120','0-20000-0-62124','0-20000-0-62131','0-20000-0-62161',
 '0-20000-0-62200','0-434-0-62225','0-20000-0-62271']
HOURS_BACK = 8
BAD = lambda v: isinstance(v, (int, float)) and (abs(v) > 1e90 or v == 2147483647)

def decode(raw):
    h = eccodes.codes_new_from_message(raw)
    try:
        eccodes.codes_set(h, 'unpack', 1)
        def g(k):
            try: v = eccodes.codes_get(h, k)
            except Exception: return None
            return None if BAD(v) else v
        c = lambda x: None if x is None else round(x - 273.15, 1)
        r1 = lambda x: None if x is None else round(x, 1)
        p, m = g('#1#nonCoordinatePressure'), g('#1#pressureReducedToMeanSeaLevel')
        return dict(
            wigos='0-%s-%s-%s' % (g('#1#wigosIssuerOfIdentifier'), g('#1#wigosIssueNumber'), g('#1#wigosLocalIdentifierCharacter')),
            time='%04d-%02d-%02dT%02d:%02d:00Z' % (g('#1#year'), g('#1#month'), g('#1#day'), g('#1#hour'), g('#1#minute') or 0),
            name=(g('#1#stationOrSiteName') or '').strip(), lat=g('#1#latitude') and round(g('#1#latitude'), 4),
            lon=g('#1#longitude') and round(g('#1#longitude'), 4), elev=g('#1#heightOfStationGroundAboveMeanSeaLevel'),
            temp=c(g('#1#airTemperature')), dew=c(g('#1#dewpointTemperature')), rh=g('#1#relativeHumidity'),
            p_station=None if p is None else round(p / 100, 1), p_msl=None if m is None else round(m / 100, 1),
            wind_dir=g('#1#windDirection'), wind_ms=r1(g('#1#windSpeed')), vis_m=g('#1#horizontalVisibility'),
            cloud_pct=g('#1#cloudCoverTotal'), rain_mm=g('#1#totalPrecipitationOrTotalWaterEquivalent'))
    finally:
        eccodes.codes_release(h)

def fetch(url):
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'libya-weather-data'}), timeout=20) as r:
            b = r.read()
            return b if b[:4] == b'BUFR' and b[-4:] == b'7777' else None
    except Exception:
        return None

def load(path, default):
    try:
        return json.load(open(path, encoding='utf-8'))
    except Exception:
        return default

def main():
    now = dt.datetime.now(dt.timezone.utc).replace(minute=0, second=0, microsecond=0)
    os.makedirs('data/archive', exist_ok=True)
    new = {}
    for i in range(HOURS_BACK + 1):
        t = now - dt.timedelta(hours=i)
        ts = t.strftime('%Y%m%dT%H0000')
        for w in STATIONS:
            raw = None
            for d in (t, t + dt.timedelta(days=1)):
                raw = fetch(BASE.format(d=d.strftime('%Y-%m-%d'), w=w, t=ts))
                if raw: break
            if not raw: continue
            try: o = decode(raw)
            except Exception as e:
                print('decode error', w, ts, e, file=sys.stderr); continue
            new[(o['wigos'], o['time'])] = o
    print('fetched', len(new), 'observations')
    by_day = {}
    for (w, t), o in new.items(): by_day.setdefault(t[:10], []).append(o)
    for day, obs in by_day.items():
        p = 'data/archive/%s.json' % day
        old = {(o['wigos'], o['time']): o for o in load(p, [])}
        old.update({(o['wigos'], o['time']): o for o in obs})
        json.dump(sorted(old.values(), key=lambda o: (o['time'], o['wigos'])), open(p, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    allobs = {}
    for f in sorted(os.listdir('data/archive'))[-3:]:
        for o in load('data/archive/' + f, []):
            k = o['wigos']
            if k not in allobs or o['time'] > allobs[k]['time']: allobs[k] = o
    json.dump({'updated': now.strftime('%Y-%m-%dT%H:%M:%SZ'), 'stations': sorted(allobs.values(), key=lambda o: o['wigos'])},
              open('data/latest.json', 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))

if __name__ == '__main__':
    main()
#!/usr/bin/env python3
"""يجلب رصد محطات ليبيا (WIS2 / LNMC) من الروابط العامة ويحفظه كأرشيف JSON.
data/latest.json = آخر قراءة لكل محطة | data/archive/YYYY-MM-DD.json = أرشيف اليوم"""
import json, os, sys, urllib.request, datetime as dt
import eccodes

BASE = ('https://wis2data.kma.go.kr/data/{d}/cache/a/wis2/ly-lnmc/data/core/weather/'
        'surface-based-observations/synop/WIGOS_{w}_{t}.bufr4')
STATIONS = ['0-20000-0-62002','0-20000-0-62007','0-20000-0-62008','0-434-0-62009','0-20000-0-62011',
 '0-20000-0-62012','0-20000-0-62014','0-20000-0-62016','0-20000-0-62018','0-20000-0-62019',
 '0-20000-0-62054','0-20000-0-62055','0-434-0-62057','0-434-0-62058','0-434-0-62061','0-434-0-62063',
 '0-20000-0-62103','0-20000-0-62120','0-20000-0-62124','0-20000-0-62131','0-20000-0-62161',
 '0-20000-0-62200','0-434-0-62225','0-20000-0-62271']
HOURS_BACK = 8
BAD = lambda v: isinstance(v, (int, float)) and (abs(v) > 1e90 or v == 2147483647)

def decode(raw):
    h = eccodes.codes_new_from_message(raw)
    try:
        eccodes.codes_set(h, 'unpack', 1)
        def g(k):
            try: v = eccodes.codes_get(h, k)
            except Exception: return None
            return None if BAD(v) else v
        c = lambda x: None if x is None else round(x - 273.15, 1)
        r1 = lambda x: None if x is None else round(x, 1)
        p, m = g('#1#nonCoordinatePressure'), g('#1#pressureReducedToMeanSeaLevel')
        return dict(
            wigos='0-%s-%s-%s' % (g('#1#wigosIssuerOfIdentifier'), g('#1#wigosIssueNumber'), g('#1#wigosLocalIdentifierCharacter')),
            time='%04d-%02d-%02dT%02d:%02d:00Z' % (g('#1#year'), g('#1#month'), g('#1#day'), g('#1#hour'), g('#1#minute') or 0),
            name=(g('#1#stationOrSiteName') or '').strip(), lat=r1(g('#1#latitude') and round(g('#1#latitude'), 4)),
            lon=g('#1#longitude') and round(g('#1#longitude'), 4), elev=g('#1#heightOfStationGroundAboveMeanSeaLevel'),
            temp=c(g('#1#airTemperature')), dew=c(g('#1#dewpointTemperature')), rh=g('#1#relativeHumidity'),
            p_station=None if p is None else round(p / 100, 1), p_msl=None if m is None else round(m / 100, 1),
            wind_dir=g('#1#windDirection'), wind_ms=r1(g('#1#windSpeed')), vis_m=g('#1#horizontalVisibility'),
            cloud_pct=g('#1#cloudCoverTotal'), rain_mm=g('#1#totalPrecipitationOrTotalWaterEquivalent'))
    finally:
        eccodes.codes_release(h)

def fetch(url):
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'libya-weather-data'}), timeout=20) as r:
            return r.read()
    except Exception:
        return None

def load(path, default):
    try:
        return json.load(open(path, encoding='utf-8'))
    except Exception:
        return default

def main():
    now = dt.datetime.now(dt.timezone.utc).replace(minute=0, second=0, microsecond=0)
    os.makedirs('data/archive', exist_ok=True)
    new = {}
    for i in range(HOURS_BACK + 1):
        t = now - dt.timedelta(hours=i)
        ts = t.strftime('%Y%m%dT%H0000')
        for w in STATIONS:
            raw = None
            for d in (t, t + dt.timedelta(days=1)):
                raw = fetch(BASE.format(d=d.strftime('%Y-%m-%d'), w=w, t=ts))
                if raw: break
            if not raw: continue
            try: o = decode(raw)
            except Exception as e:
                print('decode error', w, ts, e, file=sys.stderr); continue
            new[(o['wigos'], o['time'])] = o
    print('fetched', len(new), 'observations')
    by_day = {}
    for (w, t), o in new.items(): by_day.setdefault(t[:10], []).append(o)
    for day, obs in by_day.items():
        p = 'data/archive/%s.json' % day
        old = {(o['wigos'], o['time']): o for o in load(p, [])}
        old.update({(o['wigos'], o['time']): o for o in obs})
        json.dump(sorted(old.values(), key=lambda o: (o['time'], o['wigos'])), open(p, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    allobs = {}
    for f in sorted(os.listdir('data/archive'))[-3:]:
        for o in load('data/archive/' + f, []):
            k = o['wigos']
            if k not in allobs or o['time'] > allobs[k]['time']: allobs[k] = o
    json.dump({'updated': now.strftime('%Y-%m-%dT%H:%M:%SZ'), 'stations': sorted(allobs.values(), key=lambda o: o['wigos'])},
              open('data/latest.json', 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))

if __name__ == '__main__':
    main()
