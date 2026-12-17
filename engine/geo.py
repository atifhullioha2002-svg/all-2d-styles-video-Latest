"""World map data (Natural Earth via world-atlas, public domain) + a simple camera."""
import json, math, os
import numpy as np

_DATA = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'data')
_CACHE = {}

ALIASES = {
    'USA': 'United States of America', 'US': 'United States of America', 'UK': 'United Kingdom',
    'Britain': 'United Kingdom', 'UAE': 'United Arab Emirates', 'Kashmir': None,
}


def _decode(topo):
    tf = topo.get('transform')
    arcs = []
    for arc in topo['arcs']:
        a = np.array(arc, dtype=float)
        if tf:
            a = np.cumsum(a, axis=0)
            a = a * tf['scale'] + tf['translate']
        arcs.append(a)

    def ring(idx):
        pts = []
        for i in idx:
            a = arcs[i] if i >= 0 else arcs[~i][::-1]
            pts.append(a if not pts else a[1:])
        return np.concatenate(pts)

    countries = {}
    for g in topo['objects']['countries']['geometries']:
        name = g.get('properties', {}).get('name', '?')
        polys = []
        if g['type'] == 'Polygon':
            polys.append([ring(r) for r in g['arcs']])
        elif g['type'] == 'MultiPolygon':
            for p in g['arcs']:
                polys.append([ring(r) for r in p])
        countries.setdefault(name, []).extend(polys)
    return countries


def world(res='50m'):
    if res not in _CACHE:
        with open(os.path.join(_DATA, f'countries-{res}.json')) as f:
            c = _decode(json.load(f))
        flat = []
        for name, polys in c.items():
            for p in polys:
                outer = p[0]
                flat.append((name, p, outer[:, 0].min(), outer[:, 0].max(), outer[:, 1].min(), outer[:, 1].max()))
        _CACHE[res] = (c, flat)
    return _CACHE[res]


def country(name):
    name = ALIASES.get(name, name)
    c, _ = world()
    if name not in c:
        close = [k for k in c if k.lower().startswith(str(name).lower()[:4])]
        raise SystemExit(f'Country "{name}" not in map data. Close matches: {close[:6]}')
    return c[name]


def _area_centroid(r):
    x, y = r[:, 0], r[:, 1]
    a = x * np.roll(y, -1) - np.roll(x, -1) * y
    A = a.sum() / 2
    if abs(A) < 1e-9:
        return 0, x.mean(), y.mean()
    cx = ((x + np.roll(x, -1)) * a).sum() / (6 * A)
    cy = ((y + np.roll(y, -1)) * a).sum() / (6 * A)
    return abs(A), cx, cy


def centroid(name):
    best = max((_area_centroid(p[0]) for p in country(name)), key=lambda v: v[0])
    return best[1], best[2]


def bbox(name):
    big = max(country(name), key=lambda p: _area_centroid(p[0])[0])[0]
    return big[:, 0].min(), big[:, 0].max(), big[:, 1].min(), big[:, 1].max()


class Camera:
    """view = (lon, lat, span) where span = degrees of longitude across the frame."""

    def __init__(self, lon, lat, span, W=1920, H=1080, k=None):
        self.lon, self.lat, self.span, self.W, self.H = lon, lat, span, W, H
        self.k = k if k is not None else math.cos(math.radians(lat))
        self.sc = W / (span * self.k)

    def xy(self, lon, lat):
        return (self.W / 2 + (lon - self.lon) * self.k * self.sc, self.H / 2 - (lat - self.lat) * self.sc)

    def apply(self, ctx):
        ctx.translate(self.W / 2, self.H / 2)
        ctx.scale(self.sc, self.sc)
        ctx.translate(-self.lon * self.k, self.lat)

    def bounds(self, margin=0.15):
        hw = self.span / 2 * (1 + margin)
        hh = self.H / self.sc / 2 * (1 + margin)
        return self.lon - hw, self.lon + hw, self.lat - hh, self.lat + hh


def fit(points, pad=0.25, W=1920, H=1080, min_span=2.0):
    """View that fits a list of (lon, lat)."""
    lons = [p[0] for p in points]
    lats = [p[1] for p in points]
    lon, lat = (min(lons) + max(lons)) / 2, (min(lats) + max(lats)) / 2
    k = math.cos(math.radians(lat))
    span_w = (max(lons) - min(lons)) * (1 + 2 * pad)
    span_h = (max(lats) - min(lats)) * (1 + 2 * pad) * (W / H) / k
    return [lon, lat, max(span_w, span_h, min_span)]


def view_lerp(a, b, p):
    """Fly between two views: centre linear, zoom in log space."""
    lon = a[0] + (b[0] - a[0]) * p
    lat = a[1] + (b[1] - a[1]) * p
    span = math.exp(math.log(a[2]) + (math.log(b[2]) - math.log(a[2])) * p)
    return lon, lat, span

