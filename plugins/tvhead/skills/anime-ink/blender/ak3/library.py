"""One entry point for every reusable preset: locations, props (cast/fx/cams/looks register here too).

    from ak3 import library as L
    L.catalog()                       # {'sets': [...], 'props': [...]}
    S = L.location('city.neon_street', seed=2)   # or just L.location('neon_street')
    L.prop('katana', variant=3, loc=(0, 0, 1))
"""
import importlib

SET_MODULES = ('city', 'domain', 'nature', 'urban2')


def _sets():
    out = {}
    for m in SET_MODULES:
        try:
            mod = importlib.import_module(f'ak3.sets.{m}')
        except ImportError:
            continue
        table = getattr(mod, 'PRESETS', None) or getattr(mod, 'SETS', {})
        for k, fn in table.items():
            out[f'{m}.{k}'] = fn
    return out


def location(name, seed=0, **opts):
    S = _sets()
    if name not in S:
        hits = [k for k in S if k.split('.', 1)[1] == name]
        if len(hits) != 1:
            raise KeyError(f'{name!r}: use one of {sorted(S)}')
        name = hits[0]
    return S[name](seed=seed, **opts)


def prop(name, **kw):
    from ak3 import props
    return props.build(name, **kw)


def catalog():
    from ak3 import props
    return dict(sets=sorted(_sets()), props={c: sorted(n for n in props.PROPS if props.CATEGORY[n] == c)
                                             for c in sorted(set(props.CATEGORY.values()))})

