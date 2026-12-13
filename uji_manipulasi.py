"""Uji kecurangan: pada 120 struk bersih, satu angka (kWh atau volume) dinaikkan 10 persen
tanpa mengubah medan lain. Struk sunting harus ditolak uji konsistensi."""
import random, sys, copy
from multiprocessing import Pool
sys.path.insert(0, __import__('os').path.dirname(__file__))
from struk_umum import *
BENIH = 2027
def satu(i):
    rng = random.Random(BENIH * 1000 + i); d = data_token(rng) if i < 60 else data_spbu(rng)
    s = copy.deepcopy(d)
    if s['jenis'] == 'token': s['kwh'] = round(s['kwh'] * 1.10, 1)
    else: s['vol'] = round(s['vol'] * 1.10, 2)
    return d['jenis'], baca(render(s), s['jenis'])[0]
if __name__ == '__main__':
    with Pool(2) as p: r = p.map(satu, range(120))
    tk = sum(ok for j, ok in r if j == 'token'); sp = sum(ok for j, ok in r if j == 'spbu')
    print(f'Struk sunting lolos: token {tk}/60, SPBU {sp}/60, total {tk+sp}/120')
