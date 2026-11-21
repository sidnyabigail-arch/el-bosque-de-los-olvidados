"""Exporta los pigmentos de los kits para el importador de Unity sin cargar Blender."""
import ast
import json
from pathlib import Path

SCRIPTS=Path(__file__).resolve().parent
OUT=SCRIPTS.parent/'Subbosque/referencia/pigmentos.json'
TINTAS={'Arquitectura':'arquitectura','Caverna':'caverna','Memorias':'memorias','Ribazos':'hiedra','Testimonios':'arquitectura','Abasto':'abasto','Canteria':'canteria','Rescate':'rescate','Luminarias':'luminarias'}
EMISION={
    'CristalMiel':.87,'CristalAmbar':.65,'LuzDelUmbral':.85,
    'VidrioDeAceite':.56,'MielTraslucida':.90,'AscuaDeMarfil':1.20,
    'LlamaFarol':1.1,'VidrioFarol':.65,
    'SetaVioleta':.22,'SetaLamela':.40,'SetaLuminosa':.78,
    'SB_VentanaLuz':.85,'SB_EcoEmision':.92,'SB_EcoBorde':.72,'SB_EcoTrama':.35,
    'SB_LuzAceite':.75,'SBAb_VidrioLuz':.72,'EspumaCascada':.13,
}
def main():
    rows=[]
    for kit,script in TINTAS.items():
        syntax=ast.parse((SCRIPTS/f'subbosque_{script}.py').read_text())
        palette=next(ast.literal_eval(node.value) for node in syntax.body if isinstance(node,ast.Assign)
                     and any(isinstance(key,ast.Name) and key.id in {'PALETA','RGB'} for key in node.targets))
        for key,c in palette.items():
            rows.append(dict(kit='Subbosque_'+kit,material=key,rgb=c if isinstance(c,str)
                             else ''.join(f'{n:02x}' for n in c),brillo=EMISION.get(key,0)))
    OUT.write_text(json.dumps(dict(pigmentos=rows),indent=2,ensure_ascii=False)+'\n')

if __name__=='__main__':
    main()
