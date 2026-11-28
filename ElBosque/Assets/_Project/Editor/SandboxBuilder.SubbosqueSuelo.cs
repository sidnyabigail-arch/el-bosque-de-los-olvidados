using System;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;
using UnityEngine.Rendering;

namespace ElBosque.EditorTools
{
    public static partial class SandboxBuilder
    {
        sealed partial class SubGeometry
        {
            readonly List<Vector3> vertices=new List<Vector3>();
            readonly List<Vector2> uv=new List<Vector2>();
            readonly List<int> triangles=new List<int>();
            public void Triangle(Vector3 a,Vector3 b,Vector3 c)
            {
                int k=vertices.Count;
                foreach(var v in new[]{a,b,c}){vertices.Add(v);uv.Add(new Vector2(v.x,v.z));}
                triangles.Add(k);triangles.Add(k+1);triangles.Add(k+2);
            }
            public void Quad(Vector3 a,Vector3 b,Vector3 c,Vector3 d){Triangle(a,b,c);Triangle(a,c,d);}
            public void Top(Vector3 a,Vector3 b,Vector3 c)
            {
                if(Vector3.Cross(b-a,c-a).y<0)Triangle(a,c,b);else Triangle(a,b,c);
            }
            public void TopQuad(Vector3 a,Vector3 b,Vector3 c,Vector3 d){Top(a,b,c);Top(a,c,d);}
            public SubGeometry Soffit(float depth)
            {
                var mesh=new SubGeometry();
                var drop=Vector3.down*depth;
                for(int i=0;i<triangles.Count;i+=3)
                    mesh.Triangle(vertices[triangles[i]]+drop,vertices[triangles[i+2]]+drop,vertices[triangles[i+1]]+drop);
                return mesh;
            }
            public IReadOnlyList<Vector3> WorldVertices => vertices;
            public Bounds WorldBounds()
            {
                var bounds=new Bounds(vertices[0],Vector3.zero);
                foreach(var vertex in vertices) bounds.Encapsulate(vertex);
                return bounds;
            }
            // En una terraza cóncava o un puente que dobla, el centro de la caja puede
            // quedar sobre el canal. El ancla se proyecta al triángulo realmente transitable.
            public Vector3 WalkPivot(Vector3? near = null)
            {
                Vector3 target=near ?? WorldBounds().center;
                Vector3 best=vertices[0];
                float distance=float.PositiveInfinity;
                for(int i=0;i<triangles.Count;i+=3)
                {
                    var a=vertices[triangles[i]];var b=vertices[triangles[i+1]];var c=vertices[triangles[i+2]];
                    float area=SubArea(a,b,c);
                    if(Mathf.Abs(area)<.000001f)continue;
                    float u=SubArea(target,b,c)/area,v=SubArea(a,target,c)/area,w=1-u-v;
                    if(u>=0 && v>=0 && w>=0)return a*u+b*v+c*w;
                    Vector3 middle=(a+b+c)/3f;
                    void CheckEdge(Vector3 from,Vector3 to)
                    {
                        var edge=to-from;var horizontal=edge;horizontal.y=0;
                        float t=Mathf.Clamp01(Vector3.Dot(target-from,horizontal)/Mathf.Max(.000001f,horizontal.sqrMagnitude));
                        var point=Vector3.MoveTowards(from+t*edge,middle,.025f);
                        float d=(point.x-target.x)*(point.x-target.x)+(point.z-target.z)*(point.z-target.z);
                        if(d<distance){distance=d;best=point;}
                    }
                    CheckEdge(a,b);CheckEdge(b,c);CheckEdge(c,a);
                }
                return best;
            }
            public Mesh BuildMesh(Vector3 pivot)
            {
                var mesh=new Mesh();
                mesh.indexFormat=vertices.Count>65000?IndexFormat.UInt32:IndexFormat.UInt16;
                mesh.SetVertices(vertices.Select(vertex=>vertex-pivot).ToList());
                mesh.SetUVs(0,uv);
                mesh.SetTriangles(triangles,0);
                mesh.RecalculateNormals();
                mesh.RecalculateBounds();
                return mesh;
            }
            public GameObject Save(string name,Transform parent,Material mat,bool collision=false)
            {
                if(vertices.Count==0)return null;
                SubCarveWaterwall(name);
                // El firme de una escalera se mueve junto con sus peldaños y se selecciona
                // en el mismo objeto. Los dibujos del suelo conservan las UV medidas en el mundo.
                Vector3 pivot=mat?WorldBounds().center:parent.position;
                var saved=SubSaveEditableMesh(BuildMesh(pivot),name);
                GameObject go=mat?SubMeshObject(name,parent,pivot,saved,new[]{mat}):parent.gameObject;
                if(collision)go.AddComponent<MeshCollider>().sharedMesh=saved;
                return go;
            }
        }
        static void SubAgruparObras(Transform world)
        {
            var street=world.Find("Terrazas y calles");
            Physics.SyncTransforms();
            // El punto de edición queda accesible aunque el centro de la plaza esté
            // ocupado por el pilón, una vivienda o sus muebles.
            var obstructions=new List<Bounds>();
            var town=world.Find("Edificios, memorias y soportes");
            if(town)obstructions.AddRange(town.GetComponentsInChildren<Renderer>().Select(r=>r.bounds));
            var fuente=world.Find("Canales del archivo/Fuente_Del_Manantial");
            if(fuente)obstructions.Add(fuente.GetComponent<Renderer>().bounds);
            foreach(Transform place in street)
            {
                var floor=place.Find(place.name+" - suelo");
                if(!floor)continue;
                var collider=floor.GetComponent<MeshCollider>();
                var original=place.position;
                bool Visible(Vector3 p)
                {
                    foreach(var offset in new[]{Vector3.zero,Vector3.left*.18f,Vector3.right*.18f,Vector3.forward*.18f,Vector3.back*.18f})
                        if(!collider.Raycast(new Ray(p+offset+Vector3.up*.24f,Vector3.down),out _,.5f))return false;
                    var sight=new Ray(p+Vector3.up*.06f,(SubCameraPosition-p).normalized);
                    foreach(var bounds in obstructions)
                    {
                        if(bounds.IntersectRay(sight,out float hit) && hit<4f)return false;
                        if(bounds.max.y<p.y+.06f || bounds.min.y>p.y+1.6f)continue;
                        if(p.x>=bounds.min.x-.33f && p.x<=bounds.max.x+.33f &&
                           p.z>=bounds.min.z-.33f && p.z<=bounds.max.z+.33f)return false;
                    }
                    return !Physics.CheckCapsule(p+Vector3.up*.26f,p+Vector3.up*.76f,.20f,~0,QueryTriggerInteraction.Ignore);
                }
                // Frente de la fuente, a la derecha del pilón: la pintura deja aquí pavimento libre.
                var preferred=place.name=="Plaza del abasto"?SubPixel(936,809,original.y):original;
                var pivot=Visible(preferred)?preferred:original;
                if(!Visible(pivot))
                {
                    bool found=false;
                    for(int ring=1;ring<=18 && !found;ring++)
                    {
                        int samples=8*ring;
                        for(int i=0;i<samples;i++)
                        {
                            float angle=i*Mathf.PI*2f/samples;
                            var next=original+new Vector3(Mathf.Sin(angle),0,-Mathf.Cos(angle))*(ring*.32f);
                            if(!Visible(next))continue;
                            pivot=next;found=true;break;
                        }
                    }
                }
                if(pivot==original)continue;
                var children=place.Cast<Transform>().Select(t=>(piece:t,at:t.position)).ToArray();
                place.position=pivot;
                foreach(var child in children)child.piece.position=child.at;
            }
            void Fijar(string obra,string tramo)
            {
                var pieza=world.Find(obra);
                if(pieza)pieza.SetParent(street.Find(tramo),true);
            }
            Fijar("Árbol incrustado en la plaza","Calle del mosaico");
            Fijar("Canales del archivo/Puente_De_Dos_Ojos","Puente de los estandartes");
            Fijar("Canales del archivo/Puente_De_Dos_Ojos_Oriental","Puente de los estandartes");
            Fijar("Canales del archivo/Puente_De_La_Cascada","Andén de los registros");
        }

