using ElBosque.Audio;
using ElBosque.Core;
using ElBosque.Interaction;
using ElBosque.UI;
using UnityEngine;

namespace ElBosque.Mission
{
    // El mando mueve la válvula y el émbolo mientras el gato sujeta la máquina.
    public sealed class FloodedGardenPump : MonoBehaviour
    {
        internal const string FilmId="sumergida.corto.agua_del_huerto";
        FloodedVillage village;
        Transform piston, lever, guest;
        Transform[] garden, drain;
        Transform[] gardenFoam, drainFoam;
        Material streamMaterial, foamMaterial;
        Vector3[] gardenPath, drainPath;
        float stroke, discharge;
        bool toGarden, primed, flowingWest;
        internal bool Primed => primed;
        internal bool ToGarden => toGarden;
        internal bool Draining => !flowingWest && discharge>0f;

        internal void Install(FloodedVillage owner)
        {
            village=owner;
            var body=transform.Find("Bomba_Con_Embolo").GetComponent<MeshRenderer>();
            var metal=System.Array.Find(body.sharedMaterials,m=>m && m.name.ToLowerInvariant().Contains("bronce")) ?? body.sharedMaterial;
            piston=Rod("Vástago móvil",new Vector3(-.19f,.99f,.09f),.055f,.17f,metal);
            lever=new GameObject("Selector de salida").transform;
            lever.SetParent(transform,false);
            lever.localPosition=new Vector3(.405f,.22f,.045f);
            var arm=Rod("Maneta de distribución",Vector3.zero,.068f,.32f,metal);
            arm.SetParent(lever,false);
            arm.localPosition=Vector3.right*.16f;
            arm.localRotation=Quaternion.Euler(0,0,90);
            guest=village.transform.Find("Habitante del refugio");
            if(guest && guest.GetComponentInChildren<Animator>() is Animator worker)
                worker.transform.rotation=Quaternion.LookRotation(Vector3.ProjectOnPlane(transform.position-guest.position,Vector3.up));
            // Un ramal sale de la cuba por encima de las hojas y cae sobre el surco.
            Rod("Montante de riego",new Vector3(.405f,.49f,.045f),.095f,.50f,metal);
            var nozzle=Rod("Caño sobre las hileras",new Vector3(.405f,.73f,.185f),.095f,.28f,metal);
            nozzle.localRotation=Quaternion.Euler(90,0,0);
            gardenPath=new[]{new Vector3(.405f,.73f,.325f),
                new Vector3(.38f,.72f,.44f),new Vector3(.29f,.60f,.56f),new Vector3(.20f,.42f,.65f),
                new Vector3(-.47f,.39f,.72f),new Vector3(-1.09f,.34f,.76f),new Vector3(-1.13f,.21f,.77f)};
            drainPath=new[]{new Vector3(.405f,.13f,.045f),
                new Vector3(.55f,.15f,-.18f),new Vector3(.77f,.14f,-.32f),new Vector3(.93f,.12f,-.54f)};
            var trough=new GameObject("Canaleta del bancal").transform;
            trough.SetParent(transform,false);
            var start=new Vector3(.20f,.35f,.65f);
            var end=new Vector3(-1.09f,.27f,.76f);
            trough.localPosition=(start+end)*.5f;
            trough.localRotation=Quaternion.LookRotation(end-start);
            var timber=body.sharedMaterial;
            for(int side=-1;side<=1;side++)
            {
                var plank=GameObject.CreatePrimitive(PrimitiveType.Cube);
                var col=plank.GetComponent<Collider>();col.enabled=false;Destroy(col);
                plank.transform.SetParent(trough,false);
                plank.transform.localPosition=new Vector3(side*.111f,side==0?0f:.042f,0f);
                plank.transform.localScale=new Vector3(side==0?.24f:.025f,side==0?.035f:.11f,(end-start).magnitude);
                plank.GetComponent<Renderer>().sharedMaterial=timber;
            }
            streamMaterial=Water("Caudal turquesa",new Color(.08f,.80f,.94f));
            foamMaterial=Water("Espuma de descarga",new Color(.76f,.97f,1f));
            garden=Channel("Caudal de riego",gardenPath,true);
            drain=Channel("Caudal de purga",drainPath,false);
            gardenFoam=Foam(gardenPath[gardenPath.Length-1]);
            drainFoam=Foam(drainPath[drainPath.Length-1]);
            toGarden=FloodedVillage.H(FloodedVillage.Pump);
            Pose();
            Fill(garden,gardenPath,toGarden?1f:0f,true);
            Splash(gardenFoam,toGarden,0f);
        }

