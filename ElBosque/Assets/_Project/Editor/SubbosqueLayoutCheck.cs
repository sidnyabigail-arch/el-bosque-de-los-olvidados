using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text;
using UnityEngine;

namespace ElBosque.EditorTools
{
    // Cada celda puede contener varias calles superpuestas. La búsqueda conserva su altura.
    public static class SubbosqueLayoutCheck
    {
        const float Cell=.22f,Radius=.18f,Height=.85f,Step=.12f;
        const int CountX=210, CountZ=250;
        static readonly Vector3 Origin=new Vector3(-24,0,-26);
        sealed class Node
        {
            public Vector3 position;
            public float distance=-1;
            public int x,z;
        }
        static readonly (string name,int px,int py,float level)[] Goals={
            ("Umbral interior del pozo",102,757,1.18f),("Balcón del archivo",645,155,4.32f),("Escalera del pozo",145,790,1.18f),("Mercado",589,816,0),
            // Lado del mercado, a 45 cm de la pared exterior del brocal.
            ("Pilón",824,809,0),
            ("Mosaico de la calle media",924,459,1.4f),("Refugio oriental",1040,328,1.4f),
            ("Lector de los tres testimonios",1345,558,2.4f),("Casa de la fotografía",310,384,1.4f),
            ("Calle de las copias",434,494,.55f),("Archivo histórico",629,221,2.7f),
            ("Escalera del taller",742,173,3.6f),("Portón del núcleo",1375,173,3.6f)
        };
        public static string Run(string path)
        {
            if(UnityEngine.SceneManagement.SceneManager.GetActiveScene().name!="Subbosque")throw new InvalidOperationException("Abre la escena Subbosque");
            Physics.SyncTransforms();
            string traversals=WalkStairs(out var walked);
            var cat=UnityEngine.Object.FindAnyObjectByType<CharacterController>();
            bool was=cat.enabled;cat.enabled=false;
            string grid;
            try{grid=Measure(path,cat.transform.position,walked);}
            finally{cat.enabled=was;}
            return grid+"\n"+traversals;
        }
        // Prueba la línea central en ambos sentidos. Un camino alternativo nunca
        // puede hacer aprobar unas escaleras cortadas o encerradas por un peto.
        public static string WalkStairs()=>WalkStairs(out _);
        static string WalkStairs(out List<(Vector3 a,Vector3 b,float length)> walked)
        {
            walked=new List<(Vector3 a,Vector3 b,float length)>();
            var cat=UnityEngine.Object.FindAnyObjectByType<CharacterController>();
            var report=new StringBuilder();
            int passed=0, attempts=0;
            bool enabled=cat.enabled;
            var runner=new GameObject("Prueba temporal de escaleras");
            var control=runner.AddComponent<CharacterController>();
            control.height=cat.height;control.radius=cat.radius;control.center=cat.center;
            control.stepOffset=cat.stepOffset;control.slopeLimit=cat.slopeLimit;
            control.skinWidth=cat.skinWidth;control.minMoveDistance=cat.minMoveDistance;
            cat.enabled=false;
            try
            {
                foreach(var line in SandboxBuilder.SubWalkLines())
                {
                    string Pass(Vector3[] points)
                    {
                        attempts++;
                        control.enabled=false;
                        runner.transform.position=points[0]+Vector3.up*.06f;
                        control.enabled=true;
                        Physics.SyncTransforms();
                        for(int j=0;j<12;j++)control.Move(Vector3.down*.027f);
                        for(int seg=1;seg<points.Length;seg++)
                        {
                            Vector3 a=points[seg-1],b=points[seg],dir=b-a;dir.y=0;
                            int steps=Mathf.Max(1,Mathf.CeilToInt(dir.magnitude/.035f));
                            for(int i=1;i<=steps;i++)
                            {
                                var want=Vector3.Lerp(a,b,(float)i/steps);
                                Vector3 delta=want-runner.transform.position;delta.y=0;
                                var before=runner.transform.position;
                                // El motor reduce la velocidad efectiva al subir. Dale tiempo a alcanzar
                                // cada punto, pero nunca teletransportes la cápsula al siguiente escalón.
                                for(int tick=0;tick<8;tick++)
                                {
                                    control.Move(Vector3.ClampMagnitude(delta,.060f)+Vector3.down*.028f);
                                    delta=want-runner.transform.position;delta.y=0;
                                    if(delta.sqrMagnitude<.012f*.012f)break;
                                }
                                var pos=runner.transform.position;
                                float horizontal=Vector2.Distance(new Vector2(pos.x,pos.z),new Vector2(want.x,want.z));
                                if(horizontal>.19f||Mathf.Abs(pos.y-want.y)>.26f)
                                {
                                    var obstacle=Physics.SphereCastAll(before+Vector3.up*.29f,.16f,dir.normalized,.31f,~0,QueryTriggerInteraction.Ignore)
                                        .Where(hit=>hit.collider!=control).Select(h=>h.collider.name).Distinct();
                                    var around=Physics.OverlapCapsule(want+Vector3.up*.24f,want+Vector3.up*.72f,.225f,~0,QueryTriggerInteraction.Ignore).Where(c=>c!=control).Select(c=>c.name+"@"+c.transform.position.ToString("F2"));
                                    return $"corte en tramo {seg}, {i}/{steps}, pies {pos:F2}, destino {want:F2}, contacto {string.Join("/",obstacle)} / cerca {string.Join(" ",around)}";
                                }
                            }
                        }
                        if(!control.isGrounded)return "sin apoyo al llegar a "+runner.transform.position.ToString("F2");
                        passed++;return "sí";
                    }
                    var forward=Pass(line.points);var reverse=Pass(line.points.Reverse().ToArray());
                    report.AppendLine($"{line.name}: ida {forward}; vuelta {reverse}.");
                    if(forward=="sí" && reverse=="sí")
                    {
                        float length=0;
                        for(int i=1;i<line.points.Length;i++)length+=Vector3.Distance(line.points[i-1],line.points[i]);
                        walked.Add((line.points.First(),line.points.Last(),length));
                    }
                }
            }
            finally{UnityEngine.Object.DestroyImmediate(runner);cat.enabled=enabled;Physics.SyncTransforms();}
            report.Append($"Recorridos directos con CharacterController: {passed}/{attempts}");
            return report.ToString();
        }