        static float SubArea(Vector3 a, Vector3 b, Vector3 c)=>(b.x-a.x)*(c.z-a.z)-(b.z-a.z)*(c.x-a.x);
        static void SubPolygon(SubGeometry geometry,Vector3[] points,List<Vector3[]> openings)
        {
            var indices=Enumerable.Range(0,points.Length).ToList();
            float area=0;
            for(int i=0;i<points.Length;i++) area+=SubArea(Vector3.zero,points[i],points[(i+1)%points.Length]);
            if(area<0)indices.Reverse();
            while(indices.Count>2)
            {
                bool found=false;
                for(int slot=0;slot<indices.Count;slot++)
                {
                    int a=indices[(slot+indices.Count-1)%indices.Count], b=indices[slot], c=indices[(slot+1)%indices.Count];
                    if(SubArea(points[a],points[b],points[c])<.00001f)continue;
                    if(indices.Any(j=>j!=a && j!=b && j!=c && SubArea(points[a],points[b],points[j])>=0 &&
                        SubArea(points[b],points[c],points[j])>=0 && SubArea(points[c],points[a],points[j])>=0))continue;
                    SubClippedTop(geometry,points[a],points[b],points[c],openings);indices.RemoveAt(slot);found=true;break;
                }
                if(!found)throw new InvalidOperationException("Contorno de terraza cruzado o con vértices repetidos");
            }
        }