        Transform Rod(string label,Vector3 at,float diameter,float length,Material material)
        {
            var rod=GameObject.CreatePrimitive(PrimitiveType.Cylinder);
            rod.name=label;
            var collision=rod.GetComponent<Collider>();
            collision.enabled=false;
            Destroy(collision);
            rod.transform.SetParent(transform,false);
            rod.transform.localPosition=at;
            rod.transform.localScale=new Vector3(diameter,length*.5f,diameter);
            rod.GetComponent<Renderer>().sharedMaterial=material;
            return rod.transform;
        }

        Material Water(string label,Color color)
        {
            // Estanque también implementa agua que cae. Usar su variante de chorro
            // sobre mallas con normales reales evita que el cauce parezca madera.
            var material=new Material(village.WaterMaterial){name=label};
            material.SetFloat("_Fall",1f);
            material.SetFloat("_LightAmount",.12f);
            material.SetFloat("_Sparkle",0f);
            material.SetFloat("_Speed",GameSettings.ReducedMotion?0f:.5f);
            material.SetColor("_BaseColor",color);
            material.SetColor("_DeepColor",color*.85f);
            material.SetColor("_FoamColor",Color.Lerp(color,Color.white,.33f));
            material.SetColor("_RippleColor",color);
            return material;
        }

        Transform WaterPiece(string label,PrimitiveType shape,Material material)
        {
            var go=GameObject.CreatePrimitive(shape);
            go.name=label;
            go.transform.SetParent(transform,false);
            var collider=go.GetComponent<Collider>();
            collider.enabled=false;
            Destroy(collider);
            var surface=go.GetComponent<MeshRenderer>();
            surface.sharedMaterial=material;
            surface.shadowCastingMode=UnityEngine.Rendering.ShadowCastingMode.Off;
            go.SetActive(false);
            return go.transform;
        }

        Transform[] Channel(string label,Vector3[] path,bool irrigating)
        {
            var parts=new Transform[path.Length-1];
            for(int i=0;i<parts.Length;i++)
            {
                bool surface=irrigating && (i==3 || i==4);
                parts[i]=WaterPiece(label,surface?PrimitiveType.Cube:PrimitiveType.Cylinder,streamMaterial);
            }
            return parts;
        }

        Transform[] Foam(Vector3 end)
        {
            var drops=new Transform[3];
            for(int i=0;i<drops.Length;i++)
            {
                drops[i]=WaterPiece("Espuma al pie del chorro",PrimitiveType.Sphere,foamMaterial);
                float angle=i*2.4f;
                drops[i].localPosition=end+new Vector3(Mathf.Cos(angle)*.065f,.02f,Mathf.Sin(angle)*.06f);
            }
            return drops;
        }

        static void Splash(Transform[] drops,bool wet,float time)
        {
            for(int i=0;i<drops.Length;i++)
            {
                drops[i].gameObject.SetActive(wet);
                if(!wet)continue;
                float ripple=GameSettings.ReducedMotion?.5f:.5f+.5f*Mathf.Sin(time*4f+i*2f);
                drops[i].localScale=new Vector3(.09f,.035f+.045f*ripple,.075f);
            }
        }

        void OnDestroy()
        {
            if(streamMaterial) Destroy(streamMaterial);
            if(foamMaterial) Destroy(foamMaterial);
        }

        internal void Grip()
        {
            Messages.Show("Mantén el agarre. Izquierda lleva el agua al huerto; derecha, a la purga. Sube el émbolo y bájalo para bombear.");
        }