        static string Measure(string path,Vector3 spawn,List<(Vector3 a,Vector3 b,float length)> walked)
        {
            var cells=new List<Node>[CountX,CountZ];var all=new List<Node>();var hits=new RaycastHit[32];
            for(int z=0;z<CountZ;z++)for(int x=0;x<CountX;x++)
            {
                var point=Origin+new Vector3((x+.5f)*Cell,12,(z+.5f)*Cell);
                int count=Physics.RaycastNonAlloc(point,Vector3.down,hits,17f,~0,QueryTriggerInteraction.Ignore);
                for(int i=0;i<count;i++)
                {
                    var h=hits[i];var p=h.point;
                    if(!(h.collider is MeshCollider) || h.normal.y<.705f || p.y<-.15f)continue;
                    if(Physics.CheckCapsule(p+Vector3.up*(Radius+Step+.01f),p+Vector3.up*(Height-Radius),Radius,~0,QueryTriggerInteraction.Ignore))continue;
                    var column=cells[x,z]??(cells[x,z]=new List<Node>(2));
                    if(column.Any(n=>Mathf.Abs(n.position.y-p.y)<.04f))continue;
                    var entry=new Node{position=p,x=x,z=z};all.Add(entry);column.Add(entry);
                }
            }
            if(all.Count==0)throw new InvalidOperationException("No se encontró suelo");
            var entryPoint=all.OrderBy(n=>(n.position-spawn).sqrMagnitude).First();
            // La celda de 22 cm no siempre cabe en el giro de un pasillo de 48 cm.
            // Unir los extremos sólo cuando la cápsula real completó todo el recorrido
            // de ida y de vuelta. Los dos extremos aún deben pisar la malla de suelo.
            var corridors=new Dictionary<Node,List<(Node end,float length)>>();
            Node Snap(Vector3 p)=>all.Where(n=>Mathf.Abs(n.position.y-p.y)<.15f && (n.position-p).sqrMagnitude<.23f*.23f)
                .OrderBy(n=>(n.position-p).sqrMagnitude).FirstOrDefault();
            foreach(var edge in walked)
            {
                var a=Snap(edge.a);var b=Snap(edge.b);if(a==null || b==null)continue;
                if(!corridors.ContainsKey(a))corridors[a]=new List<(Node,float)>();
                if(!corridors.ContainsKey(b))corridors[b]=new List<(Node,float)>();
                corridors[a].Add((b,edge.length));corridors[b].Add((a,edge.length));
            }
            var queue=new Queue<Node>();entryPoint.distance=0;queue.Enqueue(entryPoint);
            var directions=new[]{new Vector2Int(-1,0),new Vector2Int(1,0),new Vector2Int(0,-1),new Vector2Int(0,1)};
            while(queue.Count>0)
            {
                var from=queue.Dequeue();
                if(corridors.TryGetValue(from,out var links))
                    foreach(var link in links)if(link.end.distance<0)
                    {link.end.distance=from.distance+link.length;queue.Enqueue(link.end);}
                foreach(var d in directions)
                {
                    int x=from.x+d.x,z=from.z+d.y;if(x<0||z<0||x>=CountX||z>=CountZ||cells[x,z]==null)continue;
                    foreach(var next in cells[x,z])
                    {
                        if(next.distance>=0 || Mathf.Abs(next.position.y-from.position.y)>.27f)continue;
                        var travel=next.position-from.position;
                        if(Physics.CapsuleCast(from.position+Vector3.up*(Radius+Step+.012f),
                            from.position+Vector3.up*(Height-Radius),Radius,travel.normalized,travel.magnitude,~0,QueryTriggerInteraction.Ignore))continue;
                        next.distance=from.distance+travel.magnitude;queue.Enqueue(next);
                    }
                }
            }
            var report=new StringBuilder("Subbosque. Recorrido físico desde el pozo\n");
            int reached=0;
            var marks=new List<(int x,int z,bool ok)>();
            foreach(var goal in Goals)
            {
                var p=SandboxBuilder.SubPixel(goal.px,goal.py,goal.level);
                var target=all.Where(n=>Mathf.Abs(n.position.y-p.y)<.25f && (n.position-p).sqrMagnitude<.85f*.85f && n.distance>=0)
                    .OrderBy(n=>(n.position-p).sqrMagnitude).FirstOrDefault();
                if(target!=null)reached++;
                else
                {
                    var closest=all.Where(n=>n.distance>=0).OrderBy(n=>(n.position-p).sqrMagnitude).FirstOrDefault();
                    if(closest!=null)report.AppendLine($"  {goal.name}: el suelo accesible más cercano queda a {Vector3.Distance(closest.position,p):0.00} m en {closest.position:F2}.");
                }
                report.AppendLine(goal.name+" — "+(target==null?"sin recorrido":target.distance.ToString("0.0")+" m"));
                marks.Add((Mathf.FloorToInt((p.x-Origin.x)/Cell),Mathf.FloorToInt((p.z-Origin.z)/Cell),target!=null));
            }
            // A dos celdas, la cápsula ya tiene espacio suficiente para caer de verdad.
            // En las calles superpuestas bajar a otra ruta alcanzable es recuperable.
            var falls=new List<Node>();
            foreach(var from in all)
            {
                if(from.distance<0)continue;
                foreach(var d in directions)
                {
                    int x=from.x+d.x,z=from.z+d.y;if(x<0||z<0||x>=CountX||z>=CountZ)continue;
                    var landing=cells[x,z];
                    if(landing!=null && landing.Any(n=>n.distance>=0 && n.position.y<=from.position.y+.27f))continue;
                    Vector3 way=new Vector3(d.x,0,d.y);
                    int xx=x+d.x,zz=z+d.y;
                    if(xx<0||zz<0||xx>=CountX||zz>=CountZ)continue;
                    var ahead=cells[xx,zz];
                    if(ahead!=null && ahead.Any(n=>n.distance>=0 && n.position.y<=from.position.y+.27f))continue;
                    if(Physics.CapsuleCast(from.position+Vector3.up*(Radius+Step+.012f),
                        from.position+Vector3.up*(Height-Radius),Radius,way,Cell*2.3f,~0,QueryTriggerInteraction.Ignore))continue;
                    // Una esquina bajo una cornisa puede ser suelo aunque allí no quepa
                    // una cápsula erguida: comprueba el destino con el rayo físico.
                    var end=from.position+way*Cell*2f;
                    if(Physics.RaycastAll(end+Vector3.up*.12f,Vector3.down,1.35f,~0,QueryTriggerInteraction.Ignore)
                        .Any(hit=>hit.collider is MeshCollider && hit.normal.y>.705f))continue;
                    falls.Add(from);
                    break;
                }
            }
            report.AppendLine("Celdas con salida al vacío: "+falls.Count);
            if(falls.Count>0)report.AppendLine("Ejemplos: "+string.Join(", ",falls.Where((n,i)=>i%Mathf.Max(1,falls.Count/8)==0).Take(8).Select(n=>n.position.ToString("F2"))));
            var gate=GameObject.Find("Porton_De_Raices");
            if(gate)
            {
                Vector3 front=gate.transform.forward;int blocked=0;
                foreach(float side in new[]{-.68f,0f,.68f})
                {
                    var point=gate.transform.position-front*1.15f+gate.transform.right*side;
                    var door=Physics.CapsuleCastAll(point+Vector3.up*(Radius+Step+.01f),point+Vector3.up*(Height-Radius),Radius,front,2f,~0,QueryTriggerInteraction.Ignore);
                    if(door.Any(hit=>hit.transform==gate.transform || hit.transform.IsChildOf(gate.transform)))blocked++;
                }
                var behind=gate.transform.position+front*1.35f;
                bool bypass=all.Any(n=>n.distance>=0 && Mathf.Abs(n.position.y-behind.y)<.30f && (n.position-behind).sqrMagnitude<.5f*.5f);
                report.AppendLine($"Portón cerrado: {blocked}/3 recorridos frontales frenados; acceso por detrás: {(bypass?"abierto":"cerrado")}.");
            }
            if(!string.IsNullOrEmpty(path))
            {
                var tex=new Texture2D(CountX,CountZ,TextureFormat.RGB24,false);
                var pixels=Enumerable.Repeat(new Color32(29,24,42,255),CountX*CountZ).ToArray();
                foreach(var n in all)if(n.distance>=0||pixels[n.z*CountX+n.x].r==29)pixels[n.z*CountX+n.x]=n.distance>=0?new Color32(112,(byte)(136+n.position.y*17),157,255):new Color32(130,86,116,255);
                foreach(var f in falls)pixels[f.z*CountX+f.x]=new Color32(255,153,74,255);
                foreach(var m in marks)for(int z=m.z-1;z<=m.z+1;z++)for(int x=m.x-1;x<=m.x+1;x++)
                    if(z>=0&&z<CountZ&&x>=0&&x<CountX)pixels[z*CountX+x]=m.ok?new Color32(251,209,114,255):new Color32(255,79,70,255);
                tex.SetPixels32(pixels);tex.Apply();File.WriteAllBytes(Path.GetFullPath(path),tex.EncodeToPNG());UnityEngine.Object.DestroyImmediate(tex);
            }
            report.Append("Destinos alcanzables "+reached+"/"+Goals.Length);return report.ToString();
        }
    }
}
