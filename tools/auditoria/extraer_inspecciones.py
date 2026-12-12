#!/usr/bin/env python3
"""Extrae observaciones y citas serializadas Examinable de las escenas activas de un corte git.
Uso: python tools/auditoria/extraer_inspecciones.py f2d76350 > inspecciones.tsv
La referencia a una escena no demuestra que una interacción sea alcanzable en partida.
"""
import csv,re,subprocess,sys,yaml
rev=sys.argv[1] if len(sys.argv)>1 else 'f2d76350'
def read(path): return subprocess.check_output(['git','show',rev+':'+path],text=True)
settings=read('ElBosque/ProjectSettings/EditorBuildSettings.asset')
scenes=re.findall(r'enabled: 1\n    path: (.+)',settings)
w=csv.writer(sys.stdout,delimiter='\t',lineterminator='\n')
w.writerow(['Ámbito','Ubicación','Turno','Hablante visible o inferido','Texto en f2d76350','Referencia o condición'])
for scene in scenes:
 path='ElBosque/'+scene
 raw=read(path)
 for m in re.finditer(r'^--- !u!114 &\d+\n.*?(?=^--- !u!|\Z)',raw,re.M|re.S):
  block=m.group()
  cls=re.search(r'm_EditorClassIdentifier: .*?\.([A-Za-z]+)\s*$',block,re.M)
  if not cls or cls.group(1) not in ('Examinable','InspectionPoint','WitnessInspection','ArchiveReading','FloodedChart'): continue
  kind=cls.group(1)
  d=yaml.safe_load(block.split('\n',1)[1])['MonoBehaviour']
  n=raw.count('\n',0,m.start())+1
  for field in (('observation','note') if kind=='Examinable' else ('title','body')):
   value=d.get(field)
   if not value: continue
   fieldmatch=re.search(r'^  '+field+':',block,re.M)
   lineno=n+block.count('\n',0,fieldmatch.start()) if fieldmatch else n
   scope='ensayo · Sandbox' if scene.endswith('/Sandbox.unity') else 'campaña · inspección'
   detail=(kind+'; nota de cuaderno al consumir por primera vez' if field=='note' else kind+'; lectura serializada')
   if d.get('requiredFlag'): detail+='; requiere '+str(d['requiredFlag'])
   if d.get('hiddenFrom'): detail+='; oculto desde '+str(d['hiddenFrom'])
   w.writerow([scope,f'{path}:{lineno}',str(d.get('persistentId') or d.get('label'))+' · '+field,'Narración o cita sin etiqueta',str(value).replace('\n',' / '),detail])