        internal bool Drive(Interactor player,float dt)
        {
            var move=player.Input.Move;
            if(Mathf.Abs(move.x)>.5f && Mathf.Abs(move.x)>Mathf.Abs(move.y))
            {
                bool west=move.x<0;
                if(west!=toGarden)
                {
                    toGarden=west;
                    GameAudio.PlayAt(SoundKeys.DialClick,lever.position);
                    Messages.Show(west?"Válvula hacia las hileras del huerto.":"Válvula hacia el desagüe de la orilla.");
                }
            }
            else if(Mathf.Abs(move.y)>.35f)
                stroke=Mathf.Clamp01(stroke+move.y*dt*2.35f);
            Pose();
            if(!primed && stroke>=.98f)
            {
                primed=true;
                GameAudio.PlayAt(SoundKeys.DialClick,piston.position);
                Messages.Show("El cilindro está lleno. Baja el émbolo para descargar.");
            }
            if(!primed || stroke>.02f) return true;
            primed=false;
            flowingWest=toGarden;
            discharge=1.5f;
            Fill(garden,gardenPath,0f,true);
            Fill(drain,drainPath,0f,false);
            Splash(drainFoam,false,0f);
            GameAudio.PlayAt(SoundKeys.DialWater,lever.position);
            if(!toGarden)
            {
                Messages.Show("El agua se pierde por la purga. Gira la maneta hacia el huerto y vuelve a bombear.");
                return true;
            }
            village.Mark(FloodedVillage.Pump,"El agua llega a las hileras. Vuelve con la nutria.");
            var film=Cutscene.CreateManual(gameObject,FilmId,player.Motor);
            film.Steps.Add(new CutsceneStep {kind=CutsceneStepKind.Shot,frame=CutsceneFrame.Follow,target=transform,
                from=new Vector3(1.49f,3.05f,-1.05f),lookAt=new Vector3(-.26f,.43f,.35f),fieldOfView=41,blend=.18f,stillWhenReduced=true});

            if(guest) film.Steps.Add(new CutsceneStep {kind=CutsceneStepKind.Shot,start=1.45f,frame=CutsceneFrame.Follow,target=guest,
                from=new Vector3(.85f,1.3f,-2.1f),lookAt=Vector3.up*.77f,fieldOfView=45,blend=.35f,stillWhenReduced=true});
            film.Steps.Add(new CutsceneStep {kind=CutsceneStepKind.Line,start=.4f,seconds=2.6f,speaker="Habitante",text="¡Ha llegado al último surco! Ya podemos volver a regar."});
            film.Steps.Add(new CutsceneStep {kind=CutsceneStepKind.ReturnToGame,start=3.1f,seconds=.45f});
            film.Play();
            return false;
        }

        void Pose()
        {
            float length=.17f+.28f*stroke;
            piston.localPosition=new Vector3(-.19f,.915f+length*.5f,.09f);
            piston.localScale=new Vector3(.055f,length*.5f,.055f);
            lever.localRotation=Quaternion.Euler(0,toGarden?180f:0f,0);
        }

        static void Fill(Transform[] parts,Vector3[] path,float fraction,bool irrigating)
        {
            float head=Mathf.Clamp01(fraction)*parts.Length;
            for(int i=0;i<parts.Length;i++)
            {
                float amount=Mathf.Clamp01(head-i);
                var part=parts[i];
                part.gameObject.SetActive(amount>.001f);
                if(amount<=.001f)continue;
                Vector3 span=(path[i+1]-path[i])*amount;
                part.localPosition=path[i]+span*.5f;
                if(irrigating && (i==3 || i==4))
                {
                    part.localRotation=Quaternion.LookRotation(span);
                    part.localScale=new Vector3(.19f,.035f,span.magnitude+.005f);
                }
                else
                {
                    part.localRotation=Quaternion.FromToRotation(Vector3.up,span.normalized);
                    part.localScale=new Vector3(.085f,span.magnitude*.5f+.006f,.085f);
                }
            }
        }

        void Update()
        {
            if(discharge<=0f)return;
            discharge=Mathf.Max(0,discharge-Time.deltaTime);
            float progress=(1.5f-discharge)/.64f;
            Fill(flowingWest?garden:drain,flowingWest?gardenPath:drainPath,progress,flowingWest);
            Splash(flowingWest?gardenFoam:drainFoam,progress>=1f,1.5f-discharge);
            if(discharge==0f && !flowingWest)
            {
                Fill(drain,drainPath,0f,false);
                Splash(drainFoam,false,0f);
            }
        }
    }
}
