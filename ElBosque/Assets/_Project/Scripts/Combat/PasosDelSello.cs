using ElBosque.Audio;
using ElBosque.Core;
using ElBosque.Player;
using ElBosque.Resonance;
using ElBosque.UI;
using UnityEngine;

namespace ElBosque.Combat
{
    // Tres tramos delante de la primera grada del anillo. Cada pulso conserva un apoyo.
    public sealed class PasosDelSello : MonoBehaviour, IResonant
    {
        const string Tramos = "corazon.sello.apoyos_del_presente";
        static readonly bool[] Derecha = { false, true, false };
        static readonly string[] Voces = {
            "«Aquí, bajo mis patas».", "«Sigue mi voz».", "«Ya casi llegas»."
        };
        readonly Transform[,] sectores=new Transform[3,2];
        Transform conjunto, nudo;
        CatMotor gato;
        Vector3 origen;
        Material piedra, veta;
        int visitado=-1;
        float avisoHasta;
        public int Tramo {get;private set;}
        public int Errores {get;private set;}
        public bool Activo => conjunto && conjunto.gameObject.activeSelf;
        public bool TieneNudo => nudo && nudo.gameObject.activeSelf;
        public Vector3 PuntoDeNudo => nudo.position;
        int Firme => Derecha[Tramo]?1:0;
        public Vector3 Pie(bool firme) => sectores[Tramo,firme?Firme:1-Firme].position;
        public string Ayuda(PlayerInputReader entrada) =>
            Time.time<avisoHasta?"El eco venía de una losa sin raíces. El último apoyo sigue firme.":
            "Grada "+(Tramo+1)+"/3   ·   "+Voces[Tramo]+" Dos voces iguales. Busca la losa con raíces hasta el suelo.   ·   "+
            (TieneNudo?entrada.AttackGlyph+" Corta la atadura":entrada.ResonateGlyph+" Haz resonar el apoyo desde encima");

        public void Iniciar(CatMotor actor,Vector3 entrada,Material madera,Material luz)
        {
            gato=actor; origen=entrada-Vector3.up*.035f;piedra=madera;veta=luz;
            Tramo=Mathf.Clamp(Mathf.RoundToInt(GameState.GetValue(Tramos,0f)),0,3);
            if(Tramo==3)return;
            if(!conjunto)
            {
                conjunto=new GameObject("Gradas de las dos voces").transform;
                conjunto.SetParent(transform,false);
                for(int fila=0;fila<3;fila++)
                    for(int lado=0;lado<2;lado++)
                        MontarSector(fila,lado);
                nudo=Pieza("Atadura que cruza el apoyo",PrimitiveType.Capsule,conjunto,Vector3.zero,
                    new Vector3(.22f,.42f,.22f),piedra,true);
                nudo.localRotation=Quaternion.Euler(0,0,67);
                nudo.gameObject.AddComponent<AtaduraDelSello>().Ruta=this;
            }
            conjunto.gameObject.SetActive(true);
            Errores=0;avisoHasta=0;visitado=-1;
            Disponer();
            Resonants.Register(this);
            Messages.Show("Dos voces llaman desde el suelo. Una losa hunde sus raíces en la piedra. La otra sólo repite el gesto.");
        }

        static Transform Pieza(string nombre,PrimitiveType forma,Transform padre,Vector3 local,Vector3 escala,Material material,bool solido)
        {
            var objeto=GameObject.CreatePrimitive(forma);
            objeto.name=nombre;objeto.transform.SetParent(padre,false);
            objeto.transform.localPosition=local;objeto.transform.localScale=escala;
            objeto.GetComponent<Renderer>().sharedMaterial=material;
            if(!solido){var col=objeto.GetComponent<Collider>();col.enabled=false;Destroy(col);}
            return objeto.transform;
        }

