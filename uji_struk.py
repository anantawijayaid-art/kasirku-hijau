"""Uji KASIR-Pindai: 60 struk token + 60 struk SPBU simulasi, tujuh skenario foto.
Diterima = lolos uji konsistensi; 'angka salah lolos' = diterima tetapi berbeda dari nilai asli."""
import random, sys, json, time
from multiprocessing import Pool
sys.path.insert(0, __import__('os').path.dirname(__file__))
from struk_umum import *
BENIH = 2027
def satu(args):
    i, s = args; rng = random.Random(BENIH * 1000 + i)
    d = data_token(rng) if i < 60 else data_spbu(rng)
    img = ganggu(render(d), s, random.Random(BENIH * 7 + i * 10 + s))
    ok, v, k = baca(img, d['jenis'])
    return dict(i=i, s=s, jenis=d['jenis'], diterima=ok, salah=(ok and not benar(v, d)), varian=k)
if __name__ == '__main__':
    t0 = time.time()
    with Pool(2) as p: hasil = p.map(satu, [(i, s) for s in range(7) for i in range(120)], chunksize=10)
    json.dump(hasil, open('hasil_uji_struk.json', 'w'))
    print(f"{'Skenario':28}{'Token':>9}{'SPBU':>9}{'Total':>10}{'Salah lolos':>13}")
    for s in range(7):
        r = [h for h in hasil if h['s'] == s]
        tk = sum(h['diterima'] for h in r if h['jenis'] == 'token'); sp = sum(h['diterima'] for h in r if h['jenis'] == 'spbu')
        print(f"{SKENARIO[s]:28}{tk:>6}/60{sp:>6}/60{tk+sp:>6}/120{sum(h['salah'] for h in r):>13}")
    T = sum(h['diterima'] for h in hasil); print(f"TOTAL {T}/840 = {T/8.4:.1f}%  salah lolos {sum(h['salah'] for h in hasil)}")
    print('dipulihkan varian 2-3:', sum(h['diterima'] and h['varian'] > 1 for h in hasil), '| ke jalur cadangan:', 840 - T, f'| {time.time()-t0:.0f} detik')
