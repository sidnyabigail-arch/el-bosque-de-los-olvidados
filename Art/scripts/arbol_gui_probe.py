"""Prueba la apertura gráfica y captura el visor de una copia de edición."""
import bpy,json,sys,time
from pathlib import Path

folder=Path('/home/usuario/Projects/Game/Art/CorazonBlanco/apertura-segura-v3')
prefix='asset' if Path(bpy.data.filepath).name.startswith('arbol-central') else 'santuario'
status_file=folder/(prefix+'-gui-check.json')
started=time.monotonic()
should_quit='--quit' in sys.argv
stage=0

def report(state,**details):
    status_file.write_text(json.dumps({'state':state,'file':bpy.data.filepath,
        'background':bpy.app.background,'seconds':round(time.monotonic()-started,2),**details},ensure_ascii=False,indent=2))

report('file_loaded')

def check():
    global stage
    try:
        if stage==0:
            window=bpy.context.window_manager.windows[0]
            screen=window.screen
            area=next(a for a in screen.areas if a.type=='VIEW_3D')
            region=next(r for r in area.regions if r.type=='WINDOW')
            assert area.spaces.active.shading.type=='SOLID'
            scene=window.scene
            render_state={key:getattr(scene.render,key) for key in ['filepath','resolution_x','resolution_y','resolution_percentage']}
            image_format=scene.render.image_settings.file_format
            scene.render.filepath=str(folder/(prefix+'-visor.png'))
            scene.render.resolution_x=1200;scene.render.resolution_y=900;scene.render.resolution_percentage=100
            scene.render.image_settings.file_format='PNG'
            with bpy.context.temp_override(window=window,screen=screen,area=area,region=region):
                graph=bpy.context.evaluated_depsgraph_get()
                visible=[inst.object for inst in graph.object_instances if inst.show_self and inst.object.type=='MESH']
                visible_faces=sum(len(o.data.polygons) for o in visible)
                bpy.ops.render.opengl(write_still=True,view_context=True)
            for key,value in render_state.items():setattr(scene.render,key,value)
            scene.render.image_settings.file_format=image_format
            report('viewport_captured',visible_meshes=len(visible),visible_faces=visible_faces,
                   capture=str(folder/(prefix+'-visor.png')),workspace=window.workspace.name)
            stage=1
            return 2.0
        previous=json.loads(status_file.read_text())
        previous['state']='ready';previous['seconds']=round(time.monotonic()-started,2)
        status_file.write_text(json.dumps(previous,ensure_ascii=False,indent=2))
        if should_quit:bpy.ops.wm.quit_blender()
    except Exception as exc:
        report('error',message=repr(exc))
        if should_quit:bpy.ops.wm.quit_blender()
    return None

bpy.app.timers.register(check,first_interval=3.0)
