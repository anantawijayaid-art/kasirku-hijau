"""Hitung ulang semua angka olahan naskah KASIRKU-HIJAU (Lampiran 2 dan Lampiran 9)."""
F = {'kwh': 0.87, 'kwh_nasional': 0.79, 'lpg': 3.015, 'ron92': 2.305}   # Kalkulator Hijau v2
def emisi_t(kwh, lpg, bensin, fk=F['kwh']): return 12 * (kwh * fk + lpg * F['lpg'] + bensin * F['ron92']) / 1000
a, b = emisi_t(250, 60, 40), emisi_t(200, 42, 40)
print(f'H3 Bu Rina: {a:.3f} -> {b:.3f} t CO2e/tahun, turun {(a-b)/a*100:.2f}%')
print(f'H2 Prioritas 2: Rp50 juta x 1,46423 = {50*1.46423:.2f} kgCO2e (tidak berubah, H4 = 0%)')
print(f'H1 Rata-rata KUR: Rp180,01 T / 3,07 juta = Rp{180.01e12/3.07e6/1e6:.1f} juta per debitur ({180.01e12/3.07e6/1e6:.1f}% dari Rp100 juta)')
print(f'H5 Token: 200000 / 1444,70 = {200000/1444.70:.2f} kWh')
print(f'H6 Merchant UMKM: 44,86 x 96,68% = {44.86*0.9668:.2f} juta')
a2, b2 = emisi_t(250, 60, 40, F['kwh_nasional']), emisi_t(200, 42, 40, F['kwh_nasional'])
print(f'Kepekaan faktor nasional 0,79: turun {(a2-b2)/a2*100:.2f}%')
for r in (0.1, 0.5): print(f'Kepekaan LPG turun {r:.0%}: turun {(a-emisi_t(200, 60*(1-r), 40))/a*100:.2f}%')
biaya = {'uang harian pendamping': 20*24*57000, 'konsumsi pelatihan': 30*(57000+2*17000), 'narasumber pelatihan': 2*2*900000,
         'transpor pelatihan': 20*170000, 'sosialisasi pedagang': 200*17000, 'konsumsi FGD': 25*(57000+2*17000),
         'narasumber FGD': 2*2*900000, 'teknologi': 0}
T = sum(biaya.values())
print(f'Lampiran 9 total Fase I: Rp{T:,} | per debitur Rp{T/200:,.0f} | per paspor bulanan Rp{T/600:,.0f} | porsi pendamping {biaya["uang harian pendamping"]/T:.1%}')
