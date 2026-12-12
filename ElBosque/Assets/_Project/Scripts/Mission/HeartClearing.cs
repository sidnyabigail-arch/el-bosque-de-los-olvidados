using ElBosque.Audio;
using ElBosque.Combat;
using ElBosque.Core;
using ElBosque.Player;
using ElBosque.UI;
using UnityEngine;

namespace ElBosque.Mission
{
    /// <summary>C12.03: un claro de la subida con una defensa automática. La raíz marca su alcance antes de golpear; un
    /// zarpazo abre el conducto y la campanilla lo apaga. Caer devuelve al borde seguro del claro sin perder el refugio.</summary>
    public sealed class HeartClearing : MonoBehaviour
    {
        [SerializeField] HeartJourney journey;
        [SerializeField] CatMotor cat;
        [SerializeField] SoporteConservador conductor;
        [SerializeField] AtaquesConservador roots;
        [SerializeField] GameObject lamp;
        [SerializeField] Transform safeEdge;
        [SerializeField] int number;
        Health health;
        float cooldown;
        int pattern;
        bool active;
        Transform marks;
        LineRenderer[] tracks;
        Vector3 origin, direction, across;
        float observation;
        bool observing;
        public bool ShowingTracks => observing;
        public bool Active => active;
        public SoporteConservador Conductor => conductor;
        void Start()
        {
            if(number==0)
                foreach(var station in GetComponentsInChildren<HeartStation>())
                    if(station.Action==HeartAction.Defences)marks=station.transform;
            var door=System.Array.Find(GetComponentsInChildren<HeartStation>(),station=>station.Action==HeartAction.Refuge);
            if(door && lamp)
            {
                var spot=new GameObject("Ayuda junto al camino");
                spot.transform.SetParent(transform,false);
                RefugeAid=spot.AddComponent<HeartShelterAid>();
                RefugeAid.Install(journey,number,cat,door.transform,lamp,roots.MaterialAviso);
            }
            health=cat.GetComponent<Health>();
            health.Died+=Retreat;
            conductor.Restauracion+=Release;
            if(GameState.HasFlag(HeartJourney.Clearing(number)))conductor.ConservarRestaurado(false);
            else conductor.Reiniciar(false);
            if(lamp)lamp.SetActive(GameState.HasFlag(HeartJourney.Refuge(number)));
            HeartClearingShelterArt.Install(transform, number, lamp);
        }
        void OnDestroy()
        {
            if(health)health.Died-=Retreat;
            if(conductor)conductor.Restauracion-=Release;
        }
        public HeartShelterAid RefugeAid { get; private set; }
        public void LightRefuge() { if(lamp)lamp.SetActive(true); }
        public void Begin()
        {
            if(active)return;
            if(GameState.HasFlag(HeartJourney.Clearing(number)))return;
            HideTracks();
            active=true;pattern=0;cooldown=.85f;conductor.Reiniciar(true);conductor.Proteger(true,false);
            Messages.Show("La tierra se marca antes de abrirse la raíz. Cerca del farol hay suelo firme.");
        }
        void Update()
        {
            if(!active){ObserveTracks();return;}
            if(Time.deltaTime<=0)return;
            if(Vector3.Distance(cat.transform.position,transform.position)>9.5f){Stop();return;}
            if(roots.Ocupado){conductor.Proteger(true,false);return;}
            float warningLead=number==0?.7f:1.25f;
            float previous=cooldown;
            cooldown-=Time.deltaTime;
            if(previous>warningLead && cooldown<=warningLead && RefugeAid && (number==0 || pattern%2==1))RefugeAid.Warn();
            if(cooldown>0)
            {
                conductor.Proteger(true,true);
                return;
            }
            bool sweep=number==1 && pattern++%2==1;
            Vector3 direction=Vector3.ProjectOnPlane(cat.transform.position-transform.position,Vector3.up).normalized;
            roots.Ordenar(sweep?AtaquesConservador.Patron.Cerco:AtaquesConservador.Patron.Barrido,
                         cat.transform.position,direction.sqrMagnitude>.01f?direction:transform.forward,0);
            // Con el farol junto a su puerta, la familia avisa antes: el ritmo de la defensa se vuelve más lento.
            cooldown=GameState.HasFlag(HeartJourney.Refuge(number))?4.8f:3.65f;
        }
        // Una raíz tantea el borde del conducto. Las grietas conservan su dibujo mientras el
        // gato examina el terreno; el jugador puede retirarse a cualquiera de los dos lados.
        void ObserveTracks()
        {
            if(!marks || !GameState.Reached(HeartJourney.Departure) ||
                GameState.Reached(HeartJourney.Warning(number)) || GameState.Reached(HeartJourney.Clearing(number)))
            { if(observing)HideTracks();return; }
            if(Time.deltaTime<=0 || cat.IsLocked)return;
            Vector3 offset=Vector3.ProjectOnPlane(cat.transform.position-marks.position,Vector3.up);
            if(!observing)
            {
                if(offset.sqrMagnitude>1.5f*1.5f || Mathf.Abs(cat.transform.position.y-marks.position.y)>1f)return;
                origin=marks.position;
                direction=Vector3.ProjectOnPlane(origin-conductor.transform.position,Vector3.up).normalized;
                across=Vector3.Cross(Vector3.up,direction);
                if(tracks==null)
                {
                    tracks=new LineRenderer[3];
                    for(int i=0;i<tracks.Length;i++)
                    {
                        var mark=new GameObject("Surco junto al conducto");
                        mark.transform.SetParent(transform,false);
                        var line=mark.AddComponent<LineRenderer>();
                        line.sharedMaterial=roots.MaterialAviso;
                        line.useWorldSpace=true;line.widthMultiplier=i==1?.115f:.075f;
                        line.numCornerVertices=1;line.positionCount=5;
                        tracks[i]=line;
                    }
                }
                foreach(var line in tracks)line.enabled=true;
                observing=true;observation=0;
                Messages.Show("Algo cruje junto al conducto. La tierra se abre en tres surcos.");
            }
            observation+=Time.deltaTime;
            float reach=ElBosque.Vfx.Vfx.ReducedMotion?1f:Mathf.Clamp01(observation/.8f);
            if(observation-Time.deltaTime<=.8f)
                for(int i=0;i<tracks.Length;i++)
                for(int j=0;j<5;j++)
                {
                    float t=j*.25f*reach;
                    Vector3 point=origin+direction*(-.48f+t*2.05f)+across*((i-1)*(.09f+t*.55f)+(j%2==1?.065f:0)*reach);
                    // El mapa tiene terrazas a distintas cotas. Los surcos deben quedar sobre su suelo real.
                    if(Physics.Raycast(point+Vector3.up*.65f,Vector3.down,out var hit,1.6f,~0,QueryTriggerInteraction.Ignore)
                            && !hit.transform.IsChildOf(cat.transform))point.y=hit.point.y;
                    tracks[i].SetPosition(j,point+Vector3.up*.035f);
                }
            if(observation>=.8f && Mathf.Abs(Vector3.Dot(offset,across))>=1.65f && offset.sqrMagnitude<16f)
            {
                journey.Use(HeartAction.Defences,number);
                HideTracks();
            }
            else if(offset.sqrMagnitude>25f)HideTracks();
        }

        void HideTracks()
        {
            observing=false;
            if(tracks!=null)foreach(var line in tracks)line.enabled=false;
        }

        void Release()
        {
            if(!active)return;
            active=false;roots.Cancelar();journey.Secured(number);
        }
        void Stop(){active=false;roots.Cancelar();conductor.Reiniciar(false);}
        void Retreat()
        {
            if(!active)return;
            Stop();health.Restore();cat.Teleport(safeEdge.position,safeEdge.rotation);
            Messages.Show("Vuelves al borde del claro. El refugio sigue aquí y puedes intentarlo otra vez.");
        }
    }
}
