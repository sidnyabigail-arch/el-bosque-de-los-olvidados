from pathlib import Path
base=Path('/home/usuario/Projects/Game/Art/scripts')
for filename in ['corazon_blanco_build.py','corazon_blanco_render_final.py']:
    source=base/filename
    exec(compile(source.read_text(),str(source),'exec'))
