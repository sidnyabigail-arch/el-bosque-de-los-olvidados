import bpy
import subprocess
from pathlib import Path

folder=Path('/home/usuario/Projects/Game/Art/CorazonBlanco/arbol-detallado-v2')
with (folder/'render-preview.log').open('w') as log:
    worker=subprocess.Popen(['/home/usuario/blender/blender','--background',bpy.data.filepath,
                             '--python','/home/usuario/Projects/Game/Art/scripts/arbol_render_worker_v2.py','--','--preview'],
                             stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
result={'pid':worker.pid,'log':str(folder/'render-preview.log'),'status':str(folder/'render-preview-status.json')}
