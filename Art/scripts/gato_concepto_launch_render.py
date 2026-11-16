import bpy,subprocess,json
from pathlib import Path

folder=Path('/home/usuario/Projects/Game/Art/Gato/modelo-concepto-v1')
settings=json.loads((folder/'render-request.json').read_text())
preview=settings.get('preview',True);kind='preview' if preview else 'final'
command=['/home/usuario/blender/blender','--background',bpy.data.filepath,
         '--python','/home/usuario/Projects/Game/Art/scripts/gato_concepto_render_worker.py']
if preview:command+=['--','--preview']
with (folder/('render-'+kind+'.log')).open('w') as log:
    process=subprocess.Popen(command,stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
result={'pid':process.pid,'kind':kind,'status':str(folder/('render-'+kind+'-status.json'))}
