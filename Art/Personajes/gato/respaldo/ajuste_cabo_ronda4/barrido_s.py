import itertools, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tramos4 as t4
t4.W_HUECO, t4.W_RAIZ, t4.W_BAJO = 10.0, 0.0, 1.0
m = t4.acc.cargar_medidas()
dat = t4.Datos(m)
orden = ["raiz", "curva", "subida", "lomo", "pliegue", "caida"]
res = []
for roll, fc, fl, tl, fp, pp, yaw in itertools.product((0, 90, 180, -90), (170, -170), (110, -110), (0, 45, -45), (110, -110), (-40, 40), (-30, 30)):
    p = {"px": 488, "py": 600, "prof": 0.03, "yaw": yaw, "pitch": -80, "roll": roll, "rampa": 0.015, "rampa_p": 0.045, "a0": 0.125,
         "l_raiz": 0.04, "f_raiz": 0, "t_raiz": 0, "g_raiz": 0, "p_raiz": 0,
         "l_curva": 0.06, "f_curva": fc, "t_curva": 0, "g_curva": 0, "p_curva": 0,
         "l_subida": 0.06, "f_subida": 0, "t_subida": 0, "g_subida": 0, "p_subida": 0,
         "l_lomo": 0.10, "f_lomo": fl, "t_lomo": tl, "g_lomo": 0, "p_lomo": 0,
         "l_pliegue": 0.04, "f_pliegue": fp, "t_pliegue": 0, "g_pliegue": 0, "p_pliegue": pp,
         "l_caida": 0.12, "f_caida": 0, "t_caida": 0, "g_caida": 0, "p_caida": 0, "orden": orden}
    p = t4.limitar(p)
    E, d = t4.coste(p, dat, True)
    res.append((E, d, p))
res.sort(key=lambda r: r[0])
for E, d, p in res[:8]:
    print(round(E, 2), {k: d[k] for k in ("iou", "hueco", "final_px", "pen", "ang_caida", "raiz_bajo")},
          {k: p[k] for k in ("roll", "yaw", "f_curva", "f_lomo", "t_lomo", "f_pliegue", "p_pliegue")}, flush=True)
for i, (E, d, p) in enumerate(res[:3]):
    json.dump(p, open(f"S{i}.json", "w"), indent=1)
