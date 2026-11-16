"""Renders de inspección del árbol; no guarda cambios en el archivo de autoría."""
import bpy
import json
import time
import sys
from pathlib import Path

OUT=Path('/home/usuario/Projects/Game/Art/CorazonBlanco/arbol-detallado-v2')
preview='--preview' in sys.argv
kind='preview' if preview else 'final'
status_file=OUT/('render-'+kind+'-status.json')
asset=bpy.data.scenes['Arbol_Central_Detalle_v2']
main=bpy.data.scenes['CorazonBlanco_Concepto_v1']
jobs=[
    {'name':'arbol-completo','scene':asset,'camera':'AR_Camara_arbol_completo','size':(1100,1100) if preview else (2000,2000),'samples':20 if preview else 64},
    {'name':'tronco-y-raices','scene':asset,'camera':'AR_Camara_tronco_raices','size':(1200,1000) if preview else (2000,1600),'samples':24 if preview else 64},
    {'name':'santuario-solo-arbol-modificado','scene':main,'camera':'Camara_isometrica','size':(960,640) if preview else (1536,1024),'samples':20 if preview else 48},
]
results=[]
device='CPU'
try:
    preferences=bpy.context.preferences.addons['cycles'].preferences
    preferences.compute_device_type='CUDA';preferences.get_devices()
    if any(d.type=='CUDA' for d in preferences.devices):
        for d in preferences.devices:d.use=d.type=='CUDA'
        device='GPU'
except Exception as exc:
    print('CUDA no disponible; se usa CPU: '+str(exc),flush=True)
def status(value):
    status_file.write_text(json.dumps(value,ensure_ascii=False,indent=2))
    print('AR_PROGRESS:'+json.dumps(value,ensure_ascii=False),flush=True)
try:
    for i,job in enumerate(jobs):
        scene=job['scene'];bpy.context.window.scene=scene;scene.camera=bpy.data.objects[job['camera']]
        scene.render.engine='CYCLES';scene.cycles.device=device;scene.cycles.samples=job['samples'];scene.cycles.use_denoising=True
        scene.render.threads_mode='FIXED';scene.render.threads=5
        scene.render.resolution_x,scene.render.resolution_y=job['size'];scene.render.resolution_percentage=100
        scene.render.image_settings.file_format='PNG'
        suffix='-preview' if preview else ''
        scene.render.filepath=str(OUT/(job['name']+suffix+'.png'))
        status({'state':'running','current':job['name'],'device':device,'index':i+1,'total':len(jobs),'completed':results})
        started=time.time()
        try:bpy.ops.render.render(write_still=True,scene=scene.name)
        except RuntimeError:
            if device!='GPU':raise
            device='CPU';scene.cycles.device=device
            print('Fallo de CUDA; reintento de este render con CPU.',flush=True)
            bpy.ops.render.render(write_still=True,scene=scene.name)
        results.append({'name':job['name'],'file':scene.render.filepath,'seconds':round(time.time()-started,2),
                        'resolution':list(job['size']),'samples':job['samples'],'device':device})
    status({'state':'complete','completed':results})
except Exception as exc:
    status({'state':'error','message':str(exc),'completed':results})
    raise
