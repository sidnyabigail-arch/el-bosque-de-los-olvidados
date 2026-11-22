"""Regenera el perfil del shader después de reconstruir la región en Unity.
blender -b -P Art/scripts/subbosque_perfil_boveda.py desde la raíz del proyecto.
"""
from collections import Counter
from math import cos, sin, pi
from pathlib import Path
import re
import struct
import zlib

from mathutils import Vector
from mathutils.bvhtree import BVHTree

project=Path(__file__).resolve().parents[2]/'ElBosque/Assets/_Project'
meshes=project/'Art/Models/Subbosque/Relieve'
output=project/'Art/Textures/Subbosque/Perfil de la gruta.png'
center=Vector((-1,4,0))
width,height=1024,512

def load_shell():
    vertices=[]
    faces=[]
    lookup={}
    border=Counter()
    chunks=sorted(meshes.glob('Bóveda de esquisto *.asset'))
    if len(chunks)!=4:
        raise ValueError(f'Se esperaban cuatro mallas de la bóveda en {meshes}')
    for path in chunks:
        text=path.read_text()
        def field(name):
            return re.search(r'^\s*'+name+r': (\w+)',text,re.M)[1]
        blob=bytes.fromhex(field('_typelessdata'))
        count=int(field('m_VertexCount'))
        stride=len(blob)//count
        ids=[]
        for i in range(count):
            pos=struct.unpack_from('<3f',blob,i*stride)
            if pos not in lookup:
                lookup[pos]=len(vertices)
                vertices.append(pos)
            ids.append(lookup[pos])
        size='<H' if int(field('m_IndexFormat'))==0 else '<I'
        indices=[ids[k] for k, in struct.iter_unpack(size,bytes.fromhex(field('m_IndexBuffer')))]
        for i in range(0,len(indices),3):
            a,b,c=indices[i:i+3]
            faces.append((a,b,c))
            border.update((tuple(sorted(edge)) for edge in ((a,b),(b,c),(c,a))))
    # El casco visible acaba en un borde bajo el lecho. Este abanico sólo cierra
    # el volumen de consulta; no se importa como geometría del escenario.
    rim=[edge for edge,uses in border.items() if uses==1]
    if not rim or max(vertices[a][1] for edge in rim for a in edge)>-2:
        raise ValueError('La cáscara tiene una abertura por encima del lecho')
    bottom=len(vertices)
    vertices.append((center.x,min(vertices[a][1] for edge in rim for a in edge),center.z))
    faces.extend((a,b,bottom) for a,b in rim)
    return BVHTree.FromPolygons(vertices,faces,all_triangles=True)

def write_png(tree):
    scanlines=bytearray()
    azimuths=[((x+.5)/width-.5)*2*pi for x in range(width)]
    columns=[(cos(phi),sin(phi)) for phi in azimuths]
    for row in range(height):
        latitude=(.5-(row+.5)/height)*pi
        vertical=sin(latitude); horizontal=cos(latitude)
        scanlines.append(0)
        for x,z in columns:
            distance=tree.ray_cast(center,(horizontal*x,vertical,horizontal*z),64)[3]
            if distance is None:
                raise ValueError(f'La sonda de la fila {row} sale del volumen')
            hi,lo=divmod(round(distance/64*65535),256)
            scanlines.extend((hi,lo,0))
    def chunk(name,data):
        return struct.pack('>I',len(data))+name+data+struct.pack('>I',zlib.crc32(name+data))
    header=struct.pack('>IIBBBBB',width,height,8,2,0,0,0)
    output.write_bytes(b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',header)
                       +chunk(b'IDAT',zlib.compress(scanlines,9))+chunk(b'IEND',b''))
    print(f'{width*height} mediciones radiales → {output}')

if __name__=='__main__':
    write_png(load_shell())
