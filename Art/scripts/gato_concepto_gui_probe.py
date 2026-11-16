"""Comprueba la apertura gráfica del gato y deja la ventana abierta."""
import bpy,json,time
from pathlib import Path

folder=Path('/home/usuario/Projects/Game/Art/Gato/modelo-concepto-v1')
started=time.monotonic();stage=0
status_path=folder/'gui-check.json'
def status(state,**other):
    status_path.write_text(json.dumps({'state':state,'file':bpy.data.filepath,'background':bpy.app.background,
      'seconds':round(time.monotonic()-started,2),**other},ensure_ascii=False,indent=2))
status('file_loaded')
def probe():
    global stage
    try:
        if stage==0:
            window=bpy.context.window_manager.windows[0];screen=window.screen
            area=next(a for a in screen.areas if a.type=='VIEW_3D');region=next(r for r in area.regions if r.type=='WINDOW')
            assert area.spaces.active.shading.type=='SOLID'
            scene=window.scene
            before={name:getattr(scene.render,name) for name in ['filepath','resolution_x','resolution_y','resolution_percentage']}
            scene.render.filepath=str(folder/'visor-blender.png')
            scene.render.resolution_x=1000;scene.render.resolution_y=1000;scene.render.resolution_percentage=100
            with bpy.context.temp_override(window=window,screen=screen,area=area,region=region):
                bpy.ops.render.opengl(write_still=True,view_context=True)
            for name,value in before.items():setattr(scene.render,name,value)
            stage=1;status('viewport_captured',capture=str(folder/'visor-blender.png'));return 2.0
        status('ready',capture=str(folder/'visor-blender.png'));return None
    except Exception as error:status('error',message=repr(error));return None
bpy.app.timers.register(probe,first_interval=3)
