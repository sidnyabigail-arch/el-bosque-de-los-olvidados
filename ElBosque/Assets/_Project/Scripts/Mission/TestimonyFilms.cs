using System.Collections;
using System.Collections.Generic;
using System.Linq;
using ElBosque.Combat;
using ElBosque.Core;
using ElBosque.Player;
using UnityEngine;

namespace ElBosque.Mission
{
    internal static class TestimonyFilms
    {
        static void Frame(Cutscene film, Vector3 focus, Vector3 from, float start = 0)
        {
            film.Steps.Add(new CutsceneStep { kind = CutsceneStepKind.Shot, frame = CutsceneFrame.World,
                start = start, lookAt = focus, from = from, fieldOfView = 43, blend = .35f, stillWhenReduced = true });
        }

        static void Line(Cutscene film, float start, float duration, string speaker, string text)
        {
            film.Steps.Add(new CutsceneStep {kind = CutsceneStepKind.Line, start = start, seconds = duration,
                speaker = speaker, text = text});
        }

        static void Play(Cutscene film, float end, GameObject props)
        {
            film.Steps.Add(new CutsceneStep {kind = CutsceneStepKind.ReturnToGame, start = end, seconds = .5f});
            film.Finished.AddListener(() => Object.Destroy(props));
            film.Play();
        }

        public static void Reader(GameObject owner, CatMotor cat, Transform[] plates, Transform desk)
        {
            if (!desk || plates == null || plates.Length != 3) return;
            foreach (var plate in plates) if (!plate || !plate.GetComponent<MeshFilter>()) return;
            var film = Cutscene.CreateManual(owner, "subbosque/corto_copia_lector", cat);
            var props = new GameObject("Impresiones del lector");
            props.transform.SetParent(owner.transform, false);
            // El acceso al andén viene del mosaico, al suroeste. El tejado oriental tapa los atriles desde el otro lado.
            Vector3 centre = (plates[0].position + plates[1].position + plates[2].position) / 3f;
            Vector3 towards = new Vector3(-.48f, 0, -.88f);
            Vector3 right = Vector3.Cross(Vector3.up, towards);
            Vector3 page = plates[2].position + Vector3.up * .06f;
            Frame(film, centre, centre + Vector3.up * 1.67f + towards * 3.05f);
            Line(film, .15f, 3.25f, "Gato", "Memoria, Cambio y Despedida. El lector conserva los tres testimonios.");
            Frame(film, page, page + Vector3.up * 1.2f + towards * 1.1f, 3.55f);
            var ink = new Material(plates[2].GetComponent<MeshRenderer>().sharedMaterial);
            ink.SetColor("_BaseColor", new Color(.13f, .065f, .035f));
            film.Finished.AddListener(() => Object.Destroy(ink));
            for (int i = 0; i < plates.Length; i++)
            {
                var print = new GameObject("Copia de " + plates[i].name);
                print.transform.SetParent(props.transform, false);
                print.transform.SetPositionAndRotation(page + right * ((i - 1) * .28f), plates[i].rotation);
                print.transform.localScale = plates[i].lossyScale * .68f;
                print.AddComponent<MeshFilter>().sharedMesh = plates[i].GetComponent<MeshFilter>().sharedMesh;
                print.AddComponent<MeshRenderer>().sharedMaterials = plates[i].GetComponent<MeshRenderer>().sharedMaterials;
                DrawImpression(print, i, ink);
                print.SetActive(false);
                film.Steps.Add(new CutsceneStep {kind = CutsceneStepKind.Piece, start = 3.55f + i * .32f,
                    target = print.transform, pieceAction = CutscenePieceAction.Show});
            }
            Line(film, 3.65f, 4.25f, "Gato", "Llevaré esta copia a Valdara. Ahora les toca decidir a quienes sostienen las anclas.");
            Play(film, 8.15f, props);
        }