        // En cada vano hay intradós, dovelas radiales y machones; el agua puede
        // verse realmente por debajo del puente desde otro ángulo.
        static void SubArcade(SubGeometry wall,SubGeometry trims,Vector3 a,Vector3 b,Vector3 inside,float low)
        {
            float length=Vector3.Distance(a,b);
            int arches=Mathf.Max(1,Mathf.RoundToInt(length/3.25f));
            Vector3 down=Vector3.down, inset=inside*.30f;
            for(int j=0;j<arches;j++)
            {
                Vector3 l=Vector3.Lerp(a,b,(float)j/arches),r=Vector3.Lerp(a,b,(float)(j+1)/arches);
                float height=Mathf.Min(Mathf.Min(l.y,r.y)-low-.20f,(r-l).magnitude*.42f);
                float spring=Mathf.Min(l.y,r.y)-.40f-height;
                Vector3 last=l, lastOuter=l;
                for(int i=0;i<=14;i++)
                {
                    float angle=Mathf.PI*i/14f;
                    float u=.5f-Mathf.Cos(angle)*.365f;
                    Vector3 p=Vector3.Lerp(l,r,u);p.y=spring+Mathf.Sin(angle)*height;
                    Vector3 outer=p+(r-l).normalized*(-Mathf.Cos(angle)*.14f)+Vector3.up*Mathf.Sin(angle)*.16f;
                    if(i>0)
                    {
                        Vector3 topL=last;topL.y=Mathf.Lerp(l.y,r.y,.5f-Mathf.Cos(Mathf.PI*(i-1)/14)*.365f);
                        Vector3 topR=p;topR.y=Mathf.Lerp(l.y,r.y,u);
                        wall.Quad(last,topL,topR,p);wall.Quad(p+inset,last+inset,last,p);
                        Vector3 front=-inside*.033f;
                        trims.Quad(Vector3.Lerp(last,p,.035f)+front,Vector3.Lerp(lastOuter,outer,.035f)+front,
                                   Vector3.Lerp(lastOuter,outer,.965f)+front,Vector3.Lerp(last,p,.965f)+front);
                    }
                    last=p;lastOuter=outer;
                }
                foreach(var span in new[]{new Vector2(0,.135f),new Vector2(.865f,1)})
                {
                    var e=Vector3.Lerp(l,r,span.x);var f=Vector3.Lerp(l,r,span.y);
                    var eb=e;eb.y=low;var fb=f;fb.y=low;
                    wall.Quad(eb,e,f,fb);wall.Quad(fb,f,f+inset,fb+inset);wall.Quad(eb+inset,e+inset,e,eb);
                }
            }
        }

