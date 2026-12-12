using ElBosque.Audio;
using ElBosque.Core;
using ElBosque.Interaction;
using ElBosque.Player;
using ElBosque.Resonance;
using ElBosque.UI;
using UnityEngine;

namespace ElBosque.Mission
{
    // La familia pide traer un farol desde el borde seco. La comunidad de arriba tiende
    // una cuerda de aviso y devuelve la llamada de la campanilla, sin iniciar una defensa.
    public sealed class HeartShelterAid : PersistentInteractable,IResonant
    {
        int index;
        HeartJourney journey;
        CatMotor cat;
        Transform detail, inhabitant, other;
        Vector3 pickup, doorway;
        LineRenderer cord;
        Transform hangingLamp, glass;
        Vector3 lampRest, glassRest;
        float warningLeft;
        bool upper => index==1;
        string Asked => "corazon.refugio.peticion."+index;
        string Tool => "corazon.refugio.ayuda."+index;
        public bool Supplied => GameState.Reached(Tool);
        public bool Secured => GameState.Reached(HeartJourney.Refuge(index));
        public bool Requested => GameState.Reached(Asked);
        public override Vector3 InteractionPoint => pickup+Vector3.up*.36f;
        public override string Prompt => upper ? "Tensar la cuerda entre los puestos" : "Levantar el farol del borde seco";
        public override float HoldSeconds => upper ? .55f : 0f;
        public string DoorPrompt => !Requested ? (upper ? "Hablar con quienes levantaron el segundo refugio" : "Escuchar a la familia del vado")
            : upper ? "Escuchar la señal de los vigías" : Supplied ? "Colgar el farol al alcance de la familia" : "Preguntar dónde cayó el farol";

        public void Install(HeartJourney owner,int number,CatMotor actor,Transform door,GameObject lamp,Material signal)
        {
            index=number;journey=owner;cat=actor;
            doorway=door.position;
            Vector3 inward=Vector3.ProjectOnPlane(transform.parent.position-doorway,Vector3.up).normalized;
            Vector3 side=Vector3.Cross(Vector3.up,inward);
            pickup=Ground(doorway+inward*2.3f+side*(upper?-.65f:.65f));
            transform.position=pickup;
            var residents=Resources.Load<HeartShelterResidents>("HabitantesDeLosClaros");
            inhabitant=residents.Place(transform,upper?"Vigía de la guardia reconstruida":"Madre desplazada",Ground(doorway+side*.54f),pickup,upper?.88f:.93f);
            other=residents.Place(transform,upper?"Compañera del relevo":"Hija del vado",Ground(doorway-side*.48f),inhabitant.position,upper?.97f:.57f);
            if(upper)
            {
                MakeCord(signal);
                var support=EiraAppearance.Supplies(transform,false);
                support.name="Cajón de amarre de la guardia";support.transform.position=pickup;
                support.transform.localScale*=.7f;
            }
            else
            {
                hangingLamp=lamp.transform.Find("Farol");glass=lamp.transform.Find("Farol_Vidrio");
                if(hangingLamp)lampRest=hangingLamp.localPosition;
                if(glass)glassRest=glass.localPosition;
                var handle=new GameObject("Farol de la familia");
                detail=handle.transform;detail.SetParent(transform,false);
                // El mismo farol modelado que se cuelga luego a la puerta, sin copiar el pedestal fijo.
                foreach(Transform part in lamp.transform)
                {
                    if(part.name!="Farol" && part.name!="Farol_Vidrio")continue;
                    var copy=Instantiate(part,detail,false);copy.localPosition=Vector3.zero;
                    foreach(var collider in copy.GetComponentsInChildren<Collider>())collider.enabled=false;
                }
                detail.localScale=Vector3.one*.65f;
            }
            SetRuntimeId("corazon.refugio.terreno."+index);
            SetRuntimePriority(3);
            Refresh();
        }

        static Vector3 Ground(Vector3 p)
        {
            if(Physics.Raycast(p+Vector3.up*.8f,Vector3.down,out var hit,2f,~0,QueryTriggerInteraction.Ignore))p.y=hit.point.y;
            return p;
        }

        void MakeCord(Material material)
        {
            cord=new GameObject("Cuerda de aviso entre las guardias").AddComponent<LineRenderer>();
            cord.transform.SetParent(transform,false);
            cord.sharedMaterial=material;
            cord.useWorldSpace=true;cord.widthMultiplier=.045f;cord.positionCount=3;cord.numCornerVertices=2;
        }

        public override Availability GetAvailability(Interactor interactor,out string reason)
        {
            reason=null;
            if(!journey || !Requested || Supplied || Secured || journey.Clearings[index].Active)return Availability.Hidden;
            return Availability.Ready;
        }

        public override IInteractionSession Interact(Interactor interactor)
        {
            if(GetAvailability(interactor,out _)!=Availability.Ready)return null;
            GameState.SetFlag(Tool);
            Messages.Show(upper?"La cuerda está tensa. Haz sonar la campanilla aquí para que la guardia del otro extremo te oiga."
                :"La pequeña mira el farol. Su madre señala el gancho de la puerta.");
            Refresh();Save();
            return null;
        }