        static void DrawImpression(GameObject print, int index, Material ink)
        {
            var surface = print.GetComponent<MeshRenderer>().bounds;
            var stroke = new GameObject("Impronta");
            stroke.transform.SetParent(print.transform, false);
            var line = stroke.AddComponent<LineRenderer>();
            line.sharedMaterial = ink;
            line.useWorldSpace = true;
            line.widthMultiplier = .013f;
            line.numCapVertices = 3;
            line.numCornerVertices = 3;
            line.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
            line.positionCount = 36;
            Vector3 origin = surface.center;
            origin.y = surface.max.y + .009f;
            float radius = Mathf.Min(surface.extents.x, surface.extents.z) * .68f;
            for (int point = 0; point < line.positionCount; point++)
            {
                float u = point / (float)(line.positionCount - 1);
                float x = 2 * u - 1;
                float z = .45f * Mathf.Sin(u * 2 * Mathf.PI);
                if (index == 1)
                {
                    x = u * Mathf.Cos(u * 3.5f * Mathf.PI);
                    z = u * Mathf.Sin(u * 3.5f * Mathf.PI);
                }
                if (index == 2) z = 1.3f * Mathf.Abs(Mathf.Sin(u * 2 * Mathf.PI)) - .55f;
                line.SetPosition(point, origin + new Vector3(x, 0, z) * radius);
            }
        }

        public static Cutscene Pact(GameObject owner, CatMotor cat, EnsayoConservador defence, GameObject[] seals)
        {
            if (!defence || seals == null || seals.Length != 3 || !seals[1]) return null;
            var figure = defence.transform.Find("El Conservador/Figura");
            var shader = Resources.Load<Shader>("DespedidaConservador");
            if (!figure || !shader || !figure.GetComponentInChildren<SkinnedMeshRenderer>(true)) return null;
            var film = Cutscene.CreateManual(owner, "corazon/corto_retorno_al_arbol", cat);
            var props = new GameObject("Última forma del Conservador");
            props.transform.SetParent(owner.transform, false);
            var materials = new List<Material>();
            var poses = new List<Mesh>();
            Bounds bounds = default;
            foreach (var skin in figure.GetComponentsInChildren<SkinnedMeshRenderer>(true))
            {
                if (!skin.sharedMesh) continue;
                var pose = new Mesh();
                skin.BakeMesh(pose);
                poses.Add(pose);
                var piece = new GameObject(skin.name);
                piece.transform.SetParent(props.transform);
                piece.transform.SetPositionAndRotation(skin.transform.position, skin.transform.rotation);
                piece.transform.localScale = skin.transform.lossyScale;
                piece.AddComponent<MeshFilter>().sharedMesh = pose;
                var drawable = piece.AddComponent<MeshRenderer>();
                var paint = new Material[skin.sharedMaterials.Length];
                for (int i = 0; i < paint.Length; i++)
                {
                    var surface = new Material(shader);
                    var original = skin.sharedMaterials[i];
                    if (original)
                        surface.mainTexture = original.HasProperty("_BaseMap") ? original.GetTexture("_BaseMap") : original.mainTexture;
                    paint[i] = surface;
                    materials.Add(surface);
                }
                drawable.sharedMaterials = paint;
                if (poses.Count == 1) bounds = drawable.bounds; else bounds.Encapsulate(drawable.bounds);
            }
            var seal = seals[1].transform.position;
            var front = Vector3.ProjectOnPlane(seal - bounds.center, Vector3.up).normalized;
            if (front.sqrMagnitude < .1f) front = Vector3.back;
            var side = Vector3.Cross(Vector3.up, front);
            Frame(film, seal + Vector3.up * .15f, seal + front * .8f + side * 2.05f + Vector3.up * 2.15f);
            Line(film, .2f, 3.6f, "Nara", "Los tres testimonios han cruzado el sello. El árbol vuelve a escuchar las anclas.");
            Frame(film, bounds.center, bounds.center + (front + side * .23f).normalized * Mathf.Max(3, bounds.size.y * 1.6f) + Vector3.up * .35f, 4f);
            Line(film, 4.2f, 3.8f, "Nara", "Su fuerza vuelve al árbol.");
            var actor=owner.transform.Find("Nara en la zona segura/Nara");
            var hand=actor?actor.GetComponentsInChildren<Transform>(true).FirstOrDefault(t=>t.name=="LeftHand"):null;
            if(hand)
            {
                Vector3 focus=hand.position+Vector3.up*.22f;
                Frame(film,focus,focus+actor.forward*1.35f-actor.right*1.07f+Vector3.up*.72f,8.25f);
                Line(film,8.45f,3.1f,"Nara","Guardaré sus órdenes para que quede constancia de lo que hizo.");
                film.StartCoroutine(CollectOrders(film,actor,hand,props.transform));
                film.Finished.AddListener(()=>actor.parent.gameObject.SetActive(false));
            }
            film.Finished.AddListener(() => {
                foreach (var material in materials) Object.Destroy(material);
                foreach (var pose in poses) Object.Destroy(pose);
            });
            film.StartCoroutine(Dissolve(film, materials, bounds, seals));
            Play(film, hand ? 11.85f : 8.85f, props);
            return film;
        }