        // En una ciudad en niveles un mismo X/Z puede pertenecer a dos calles.
        // Sólo se vacía el forjado cuando la escalera queda dentro de la altura del gato.
        static List<Vector3[]> SubOpenings(float deckY,SubWalk[] routes)
        {
            var result=new List<Vector3[]>();
            foreach(var route in routes)
            {
                var pts=route.puntos.Select(pt=>pt.World).ToArray();
                for(int i=0;i<pts.Length-1;i++)
                {
                    var a=pts[i]; var b=pts[i+1]; float rise=b.y-a.y;
                    if(Mathf.Abs(rise)<.001f)continue;
                    float t0=(deckY+.015f-a.y)/rise, t1=(deckY-1.14f-a.y)/rise;
                    float lo=Mathf.Max(0,Mathf.Min(t0,t1)),hi=Mathf.Min(1,Mathf.Max(t0,t1));
                    if(hi<=lo)continue;
                    Vector3 Width(int j)
                    {
                        var dir=pts[Mathf.Min(j+1,pts.Length-1)]-pts[Mathf.Max(0,j-1)];dir.y=0;
                        return Vector3.Cross(dir.normalized,Vector3.up)*(route.ancho*.5f+.05f);
                    }
                    var u=Width(i);var v=Width(i+1);
                    var clip=new[]{Vector3.Lerp(a-u,b-v,lo),Vector3.Lerp(a+u,b+v,lo),
                                   Vector3.Lerp(a+u,b+v,hi),Vector3.Lerp(a-u,b-v,hi)};
                    if(SubArea(clip[0],clip[1],clip[2])<0)Array.Reverse(clip);
                    result.Add(clip);
                }
            }
            return result;
        }
        static List<Vector3> SubHalfPlane(List<Vector3> polygon,Vector3 a,Vector3 b,bool inside)
        {
            var output=new List<Vector3>();int sign=inside?1:-1;
            for(int i=0;i<polygon.Count;i++)
            {
                var p=polygon[i];var q=polygon[(i+1)%polygon.Count];
                float d=sign*SubArea(a,b,p),e=sign*SubArea(a,b,q);
                if(d>=0)output.Add(p);
                if((d>0 && e<0)||(d<0 && e>0))output.Add(Vector3.LerpUnclamped(p,q,d/(d-e)));
            }
            return output;
        }
        static void SubClippedTop(SubGeometry geometry,Vector3 a,Vector3 b,Vector3 c,List<Vector3[]> clips)
        {
            var remnants=new List<List<Vector3>> {new List<Vector3>{a,b,c}};
            foreach(var clip in clips)
            {
                var next=new List<List<Vector3>>();
                foreach(var poly in remnants)
                {
                    bool outside=false;
                    for(int i=0;i<clip.Length && !outside;i++)
                        outside=poly.All(p=>SubArea(clip[i],clip[(i+1)%clip.Length],p)<=.00001f);
                    if(outside){next.Add(poly);continue;}
                    var active=poly;
                    for(int i=0;i<clip.Length && active.Count>=3;i++)
                    {
                        var q=clip[i];var r=clip[(i+1)%clip.Length];
                        var keep=SubHalfPlane(active,q,r,false);if(keep.Count>=3)next.Add(keep);
                        active=SubHalfPlane(active,q,r,true);
                    }
                }
                remnants=next;
            }
            foreach(var poly in remnants)for(int i=2;i<poly.Count;i++)
                if(Mathf.Abs(SubArea(poly[0],poly[i-1],poly[i]))>.000002f)geometry.Top(poly[0],poly[i-1],poly[i]);
        }
        static bool SubInsideOpening(Vector3 p,Vector3[] clip)
        {
            for(int i=0;i<clip.Length;i++)if(SubArea(clip[i],clip[(i+1)%clip.Length],p)<-.001f)return false;
            return true;
        }
        static IEnumerable<(Vector3 start,Vector3 end)> SubMasonrySpans(Vector3 a,Vector3 b,List<Vector3[]> openings)
        {
            int count=Mathf.Max(1,Mathf.CeilToInt(Vector3.Distance(a,b)/.13f));
            int first=-1;
            for(int i=0;i<=count;i++)
            {
                bool masonry=i<count && !openings.Any(h=>SubInsideOpening(Vector3.Lerp(a,b,(i+.5f)/count),h));
                if(masonry && first<0)first=i;
                if(!masonry && first>=0)
                {
                    yield return (Vector3.Lerp(a,b,(float)first/count),Vector3.Lerp(a,b,(float)i/count));
                    first=-1;
                }
            }
        }