        public void AtDoor()
        {
            if(Secured)return;
            if(!Requested)
            {
                GameState.SetFlag(Asked);
                Notebook.NotePlace(upper?"La guardia que eligió quedarse":"La familia del vado",upper?
                    "Las dos vigías saben que nacieron de una reconstrucción. Eligieron turnarse aquí. Su cuerda de señales se ha soltado.":
                    "La crecida desplazó a la familia. Quieren esperar aquí a los suyos. Desde su puerta ven qué raíces levantan la tierra.");
                Save();
            }
            if(!upper && Supplied){Complete();return;}
            Messages.Show(upper ? Supplied?"«Nosotras nos quedamos de guardia. Toca la campanilla junto al amarre y te contestaremos».":
                "«Nos recordaban en casas distintas. Nosotras elegimos esta. Tensa la cuerda del cajón para que podamos avisarte».":
                "«El agua nos echó de casa. Esperamos aquí a los demás. ¿Ves nuestro farol junto al sendero? Tráelo y te avisaremos cuando suba una raíz».");
        }
        protected override void OnEnable(){base.OnEnable();Resonants.Register(this);}
        protected override void OnDisable(){Resonants.Unregister(this);base.OnDisable();}
        public float ResonanceDistance(Vector3 origin) => upper && Requested && Supplied && !Secured && !journey.Clearings[index].Active
            ?Vector3.Distance(origin,InteractionPoint):float.PositiveInfinity;
        public void Resonate(ResonancePulse pulse)
        {
            if(!upper || !pulse || ResonanceDistance(pulse.transform.position)>pulse.Radius)return;
            Complete();
        }

        void Complete()
        {
            GameState.SetFlag(HeartJourney.Refuge(index));
            Notebook.NotePlace("Refugio del claro "+(index+1),upper?
                "Las dos vigías eligieron quedarse juntas. La cuerda tensa avisa cuando empieza el cerco.":
                "La pequeña puede ver la puerta. Su familia levanta el farol antes de que la raíz barra el claro.");
            journey.Clearings[index].LightRefuge();Refresh();
            GameAudio.PlayAt(SoundKeys.DialClick,other.position);
            Messages.Show(upper?"La cuerda tira dos veces. «Dos tirones si la raíz va a cerrarse. Cruza mientras sujetamos la línea».":
                "La niña se acerca a la luz. «Desde aquí vemos el surco. Alzaremos el farol cuando empiece a moverse».");
            Save();
        }
        public void Warn()
        {
            if(!Secured)return;
            warningLeft=upper?1.25f:.7f;
            if(upper)
            {
                GameAudio.PlayAt(SoundKeys.DialClick,other.position);
                Messages.Show("Dos tirones en la cuerda. La raíz va a cerrar el círculo.");
            }
            else
            {
                GameAudio.PlayAt(SoundKeys.DialClick,inhabitant.position);
                Messages.Show("El farol se alza. La raíz va a barrer el claro.");
            }
        }
        void Update()
        {
            if(warningLeft<=0f)return;
            float previous=warningLeft;
            warningLeft=Mathf.Max(0f,warningLeft-Time.deltaTime);
            if(upper && previous>.85f && warningLeft<=.85f)GameAudio.PlayAt(SoundKeys.DialClick,inhabitant.position);
            float lift=warningLeft<=0f?0f:ElBosque.Vfx.Vfx.ReducedMotion?1f:
                upper?Mathf.Abs(Mathf.Sin(warningLeft*6f)):Mathf.Sin(Mathf.PI*warningLeft/.7f);
            if(hangingLamp)hangingLamp.localPosition=lampRest+Vector3.up*(lift*.28f);
            if(glass)glass.localPosition=glassRest+Vector3.up*(lift*.28f);
            if(cord)cord.SetPosition(1,(cord.GetPosition(0)+cord.GetPosition(2))*.5f+Vector3.up*(lift*.22f-.035f));
        }
        void Save()
        {
            var saves=FindAnyObjectByType<SaveSystem>();
            if(saves)saves.RequestSave(upper?"Las dos guardias del claro alto":"La familia del claro bajo",string.Empty);
        }
        void Refresh()
        {
            if(detail)
            {
                detail.gameObject.SetActive(!Secured);
                detail.SetParent(Supplied&&!Secured?cat.transform:transform,false);
                if(Supplied&&!Secured)detail.localPosition=new Vector3(.26f,.33f,-.1f);
                else detail.position=pickup;
            }
            if(cord)
            {
                Vector3 a=pickup+Vector3.up*.34f,b=doorway+Vector3.up*.8f;
                cord.SetPosition(0,a);cord.SetPosition(2,b);
                cord.SetPosition(1,(a+b)*.5f-Vector3.up*(Supplied||Secured?.035f:.48f));
            }
            if(inhabitant && other)
            {
                Vector3 to=Secured?pickup:upper?other.position:Supplied?cat.transform.position:pickup;
                inhabitant.rotation=Quaternion.LookRotation(Vector3.ProjectOnPlane(to-inhabitant.position,Vector3.up));
                other.rotation=Quaternion.LookRotation(Vector3.ProjectOnPlane((Secured?doorway:inhabitant.position)-other.position,Vector3.up));
            }
        }
    }
}