        static IEnumerator CollectOrders(Cutscene film,Transform actor,Transform hand,Transform props)
        {
            while(!film.IsPlaying && !film.HasPlayed)yield return null;
            while(film.IsPlaying && film.CurrentTime<8.15f)yield return null;
            if(!film.IsPlaying)yield break;
            actor.parent.gameObject.SetActive(true);
            var controls=actor.GetComponentsInChildren<Behaviour>().Where(b=>b is Animator || b.GetType().Name=="NpcAnimator").Where(b=>b.enabled).ToArray();
            foreach(var control in controls)control.enabled=false;
            Quaternion standing=actor.rotation;
            Quaternion leaning=Quaternion.AngleAxis(23f,actor.right)*standing;
            actor.rotation=leaning;
            Vector3 rest=hand.position-actor.right*.12f+actor.forward*.05f;
            var book=new GameObject("Registro de las órdenes del Conservador");
            book.transform.SetParent(props,false);
            book.transform.SetPositionAndRotation(rest,Quaternion.AngleAxis(11f,actor.right)*standing);
            book.transform.localScale=Vector3.one*.74f;
            book.AddComponent<MeshFilter>().sharedMesh=Resources.Load<Mesh>("LibroDeVela/Encuadernacion");
            var paper=new Material(Resources.Load<Material>("LibroDeVela/TintaSobrePergamino"));
            paper.SetTexture("_BaseMap",Texture2D.whiteTexture);
            if(paper.HasProperty("_MainTex"))paper.SetTexture("_MainTex",Texture2D.whiteTexture);
            paper.SetColor("_BaseColor",new Color(.84f,.72f,.53f));
            book.AddComponent<MeshRenderer>().sharedMaterial=paper;
            BuildLectern(props,rest,standing,actor.position.y,paper);
            var page=new GameObject("Órdenes archivadas").AddComponent<TextMesh>();
            page.transform.SetParent(book.transform,false);
            page.transform.localPosition=new Vector3(0,.071f,0);
            page.transform.localRotation=Quaternion.Euler(90,180,0);
            page.anchor=TextAnchor.MiddleCenter;page.alignment=TextAlignment.Center;
            page.fontSize=56;page.characterSize=.022f;page.color=new Color(.13f,.075f,.035f);
            page.text="REGISTRO DE ÓRDENES\nCIERRE DE RUTAS\nRETENCIÓN DE ANCLAS";
            Bounds inkBounds=page.GetComponent<MeshRenderer>().localBounds;
            float fit=Mathf.Min(.49f/Mathf.Max(.001f,inkBounds.size.x),.29f/Mathf.Max(.001f,inkBounds.size.y));
            page.transform.localScale=Vector3.one*fit;
            actor.rotation=standing;
            film.Finished.AddListener(()=>{
                actor.rotation=standing;
                foreach(var control in controls)if(control)control.enabled=true;
                Object.Destroy(paper);
            });
            while(film.IsPlaying)
            {
                float t=film.CurrentTime;
                bool still=Vfx.Vfx.ReducedMotion;
                float bend=still?(t<9.6f?1f:0f):Mathf.SmoothStep(0,1,Mathf.InverseLerp(8.45f,9.25f,t))*
                    (1f-Mathf.SmoothStep(0,1,Mathf.InverseLerp(9.5f,10.5f,t)));
                actor.rotation=Quaternion.Slerp(standing,leaning,bend);
                if(t>=9.5f)
                {
                    float lifted=still?1f:Mathf.SmoothStep(0,1,Mathf.InverseLerp(9.5f,10.5f,t));
                    book.transform.rotation=Quaternion.AngleAxis(Mathf.Lerp(11f,22f,lifted),standing*Vector3.right)*standing;
                    book.transform.position=hand.position+book.transform.rotation*new Vector3(-.12f,0,.05f);
                }
                yield return null;
            }
        }

