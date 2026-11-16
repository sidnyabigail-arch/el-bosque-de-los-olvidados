"""Renderiza las cámaras del gato sin guardar cambios en el .blend."""
import bpy,json,time,sys
from pathlib import Path

OUT=Path('/home/usuario/Projects/Game/Art/Gato/modelo-concepto-v1')
preview='--preview' in sys.argv
kind='preview' if preview else 'final'
status_path=OUT/('render-'+kind+'-status.json')
scene=bpy.data.scenes['Gato_Concepto_Detallado_v1'];bpy.context.window.scene=scene
device='CPU'
try:
    preferences=bpy.context.preferences.addons['cycles'].preferences
    preferences.compute_device_type='CUDA';preferences.get_devices()
    if any(d.type=='CUDA' for d in preferences.devices):
        for d in preferences.devices:d.use=d.type=='CUDA'
        device='GPU'
except Exception as e:print('CPU fallback: '+str(e),flush=True)
jobs=[('gato-completo','CAM_Personaje_completo',(720,900) if preview else (1280,1600)),
      ('cara-y-campanita','CAM_Cara_y_campanita',(850,850) if preview else (1600,1600)),
      ('espalda-y-bolso','CAM_Espalda_y_bolso',(720,900) if preview else (1280,1600))]
if not preview:jobs.append(('vista-pixel-nativa','CAM_Personaje_completo',(320,400)))
results=[]
def status(state,**more):
    status_path.write_text(json.dumps({'state':state,'device':device,'completed':results,**more},ensure_ascii=False,indent=2))
try:
    for i,(name,camera,size) in enumerate(jobs):
        scene.camera=bpy.data.objects[camera];scene.render.engine='CYCLES';scene.cycles.device=device
        scene.cycles.samples=20 if preview else 64;scene.cycles.use_denoising=True
        scene.render.threads_mode='FIXED';scene.render.threads=4
        scene.render.resolution_x,scene.render.resolution_y=size;scene.render.resolution_percentage=100
        path=OUT/(name+('-preview' if preview else '')+'.png');scene.render.filepath=str(path)
        status('running',current=name,index=i+1,total=len(jobs));started=time.time()
        bpy.ops.render.render(write_still=True)
        results.append({'name':name,'file':str(path),'resolution':list(size),'seconds':round(time.time()-started,2)})
    status('complete')
except Exception as e:
    status('error',message=repr(e));raise
