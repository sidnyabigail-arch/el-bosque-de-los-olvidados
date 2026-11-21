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
            ("Escalera interior del pozo",145,790,1.18f),("Mercado",589,816,0),("Pilón",853,790,0),
            ("Mosaico de la calle media",924,459,1.4f),("Refugio oriental",1040,328,1.4f),
            ("Lector de los tres testimonios",1345,558,2.4f),("Casa de la fotografía",310,384,1.4f),
            ("Calle de las copias",434,494,.55f),("Archivo histórico",629,221,2.7f),
            ("Escalera del taller",742,173,3.6f),("Portón del núcleo",1375,173,3.6f)
        };
        public static string Run(string path)
        {
            if(UnityEngine.SceneManagement.SceneManager.GetActiveScene().name!="Subbosque")throw new InvalidOperationException("Abre la escena Subbosque");
            Physics.SyncTransforms();
            var cat=UnityEngine.Object.FindAnyObjectByType<CharacterController>();
            bool was=cat.enabled;cat.enabled=false;
            try{return Measure(path,cat.transform.position);}
            finally{cat.enabled=was;}
        }
        static string Measure(string path,Vector3 spawn)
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
            var queue=new Queue<Node>();entryPoint.distance=0;queue.Enqueue(entryPoint);
            var directions=new[]{new Vector2Int(-1,0),new Vector2Int(1,0),new Vector2Int(0,-1),new Vector2Int(0,1)};
            while(queue.Count>0)
            {
                var from=queue.Dequeue();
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