        // En estos tramos el FBX ya proporciona la fachada, con vanos abiertos.
        // Las fracciones corresponden a los extremos medidos en la pintura.
        static (float start,float end) SubWallExtent(string terrace,int side)
        {
            if(terrace=="Andén de los registros" && subPieces.ContainsKey("Puente_De_La_Cascada"))
            {
                if(side==5)return (0f,(1484f-1398f)/(1484f-1363f));
                if(side==6)return ((1363f-1207f)/(1363f-1204f),1f);
            }
            if(terrace=="Calle de las dos casas" && subPieces.ContainsKey("Puente_De_Dos_Ojos"))
            {
                if(side==5)return (0f,(629f-613f)/(629f-601f));
                if(side==6)return ((601f-550f)/(601f-501f),1f);
            }
            return (0f,1f);
        }

        // Una albardilla remata un desnivel. El desembarco y la plaza se solapan
        // a cota cero: sus límites de parcela quedan bajo el mismo pavimento.
        static List<Vector3[]> SubExposedCap(SubPlan plan,SubTerrace deck,List<Vector3[]> openings)
        {
            if(deck.nombre!="Desembarco del pozo" && deck.nombre!="Plaza del abasto")return openings;
            var cover=new List<Vector3[]>(openings);
            foreach(var other in plan.terrazas)
            {
                if(other==deck || Mathf.Abs(other.cota-deck.cota)>.001f)continue;
                var floor=new SubGeometry();
                SubPolygon(floor,other.puntos.Select(p=>p.World).ToArray(),openings);
                var face=floor.WorldVertices;
                for(int i=0;i<face.Count;i+=3)cover.Add(new[]{face[i],face[i+2],face[i+1]});
            }
            foreach(var walk in plan.pasos)
            {
                var line=walk.puntos.Select(p=>p.World).ToArray();
                var half=SubWalkSides(line,walk.ancho);
                for(int i=1;i<line.Length;i++)
                {
                    var a=line[i-1];var b=line[i];
                    if(Mathf.Abs(a.y-deck.cota)>.001f || Mathf.Abs(b.y-deck.cota)>.001f)continue;
                    var h=half[i-1];var k=half[i];
                    var strip=new[]{a-h,a+h,b+k,b-k};
                    if(SubArea(strip[0],strip[1],strip[2])<0)Array.Reverse(strip);
                    cover.Add(strip);
                }
            }
            return cover;
        }

        static void SubBuildTerrace(Transform root,SubTerrace deck,SubPlan plan)
        {
            var pts=deck.puntos.Select(p=>p.World).ToArray();
            var group=Group(deck.nombre,root);
            var openings=SubOpenings(deck.cota,plan.pasos);
            var exposedCap=SubExposedCap(plan,deck,openings);
            var cap=new SubGeometry();SubPolygon(cap,pts,openings);
            group.position=cap.WalkPivot();
            cap.Save(deck.nombre+" - suelo",group,SubPavimento(deck.nombre),true);
            cap.Soffit(.24f).Save(deck.nombre+" - intradós del forjado",group,SubWall);
            var walls=new SubGeometry();var edges=new SubGeometry();
            var center=pts.Aggregate(Vector3.zero,(sum,v)=>sum+v)/pts.Length;
            for(int i=0;i<pts.Length;i++)
            {
                var start=pts[i];var end=pts[(i+1)%pts.Length];
                var inward=Vector3.Cross((end-start).normalized,Vector3.up);
                if(Vector3.Dot(inward,center-(start+end)*.5f)<0)inward=-inward;
                var extent=SubWallExtent(deck.nombre,i);
                foreach(var span in SubMasonrySpans(Vector3.Lerp(start,end,extent.start),
                                                      Vector3.Lerp(start,end,extent.end),openings))
                {
                    var a=span.start;var b=span.end;
                    bool arch=(deck.nombre=="Plaza del abasto" || deck.nombre=="Andén de los registros" || deck.nombre=="Archivo de las primeras órdenes")
                            && Vector3.Distance(a,b)>3 && ((a.z+b.z)/2<center.z || (a.x+b.x)/2>center.x);
                    if(arch)SubArcade(walls,edges,a,b,inward,-3.9f);
                    else
                    {
                        var bottomA=a;bottomA.y=-4;var bottomB=b;bottomB.y=-4;
                        walls.Quad(bottomA,a,b,bottomB);
                    }
                }
                // La albardilla sigue el borde físico de la terraza también por encima del arco de autor.
                foreach(var span in SubMasonrySpans(start,end,exposedCap))
                {
                    var a=span.start;var b=span.end;var length=Vector3.Distance(a,b);
                    int n=Mathf.Max(1,Mathf.RoundToInt(length/.55f));
                    for(int k=0;k<n;k++)
                    {
                        var l=Vector3.Lerp(a,b,(k+.025f)/n)-inward*.025f+Vector3.up*.009f;
                        var r=Vector3.Lerp(a,b,(k+.975f)/n)-inward*.025f+Vector3.up*.009f;
                        edges.TopQuad(l,r,r+inward*.19f,l+inward*.19f);
                        edges.Quad(l-Vector3.up*.105f,l,r,r-Vector3.up*.105f);
                    }
                }
            }
            walls.Save(deck.nombre+" - fábrica",group,SubWall);
            edges.Save(deck.nombre+" - dovelas y albardillas",group,SubCap);
            if(deck.nombre=="Descansillo de los dos archivos")SubWaterPortal(group);
        }

