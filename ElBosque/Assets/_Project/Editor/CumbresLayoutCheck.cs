using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Text;
using UnityEditor;
using UnityEngine;
using UnityEngine.SceneManagement;
using Object = UnityEngine.Object;

namespace ElBosque.EditorTools
{
    public static class CumbresLayoutCheck
    {
        static void EnEdicion()
        {
            if (SceneManager.GetActiveScene().path != SandboxBuilder.CumbresEscena || EditorApplication.isPlayingOrWillChangePlaymode)
                throw new InvalidOperationException("Abre CumbresEco en edición antes de comprobar su recorrido.");
        }

        public static string Run()
        {
            EnEdicion();
            var plano=SandboxBuilder.CumbresLeerPlano();
            var cat=Object.FindAnyObjectByType<CharacterController>();
            if (!cat || !cat.enabled) throw new InvalidOperationException("Falta el controlador activo del gato.");
            var mundo=GameObject.Find("Mundo").transform;
            bool final=mundo.Find("Estado con piezas")!=null;
            var reporte=new StringBuilder("Cumbres del Eco · ");
            reporte.AppendLine(final ? "piezas integradas" : "escena base, antes de los modelos");
            var err=new List<string>();
            var temporal=new GameObject("Prueba temporal de la marcha en Cumbres"){hideFlags=HideFlags.HideAndDontSave};
            var guardados=new Dictionary<Collider,bool>();
            bool consultasCaraTrasera=Physics.queriesHitBackfaces;
            try
            {
                cat.enabled=false;
                var control=temporal.AddComponent<CharacterController>();
                control.height=cat.height;control.radius=cat.radius;control.center=cat.center;
                control.stepOffset=cat.stepOffset;control.slopeLimit=cat.slopeLimit;
                control.skinWidth=cat.skinWidth;control.minMoveDistance=cat.minMoveDistance;
                control.enabled=false;
                Physics.queriesHitBackfaces=false;
                Physics.SyncTransforms();
                if(final) Cierres(plano,mundo,guardados,reporte,err,cat);
                foreach(var c in guardados.Keys)c.enabled=false;
                Physics.SyncTransforms();
                var bien=new HashSet<string>();
                int recorridos=0;
                foreach(var ruta in plano.rutas)
                {
                    var puntos=ruta.puntos.Select(p=>p.mundo).ToArray();
                    string ida=Camina(control,puntos), vuelta=Camina(control,puntos.Reverse().ToArray());
                    if(ida==null)recorridos++;else err.Add(ruta.id+" ida: "+ida);
                    if(vuelta==null)recorridos++;else err.Add(ruta.id+" vuelta: "+vuelta);
                    if(ida==null && vuelta==null)bien.Add(ruta.id);
                }
                control.enabled=false;
                int enSuelo=0;
                foreach(var sitio in plano.estaciones)
                {
                    bool apoyo=Physics.RaycastAll(sitio.mundo+Vector3.up*.32f,Vector3.down,.76f,~0,QueryTriggerInteraction.Ignore)
                        .Any(h=>h.normal.y>.70f && Mathf.Abs(h.point.y-sitio.mundo.y)<.24f);
                    if(apoyo)enSuelo++;else err.Add(sitio.id+": sin suelo cerca de "+sitio.mundo.ToString("F2"));
                }
                reporte.AppendLine($"Con CharacterController: {recorridos}/{plano.rutas.Length*2} recorridos directos. Con apoyo: {enSuelo}/{plano.estaciones.Length} estaciones.");
                var estaciones=new HashSet<string>{"inicio"};
                bool cambio;
                do
                {
                    cambio=false;
                    foreach(var e in plano.conexiones)
                    {
                        if(!e.recorrido.Split('+').All(bien.Contains)) continue;
                        if(estaciones.Contains(e.desde))cambio|=estaciones.Add(e.hasta);
                        if(estaciones.Contains(e.hasta))cambio|=estaciones.Add(e.desde);
                    }
                }while(cambio);
                var destinos=plano.conexiones.SelectMany(l=>new[]{l.desde,l.hasta}).Distinct().ToArray();
                reporte.AppendLine($"Destinos conectados por rutas físicamente transitadas con cierres abiertos: {destinos.Count(estaciones.Contains)}/{destinos.Length}.");
                foreach(var faltante in destinos.Where(s=>!estaciones.Contains(s)))err.Add("Desconectado: "+faltante);
                Bordes(plano,mundo,cat,reporte,err);
            }
            finally
            {
                foreach(var e in guardados)if(e.Key)e.Key.enabled=e.Value;
                Physics.queriesHitBackfaces=consultasCaraTrasera;
                Object.DestroyImmediate(temporal);cat.enabled=true;Physics.SyncTransforms();
            }
            reporte.Append(err.Count==0?"Comprobación física correcta.":"Incidencias: "+string.Join("\n",err));
            return reporte.ToString();
        }

