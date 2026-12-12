#!/usr/bin/env python3
"""Candidatos literales en llamadas de texto de familias narrativas, a un corte git.
Uso: python tools/auditoria/extraer_texto_runtime.py f2d76350 > runtime.tsv
Incluye UI y cuaderno; una fila no demuestra accesibilidad. Plantillas se indican como tales.
"""
import csv,re,subprocess,sys
rev=sys.argv[1] if len(sys.argv)>1 else 'f2d76350'
base='ElBosque/Assets/_Project/Scripts/'
paths=subprocess.check_output(['git','ls-tree','-r','--name-only',rev,'--',base],text=True).splitlines()
names=[p[len(base):-3] for p in paths if p.endswith('.cs') and '/DevTools/' not in p and '/Editor/' not in p]
call=re.compile(r'\b(Messages\.Show|Notebook\.NotePlace|Notebook\.SetObjective|Speak|Ask|Mark)\s*\(')
literal=re.compile(r'"(?:\\.|[^"\\])*"')
writer=csv.writer(sys.stdout,delimiter='\t',lineterminator='\n')
writer.writerow(['Ámbito','Ubicación','Turno','Hablante visible o inferido','Texto en f2d76350','Referencia o condición'])
for name in names:
 path=base+name+'.cs'
 try: src=subprocess.check_output(['git','show',rev+':'+path],text=True,stderr=subprocess.DEVNULL)
 except subprocess.CalledProcessError: continue
 for m in call.finditer(src):
  # Balancear paréntesis sin interpretar las cadenas como código.
  pos=m.end(); depth=1; quoted=False; escaped=False
  while pos<len(src) and depth:
   c=src[pos]
   if quoted:
    if escaped: escaped=False
    elif c=='\\': escaped=True
    elif c=='"': quoted=False
   elif c=='"': quoted=True
   elif c=='(': depth+=1
   elif c==')': depth-=1
   pos+=1
  body=src[m.end():pos-1]
  matches=list(literal.finditer(body)); i=0
  prefix=src[:m.start()]; cases=list(re.finditer(r'case\s+([^:\n]+):',prefix))
  case=cases[-1].group(1) if cases and m.start()-cases[-1].start()<2500 else 'consultar condición en fuente'
  while i<len(matches):
   t=matches[i]; value=t.group()[1:-1].replace('\\"','"').replace('\\n',' / '); end=t.end(); j=i+1
   while j<len(matches) and re.fullmatch(r'\s*\+\s*',body[end:matches[j].start()]):
    value+=matches[j].group()[1:-1].replace('\\"','"').replace('\\n',' / '); end=matches[j].end(); j+=1
   i=j
   if len(value)<7 or not re.search(r'\s',value) or re.fullmatch(r'[a-z0-9_. /]+',value): continue
   line=src.count('\n',0,m.end()+t.start())+1
   who='Sin etiqueta'; match=re.match(r'^([^|:]{1,38})[|:]\s*(.*)',value)
   if match and (m.group(1) in ('Speak','Ask','Messages.Show','Mark')):
    who=match.group(1); value=match.group(2)
   kind={'Messages.Show':'mensaje o narración','Notebook.NotePlace':'cuaderno (título o nota)','Notebook.SetObjective':'objetivo UI','Speak':'diálogo o etiqueta','Ask':'diálogo u opción','Mark':'mensaje o marca'}[m.group(1)]
   # Una cadena vecina de + variable es una plantilla, no una frase completa.
   before=body[max(0,t.start()-45):t.start()]; after=body[end:end+45]
   dynamic=bool(re.search(r'\+\s*$',before) or re.match(r'\s*\+\s*(?!")',after))
   detail=f'{m.group(1)}; {case}' + ('; fragmento de plantilla con variable: consultar expresión completa' if dynamic else '')
   writer.writerow(['candidato C# · '+kind,f'{path}:{line}',case,who,value,detail])