        static void SubBuildWalk(Transform root,SubWalk walk)
        {
            var pts=walk.puntos.Select(p=>p.World).ToArray();
            var group=Group(walk.nombre,root);
            var sides=SubWalkSides(pts,walk.ancho);
            var paved=new SubGeometry();var ramp=new SubGeometry();var front=new SubGeometry();
            var arches=new SubGeometry();var structure=new SubGeometry();
            var stoneTreads=new[]{new SubGeometry(),new SubGeometry(),new SubGeometry()};
            int course=0;
            // El mercado y el desembarco cubren íntegramente este paso a la misma cota.
            // Su firme sigue bajo los pies del gato. La piedra visible pertenece a las dos plazas.
            bool cubiertoPorPlaza=walk.nombre=="Camino del desembarco al mercado";
            float resalto=cubiertoPorPlaza ? -.025f : .015f;
            float lastHeight=pts[0].y+resalto;
            bool onFoundation=walk.nombre=="Escalera del brocal del pozo";
            for(int i=0;i<pts.Length-1;i++)
            {
                Vector3 a=pts[i],b=pts[i+1],u=sides[i],v=sides[i+1];
                ramp.TopQuad(a-u,a+u,b+v,b-v);
                int steps=Mathf.Max(1,Mathf.CeilToInt(Mathf.Abs(b.y-a.y)/.12f));
                for(int k=0;k<steps;k++)
                {
                    float t0=(float)k/steps,t1=(k+1f)/steps;
                    var l=Vector3.Lerp(a-u,b-v,t0);var r=Vector3.Lerp(a+u,b+v,t0);
                    var ll=Vector3.Lerp(a-u,b-v,t1);var rr=Vector3.Lerp(a+u,b+v,t1);
                    var bottomL=l-Vector3.up*.27f;var bottomR=r-Vector3.up*.27f;
                    var bottomLL=ll-Vector3.up*.27f;var bottomRR=rr-Vector3.up*.27f;
                    if(onFoundation)
                    {
                        bottomL.y=bottomR.y=Mathf.Min(bottomL.y,-.09f);
                        bottomLL.y=bottomRR.y=Mathf.Min(bottomLL.y,-.09f);
                    }
                    float top=(l.y+ll.y)*.5f+resalto;
                    l.y=r.y=ll.y=rr.y=top;
                    if(Mathf.Abs(b.y-a.y)>.001f)
                    {
                        // Cada huella es una hilada de bloques completos. La junta y la
                        // caliza son coplanares; desde arriba no flotan cintas sobre la grada.
                        int blocks=Mathf.Max(2,Mathf.RoundToInt(walk.ancho/.53f));
                        float previous=0;
                        for(int stone=0;stone<blocks;stone++)
                        {
                            float end=stone==blocks-1?1f:(stone+1f+(course%2==0?.18f:-.18f))/blocks;
                            float shoulder=stone==blocks-1?end:end-.010f/walk.ancho;
                            var block=stoneTreads[(course+stone*2)%stoneTreads.Length];
                            block.TopQuad(Vector3.Lerp(l,r,previous),Vector3.Lerp(l,r,shoulder),
                                          Vector3.Lerp(ll,rr,shoulder),Vector3.Lerp(ll,rr,previous));
                            if(shoulder<end)front.TopQuad(Vector3.Lerp(l,r,shoulder),Vector3.Lerp(l,r,end),
                                                         Vector3.Lerp(ll,rr,end),Vector3.Lerp(ll,rr,shoulder));
                            previous=end;
                        }
                        course++;
                    }
                    else if(!cubiertoPorPlaza)paved.TopQuad(l,r,rr,ll);
                    if(Mathf.Abs(top-lastHeight)>.0005f)
                    {
                        Vector3 rise=Vector3.up*(top-lastHeight);
                        front.Quad(l-rise,l,r,r-rise);
                    }
                    structure.Quad(bottomL,l,ll,bottomLL);
                    structure.Quad(bottomRR,rr,r,bottomR);
                    // Canto y intradós continuos en las gradas sobre los canales.
                    structure.Quad(bottomL,bottomLL,bottomRR,bottomR);
                    if(i==0 && k==0)structure.Quad(bottomR,r,l,bottomL);
                    if(i==pts.Length-2 && k==steps-1)structure.Quad(bottomLL,ll,rr,bottomRR);
                    lastHeight=top;
                }
                if(walk.nombre.Contains("Puente"))
                {
                    float cut=0f;
                    if(walk.nombre=="Puente de los estandartes" && subPieces.ContainsKey("Puente_De_Dos_Ojos"))
                        cut=i<3?1f:i==3?.41f:0f;
                    if(cut<1f)
                    {
                        SubArcade(front,arches,Vector3.Lerp(a-u,b-v,cut),b-v,u.normalized,-3.9f);
                        SubArcade(front,arches,b+v,Vector3.Lerp(a+u,b+v,cut),-u.normalized,-3.9f);
                    }
                }
            }
            // Mitad de la longitud recorrida, sobre el eje del puente, aun cuando tenga un codo.
            float middleDistance=0;
            for(int i=1;i<pts.Length;i++)middleDistance+=Vector3.Distance(pts[i-1],pts[i])*.5f;
            for(int i=1;i<pts.Length;i++)
            {
                float span=Vector3.Distance(pts[i-1],pts[i]);
                if(middleDistance<=span || i==pts.Length-1)
                {
                    group.position=ramp.WalkPivot(Vector3.Lerp(pts[i-1],pts[i],middleDistance/Mathf.Max(.00001f,span)));
                    break;
                }
                middleDistance-=span;
            }
            paved.Save(walk.nombre+" - losas",group,SubFloor);
            front.Save(walk.nombre+" - alzados",group,SubWall);
            arches.Save(walk.nombre+" - roscas",group,SubCap);
            string[] colors={"e7dbe7","dfd0e1","eddfed"};
            for(int i=0;i<stoneTreads.Length;i++)
                stoneTreads[i].Save(walk.nombre+" - huellas de caliza "+i,group,
                    SubMat("Huellas de cantería "+i,colors[i],"Aparejo de las galerías",.54f));
            structure.Save(walk.nombre+" - bóveda y zancas",group,SubWall);
            ramp.Save(walk.nombre+" - firme",group,null,true);
        }

        static Vector3[] SubWalkSides(Vector3[] pts,float width)
        {
            var sides=new Vector3[pts.Length];
            for(int i=0;i<pts.Length;i++)
            {
                Vector3 incoming=pts[i]-pts[Mathf.Max(0,i-1)],outgoing=pts[Mathf.Min(pts.Length-1,i+1)]-pts[i];
                incoming.y=outgoing.y=0;
                if(i==0)incoming=outgoing;
                if(i==pts.Length-1)outgoing=incoming;
                var dir=(incoming.normalized+outgoing.normalized).normalized;
                float half=width*.5f/Mathf.Max(.70f,Vector3.Dot(dir,incoming.normalized));
                sides[i]=Vector3.Cross(dir,Vector3.up)*half;
            }
            return sides;
        }
    }
}
