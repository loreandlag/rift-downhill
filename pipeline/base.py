"""Small things that stand about in every place (hay, rocks, barrels ...) and the people who watch, taken over from the props of an earlier racing project; python3 pipeline/base.py <path of its assets>."""
import json, sys, os
src = sys.argv[1] + '/props/'; out = os.path.dirname(os.path.abspath(__file__)) + '/../public/assets/props/'; os.makedirs(out, exist_ok=True)
j = json.load(open(src + 'props.json')); b = open(src + 'props.bin', 'rb').read(); o = b''; M = {}
for k, m in j['meshes'].items():
    if k == 'static': continue
    v, i = b[m['v']:m['v'] + m['nv'] * 28], b[m['i']:m['i'] + m['ni'] * 4]; M[k] = {**m, 'v': len(o), 'i': len(o) + len(v)}; o += v + i
json.dump({'meshes': M, 'colors': j['colors']}, open(out + 'props.json', 'w')); open(out + 'props.bin', 'wb').write(o); print(list(M), len(o) // 1000, 'kB')