        void MontarSector(int fila,int lado)
        {
            bool firme=(lado==1)==Derecha[fila];
            var sector=new GameObject(firme?"Losa con raíces ancladas":"Losa del eco").transform;
            sector.SetParent(conjunto,false);
            sector.position=origen+new Vector3(lado==0?-.73f:.73f,0,1.17f+fila*1.16f);
            sectores[fila,lado]=sector;
            Pieza("Losa de corteza",PrimitiveType.Cube,sector,new Vector3(0,-.055f,0),new Vector3(1.46f,.11f,1.16f),piedra,true);
            // Las dos bocas presentan la misma llamada. Sólo la verdadera tiene huellas y dos raíces que la anclan.
            for(int i=0;i<2;i++)
            {
                var boca=Pieza("Eco en la piedra",PrimitiveType.Sphere,sector,new Vector3((i-.5f)*.24f,.035f,.31f),
                    new Vector3(.18f,.075f,.21f),veta,false);
                boca.localRotation=Quaternion.Euler(0,(i-.5f)*40,0);
                if(!firme)continue;
                var raya=Pieza("Raíz aferrada al canto",PrimitiveType.Cube,sector,new Vector3((i-.5f)*.69f,.02f,-.20f),
                    new Vector3(.095f,.065f,.69f),veta,false);
                raya.localRotation=Quaternion.Euler(0,(i-.5f)*22,0);
                Pieza("Raicilla vertical",PrimitiveType.Cube,sector,new Vector3((i-.5f)*.45f,-.14f,-.52f),
                    new Vector3(.095f,.33f,.085f),veta,false);
            }
        }

        void Disponer()
        {
            for(int fila=0;fila<3;fila++)
                for(int lado=0;lado<2;lado++)
                {
                    var s=sectores[fila,lado];
                    s.gameObject.SetActive(fila<=Tramo);
                    var p=s.position;p.y=origen.y+(fila+1)*.09f;s.position=p;
                }
            nudo.gameObject.SetActive(Tramo>0);
            nudo.position=Pie(true)+new Vector3(0,.26f,.32f);
        }

        public void Observar()
        {
            if(!Activo)return;
            var eco=sectores[Tramo,1-Firme];
            Vector3 p=eco.position;
            float baseY=origen.y+(Tramo+1)*.09f;
            p.y=ElBosque.Vfx.Vfx.ReducedMotion ? origen.y+.025f :
                Mathf.Lerp(origen.y+.015f,baseY,Mathf.PingPong(Time.time*.75f,1f));
            eco.position=p;
            int cual=LosaBajoPatas();
            if(cual>=0 && cual!=visitado)
            {
                Messages.Show("Una voz bajo esta losa: "+Voces[Tramo]+
                    (cual==Firme?" Dos surcos llegan hasta el canto.":" La piedra está lisa."));
                GameAudio.PlayAt(SoundKeys.BellAnswer,sectores[Tramo,cual].position);
            }
            visitado=cual;
        }

        int LosaBajoPatas()
        {
            for(int lado=0;lado<2;lado++)
            {
                var delta=gato.transform.position-sectores[Tramo,lado].position;
                if(Mathf.Abs(delta.x)<.60f && Mathf.Abs(delta.z)<.55f && delta.y>-.06f && delta.y<.30f)return lado;
            }
            return -1;
        }

        public float ResonanceDistance(Vector3 origenPulso) => Activo && LosaBajoPatas()>=0?0f:float.PositiveInfinity;
        public void Resonate(ResonancePulse pulso)
        {
            if(!Activo || pulso.transform!=gato.transform)return;
            int lado=LosaBajoPatas();
            if(lado<0)return;
            if(lado!=Firme)
            {
                Errores++; avisoHasta=Time.time+2f;
                Vector3 regreso=Tramo==0?origen:sectores[Tramo-1,Derecha[Tramo-1]?1:0].position;
                gato.Teleport(regreso+Vector3.up*.045f,gato.transform.rotation);
                return;
            }
            if(TieneNudo){Messages.Show("La atadura ahoga la nota. Un zarpazo puede liberar este apoyo.");return;}
            GameState.SetValue(Tramos,++Tramo);
            if(Tramo==3)
            {
                Messages.Show("Las tres gradas contestan desde abajo. El sello queda al alcance de tus garras.");
                Terminar();return;
            }
            visitado=-1;avisoHasta=0;Disponer();
            Messages.Show("La losa aguanta. El siguiente peldaño se levanta entre dos voces.");
        }

        internal void Cortar(Hit golpe)
        {
            if(!Activo || !TieneNudo || golpe.Source!=gato.gameObject)return;
            nudo.gameObject.SetActive(false);
            Messages.Show("Se suelta la atadura. La losa puede responder a la campanilla.");
        }
        public void Terminar()
        {
            Resonants.Unregister(this);
            if(conjunto)conjunto.gameObject.SetActive(false);
        }
        void OnDisable()=>Terminar();
    }

    sealed class AtaduraDelSello : MonoBehaviour, IDamageable
    {
        internal PasosDelSello Ruta;
        public bool IsAlive => Ruta && Ruta.Activo && Ruta.TieneNudo;
        public void TakeHit(Hit hit){if(IsAlive)Ruta.Cortar(hit);}
    }
}