        static Vector3 Plano(Vector3 v)=>new Vector3(v.x,0,v.z);
        static string Camina(CharacterController cc,Vector3[] puntos)
        {
            cc.enabled=false;cc.transform.position=puntos[0]+Vector3.up*.045f;
            cc.enabled=true;Physics.SyncTransforms();
            for(int i=0;i<15;i++)cc.Move(Vector3.down*.022f);
            for(int tramo=1;tramo<puntos.Length;tramo++)
            {
                var a=puntos[tramo-1];var b=puntos[tramo];
                int pasos=Mathf.Max(1,Mathf.CeilToInt(Plano(b-a).magnitude/.045f));
                for(int i=1;i<=pasos;i++)
                {
                    var meta=Vector3.Lerp(a,b,(float)i/pasos);
                    for(int tick=0;tick<8;tick++)
                    {
                        var delta=Plano(meta-cc.transform.position);
                        cc.Move(Vector3.ClampMagnitude(delta,.055f)+Vector3.down*.023f);
                        if(Plano(meta-cc.transform.position).sqrMagnitude<.00015f)break;
                    }
                    var pies=cc.transform.position;
                    if(Plano(meta-pies).magnitude>.17f || Mathf.Abs(pies.y-meta.y)>.25f)
                    {
                        var contactos=Physics.OverlapCapsule(pies+Vector3.up*.27f,pies+Vector3.up*.69f,cc.radius+.065f,~0,QueryTriggerInteraction.Ignore)
                            .Where(k=>k!=cc).Select(k=>k.name).Distinct().Take(5);
                        return $"segmento {tramo} a {meta:F2}, pies {pies:F2}, contactos {string.Join(", ",contactos)}";
                    }
                }
            }
            return cc.isGrounded ? null : "sin apoyo al final";
        }