        static void BuildLectern(Transform props,Vector3 rest,Quaternion facing,float ground,Material fallback)
        {
            var stand=new GameObject("Atril del registro").transform;
            stand.SetParent(props,false);stand.SetPositionAndRotation(rest,facing);
            var paints=Resources.FindObjectsOfTypeAll<Material>();
            Material wood=paints.FirstOrDefault(m=>m.name=="Corazon madera")??fallback;
            Material board=paints.FirstOrDefault(m=>m.name=="Corazon madera gastada")??wood;
            Material bronze=paints.FirstOrDefault(m=>m.name=="Corazon bronce")??wood;
            Transform Timber(Transform parent,string name,Vector3 local,Vector3 size,Material paint,float roll=0f)
            {
                var piece=GameObject.CreatePrimitive(PrimitiveType.Cube);
                piece.name=name;piece.GetComponent<Collider>().enabled=false;
                piece.transform.SetParent(parent,false);piece.transform.localPosition=local;
                piece.transform.localScale=size;piece.transform.localRotation=Quaternion.Euler(0,0,roll);
                piece.GetComponent<MeshRenderer>().sharedMaterial=paint;
                return piece.transform;
            }
            float h=Mathf.Max(.15f,rest.y-ground);
            var slope=new GameObject("Tabla inclinada").transform;
            slope.SetParent(stand,false);slope.localRotation=Quaternion.Euler(11f,0,0);
            for(int i=-1;i<=1;i++)
                Timber(slope,"Tabla del pupitre",new Vector3(i*.148f,-.018f,0),new Vector3(.146f,.032f,.34f),board);
            Timber(slope,"Tope del lomo",new Vector3(0,.006f,.16f),new Vector3(.446f,.027f,.021f),wood);
            foreach(float sign in new[]{-1f,1f})
            {
                float x=sign*.13f;
                Timber(stand,"Patín del pie",new Vector3(x,-h+.022f,0),new Vector3(.065f,.044f,.29f),wood);
                Timber(stand,"Montante",new Vector3(x,-h*.5f-.014f,0),new Vector3(.047f,h-.048f,.08f),wood);
                Timber(stand,"Herraje",new Vector3(x,-.065f,0),new Vector3(.053f,.019f,.085f),bronze);
            }
            Timber(stand,"Travesaño inferior",new Vector3(0,-h*.78f,0),new Vector3(.29f,.045f,.045f),board);
            Timber(stand,"Larguero del pupitre",new Vector3(0,-.062f,0),new Vector3(.36f,.05f,.07f),wood);
        }

        static IEnumerator Dissolve(Cutscene film, List<Material> materials, Bounds bounds, GameObject[] seals)
        {
            while (!film.HasPlayed && !film.IsPlaying) yield return null;
            int next = 0;
            while (film.IsPlaying)
            {
                float t = Mathf.InverseLerp(5.35f, 8.15f, film.CurrentTime);
                foreach (var material in materials)
                    material.SetFloat("_CutHeight", Mathf.Lerp(bounds.min.y - .3f, bounds.max.y + .3f, t));
                if (next < seals.Length && film.CurrentTime >= .75f + .75f * next)
                {
                    if (seals[next]) Vfx.Vfx.Play(Vfx.VfxKey.PulsoResonancia, seals[next].transform.position, Vector3.forward, .34f);
                    next++;
                }
                yield return null;
            }
        }
    }
}
