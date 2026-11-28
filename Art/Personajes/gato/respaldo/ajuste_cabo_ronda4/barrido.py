import itertools, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tramos4 as t4
m = t4.acc.cargar_medidas()
dat = t4.Datos(m)
res = []
for tl, fl, fp, pp, tc, yaw in itertools.product((65, -65), (-40, 40), (-170, 170), (-30, 0, 30), (-40, 0, 40), (-15, 15)):
    p = {"px": 470, "py": 625, "prof": 0.03, "yaw": yaw, "pitch": 15, "roll": -90, "rampa": 0.02, "rampa_p": 0.045, "a0": 0.125,
         "l_raiz": 0.04, "f_raiz": 0, "t_raiz": 0, "g_raiz": 0, "p_raiz": 0,
         "l_lomo": 0.16, "f_lomo": fl, "t_lomo": tl, "g_lomo": 0, "p_lomo": 0,
         "l_pliegue": 0.05, "f_pliegue": fp, "t_pliegue": 0, "g_pliegue": 0, "p_pliegue": pp,
         "l_caida": 0.13, "f_caida": 0, "t_caida": tc, "g_caida": 0, "p_caida": 0}
    p = t4.limitar(p)
    E, d = t4.coste(p, dat, True)
    res.append((E, d, p))
res.sort(key=lambda r: r[0])
for E, d, p in res[:8]:
    print(round(E, 2), d, {k: p[k] for k in ("yaw", "t_lomo", "f_lomo", "f_pliegue", "p_pliegue", "t_caida")})
for i, (E, d, p) in enumerate(res[:4]):
    json.dump(p, open(f"F{i}.json", "w"), indent=1)