        static void Cierres(CumbresPlano p,Transform mundo,Dictionary<Collider,bool> guardar,StringBuilder reporte,
            List<string> err,CharacterController cat)
        {
            // Esta comprobación de Editor puede montarse en fase base antes de publicar el ensamblado jugable C08.
            var vistas=new Dictionary<string,Collider[]>();
            foreach(var item in mundo.GetComponentsInChildren<MonoBehaviour>(true))
            {
                if(!item || item.GetType().FullName!="ElBosque.Regiones.Cumbres.CumbresBarrera")continue;
                var tipo=item.GetType();var id=(string)tipo.GetProperty("Id").GetValue(item);
                var colliders=tipo.GetProperty("Obstaculos").GetValue(item) as IEnumerable<Collider>;
                if(vistas.ContainsKey(id) || colliders==null)throw new InvalidDataException("Barrera duplicada o sin contrato: "+id);
                vistas.Add(id,colliders.Where(c=>c).Distinct().ToArray());
                foreach(var c in vistas[id])guardar[c]=c.enabled;
            }
            int y=0,intentos=0;
            foreach(var cierre in p.cierres)
            {
                if(!vistas.TryGetValue(cierre.id,out var colliders) || colliders.Length==0)
                {err.Add("Falta la hoja física de "+cierre.id);continue;}
                var arr=p.rutas.Single(r=>r.id==cierre.entrada).puntos;
                var puntos=arr.Select(t=>t.mundo).ToArray();
                int mejor=0;float distancia=float.MaxValue;
                for(int i=1;i<puntos.Length;i++)
                {
                    var ab=Plano(puntos[i]-puntos[i-1]);var ap=Plano(cierre.mundo-puntos[i-1]);
                    float fr=Mathf.Clamp01(Vector3.Dot(ap,ab)/Mathf.Max(.00001f,ab.sqrMagnitude));
                    float d=(ap-ab*fr).sqrMagnitude;
                    if(d<distancia){distancia=d;mejor=i;}
                }
                var eje=Plano(puntos[mejor]-puntos[mejor-1]).normalized;
                var lateral=Vector3.Cross(Vector3.up,eje);
                foreach(float signo in new[]{-.30f,0f,.30f})
                {
                    intentos++;
                    var q=cierre.mundo+lateral*(cierre.anchoLibre*signo)-eje*.91f;
                    bool bloquea=Physics.CapsuleCastAll(q+Vector3.up*(cat.radius+.09f),q+Vector3.up*(cat.height-cat.radius),
                        cat.radius,eje,1.82f,~0,QueryTriggerInteraction.Ignore).Any(h=>colliders.Contains(h.collider));
                    if(bloquea)y++;else err.Add(cierre.id+" no cierra el paso en el carril "+signo);
                }
            }
            reporte.AppendLine($"Bloqueo inicial por las hojas físicas: {y}/{intentos} cruces. Se restituyen todos sus colliders al acabar.");
        }
        static void Bordes(CumbresPlano p,Transform mundo,CharacterController cat,StringBuilder informe,List<string> err)
        {
            // Ensayar el centro de cada tramo de borde modelado desde el lado al que mira su descenso.
            int bien=0,total=0;
            foreach(var col in mundo.GetComponentsInChildren<MeshCollider>())
            {
                if(!col.name.StartsWith("Cumbres_Borde_",StringComparison.Ordinal))continue;
                var m=col.sharedMesh;
                if(!m || m.vertexCount<4) {err.Add("Borde sin superficie: "+col.name);continue;}
                var vert=m.vertices;
                var a=col.transform.TransformPoint(vert[0]);var b=col.transform.TransformPoint(vert[1]);
                var c=col.transform.TransformPoint(vert[2]);
                var largo=Plano(b-a).sqrMagnitude>Plano(c-b).sqrMagnitude ? b-a : c-b;
                var normal=Vector3.Cross(Vector3.up,Plano(largo).normalized);
                var medio=col.bounds.center;
                total++;
                bool acierta=false;
                foreach(int lado in new[]{-1,1})
                {
                    var q=medio+normal*(lado*.47f);
                    var ray=new Ray(q,-normal*lado);
                    if(col.Raycast(ray,out var hit,.97f)){acierta=true;break;}
                }
                if(acierta)bien++;else err.Add("Borde sin cara física transversal: "+col.name);
            }
            informe.AppendLine($"Tramos de borde editables, comprobación transversal: {bien}/{total}.");
        }

        public static string MideRealce()
        {
            EnEdicion();
            string region=Path.GetFullPath(Path.Combine(Application.dataPath,"../../Art/CumbresEco"));
            var png=CumbresReview.Capture(Path.Combine(region,"unity-vista-concepto.png"),1536,1024,true);
            var escena=new Texture2D(2,2);var pintura=new Texture2D(2,2);
            try
            {
                escena.LoadImage(File.ReadAllBytes(png));
                pintura.LoadImage(File.ReadAllBytes(Path.GetFullPath(Path.Combine(Application.dataPath,"../../"+SandboxBuilder.CumbresLeerPlano().pintura))));
                Color32 Media(Texture2D tex,int x,int y)
                {
                    var colores=tex.GetPixels(x-2,tex.height-1-y-2,5,5);
                    float Canal(Func<Color,float> fn)=>colores.Select(fn).OrderBy(c=>c).ElementAt(12);
                    return new Color(Canal(v=>v.r),Canal(v=>v.g),Canal(v=>v.b),1);
                }
                var tabla=new StringBuilder("muestra\tpx\tpy\tobjetivo_sRGB\tUnity_sRGB\n");
                void Muestra(string id,int x,int y)
                {
                    tabla.AppendLine($"{id}\t{x}\t{y}\t{ColorUtility.ToHtmlStringRGB(Media(pintura,x,y))}\t{ColorUtility.ToHtmlStringRGB(Media(escena,x,y))}");
                }
                Muestra("Patio bajo, coronación",478,695);Muestra("Patio bajo, cara en sombra",465,702);
                Muestra("Patio bajo, cara derecha",480,701);Muestra("Campana alta, bronce iluminado",479,149);
                var archivo=Path.Combine(region,"medicion","realce-unity.tsv"); Directory.CreateDirectory(Path.GetDirectoryName(archivo));
                File.WriteAllText(archivo,tabla.ToString());return tabla.ToString();
            }
            finally{Object.DestroyImmediate(escena);Object.DestroyImmediate(pintura);}
        }
    }
}
