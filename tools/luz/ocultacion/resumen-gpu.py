"""Resume el reloj gráfico de los pases y su control vacío, en milisegundos."""
import csv
from pathlib import Path
from statistics import median
import sys

carpeta = Path(sys.argv[1])
with (carpeta / 'gpu-gl.tsv').open() as archivo:
    filas = list(csv.DictReader(archivo, delimiter='\t'))

def medidas(filas):
    tiempos = sorted(float(fila['GPU_ms']) for fila in filas)
    return len(tiempos), median(tiempos), tiempos[int(.95 * (len(tiempos) - 1))]

activos = medidas([f for f in filas if f['fantasmas'] == 'True'])
vacios = medidas([f for f in filas if f['fantasmas'] == 'False'])
with (carpeta / 'gpu-resumen.tsv').open('w') as archivo:
    salida = csv.writer(archivo, delimiter='\t', lineterminator='\n')
    salida.writerow(['intervalo', 'muestras', 'mediana_ms', 'p95_ms'])
    for nombre, (n, m, p) in [('Intervalo con fantasmas', activos), ('Mismo intervalo sin fantasmas', vacios)]:
        salida.writerow([nombre, n, f'{m:.6f}', f'{p:.6f}'])
    salida.writerow(['Diferencia de medianas', activos[0]+vacios[0], f'{activos[1]-vacios[1]:.6f}', ''])
