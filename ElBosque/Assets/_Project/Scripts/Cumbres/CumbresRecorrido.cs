using System.Collections;
using System.Linq;
using ElBosque.Core;
using ElBosque.Interaction;
using ElBosque.Resonance;
using ElBosque.UI;
using UnityEngine;
using UnityEngine.UIElements;

namespace ElBosque.Regiones.Cumbres
{
    public sealed class CumbresRecorrido : MonoBehaviour
    {
        public const string Raices="cumbres.c08.raices", Atajo="cumbres.c08.atajo", Puerta="cumbres.c08.firma";
        static readonly string[] claves={"cumbres.c08.campana_baja","cumbres.c08.campana_media","cumbres.c08.campana_alta"};
        static readonly string[] discosGuardados={"cumbres.c08.disco_1","cumbres.c08.disco_2","cumbres.c08.disco_3"};
        static readonly string[] alturas={"baja","media","alta"};
        static readonly string[] lugares={"Campanario bajo","Campanario medio","Campanario alto"};
        static readonly SignoCumbres[] firmas={SignoCumbres.Ondas,SignoCumbres.Espiral,SignoCumbres.DobleArco};
        static readonly SignoCumbres[][] partituras={
            new[]{SignoCumbres.Ondas,SignoCumbres.Rio,SignoCumbres.Brote},
            new[]{SignoCumbres.Espiral,SignoCumbres.Brote,SignoCumbres.Rio},
            new[]{SignoCumbres.Rio,SignoCumbres.Gota,SignoCumbres.Sol,SignoCumbres.DobleArco}
        };
        static readonly int[] posicionesIniciales={2,0,1};
        [SerializeField] Interactor jugador;
        [SerializeField] ResonancePulse campanilla;
        [SerializeField] UIDocument documento;
        [SerializeField] Transform[] campanas, discos;
        Quaternion[] girosDiscos, girosCampanas;
        Vector3[] basesCampanas, ejesCampanas;
        CumbresInscripcion inscripcion;
        Coroutine lectura;
        int campanaEnMovimiento=-1;

        public void Configurar(Interactor interactor,ResonancePulse firma,UIDocument hud,Transform[] bronces,Transform[] ruedas)
        {
            jugador=interactor; campanilla=firma; documento=hud; campanas=bronces; discos=ruedas;
        }
        public static string ClaveCampana(int i) => claves[i];
        public bool EsJugador(Interactor actor) => jugador && jugador==actor;
        public bool EsCampanilla(ResonancePulse pulso) => campanilla && campanilla==pulso;
        int Disco(int i) => Mathf.Clamp(Mathf.RoundToInt(GameState.GetValue(discosGuardados[i],posicionesIniciales[i])),0,2);
        public bool CombinacionCorrecta => Disco(0)==0 && Disco(1)==1 && Disco(2)==2;
        static bool TodasAprendidas => claves.All(GameState.HasFlag);
        void Start()
        {
            inscripcion=new CumbresInscripcion(documento);
            girosDiscos=discos.Select(t=>t.localRotation).ToArray();
            girosCampanas=campanas.Select(t=>t.localRotation).ToArray();
            basesCampanas=campanas.Select(t=>t.localPosition).ToArray();
            ejesCampanas=new Vector3[campanas.Length];
            for(int i=0;i<campanas.Length;i++)
            {
                var campana=campanas[i];
                var superficies=campana.GetComponentsInChildren<Renderer>();
                float y=superficies.Length==0?campana.position.y+.8f:superficies.Max(r=>r.bounds.max.y);
                Vector3 apoyo=campana.position; apoyo.y=y;
                ejesCampanas[i]=campana.parent.InverseTransformPoint(apoyo);
                ColocarDisco(i);
            }
        }
        void OnDisable()
        {
            PararLectura(); inscripcion?.Quitar(); inscripcion=null;
        }
        void OnEnable()
        {
            if(girosDiscos!=null && documento) inscripcion=new CumbresInscripcion(documento);
        }
        public string Verbo(AccionCumbres accion,int i)
        {
            switch(accion)
            {
                case AccionCumbres.Atril: return GameState.HasFlag(claves[i])?"Repetir la tablilla del "+lugares[i].ToLowerInvariant():"Tocar la secuencia del "+lugares[i].ToLowerInvariant();
                case AccionCumbres.Campana: return (GameState.HasFlag(claves[i])?"Repetir la campana ":"Tocar la campana ")+alturas[i];
                case AccionCumbres.Anilla: return GameState.HasFlag(Raices)?"Examinar las raíces sujetas":"Sujetar las raíces a la anilla";
                case AccionCumbres.Palanca: return "Accionar la palanca de retorno";
                case AccionCumbres.Candado: return "Examinar el candado de campana";
                case AccionCumbres.Disco: return $"Girar el disco {i+1} · {CumbresInscripcion.Nombre(firmas[Disco(i)])}";
                case AccionCumbres.Firma: return "Examinar la campanilla del pórtico";
                default: return "Examinar la gruta sellada";
            }
        }
        public Availability Disponibilidad(AccionCumbres accion,int i,out string razon)
        {
            razon=null;
            switch(accion)
            {
                case AccionCumbres.Atril:
                case AccionCumbres.Campana:
                    for(int previa=0;previa<i;previa++)
                        if(!GameState.HasFlag(claves[previa])) {razon="Falta el toque del "+lugares[previa].ToLowerInvariant()+".";break;}
                    break;
                case AccionCumbres.Palanca:
                    if(GameState.HasFlag(Atajo)) return Availability.Hidden;
                    break;
                case AccionCumbres.Candado:
                    if(GameState.HasFlag(Atajo)) return Availability.Hidden;
                    break;
                case AccionCumbres.Disco:
                    if(GameState.HasFlag(Puerta)) return Availability.Hidden;
                    if(!TodasAprendidas) razon="Aprende los tres signos en los campanarios.";
                    break;
            }
            return razon==null?Availability.Ready:Availability.Blocked;
        }
        internal void Usar(AccionCumbres accion,int i)
        {
            if (Disponibilidad(accion,i,out _) != Availability.Ready) return;
            switch(accion)
            {
                case AccionCumbres.Campana:
                    bool nueva=!GameState.HasFlag(claves[i]);
                    if(nueva)
                    {
                        GameState.SetFlag(claves[i]);
                        string nota=$"Signo del oficio: {CumbresInscripcion.Nombre(firmas[i])}. Tablilla: {CumbresInscripcion.Texto(partituras[i])}.";
                        Notebook.NotePlace(lugares[i],nota);
                        Messages.Show(new[]{"El rastrillo sube. Queda anotado el círculo con ondas.","La hoja encadenada se abre. Queda anotada la espiral.","El puente alto queda libre. Queda anotado el doble arco."}[i]);
                    }
                    Reproducir(i,true);
                    break;
                case AccionCumbres.Atril:
                    if(!GameState.HasFlag(claves[i])) Usar(AccionCumbres.Campana,i);
                    else Reproducir(i,false);
                    break;
                case AccionCumbres.Anilla: Contener(); break;
                case AccionCumbres.Palanca:
                    GameState.SetFlag(Atajo);
                    Notebook.NotePlace("Escalera de retorno","Desde la meseta del taller liberaste el candado de campana. Puedes volver por la escalera de la orilla.");
                    Messages.Show("El candado cede abajo. La escalera del puente queda abierta.");
                    CumbresSonido.Tocar(CumbresSonido.Palanca,jugador.transform.position);
                    break;
                case AccionCumbres.Candado:
                    Messages.Show("La cadena sube hasta la palanca de la meseta. Desde este lado sólo alcanzas el candado."); break;
                case AccionCumbres.Disco:
                    PararLectura();
                    GameState.SetValue(discosGuardados[i],(Disco(i)+1)%3); ColocarDisco(i);
                    CumbresSonido.Tocar(CumbresSonido.Disco,discos[i].position);
                    lectura=StartCoroutine(MostrarDiscos(i));
                    break;
                case AccionCumbres.Firma:
                    Messages.Show(GameState.HasFlag(Puerta)?"La puerta reconoce la firma de tu campanilla.":
                        "Gira los discos según los signos del cuaderno. Usa "+jugador.Input.ResonateGlyph+" para tocar tu campanilla.");
                    break;
                case AccionCumbres.Gruta:
                    Messages.Show("Las raíces sellan la gruta. La ruta exterior sigue cerrada.");
                    if(GameState.TryConsume("cumbres.c08.gruta_leida"))
                        Notebook.NotePlace("Gruta de las Cumbres","Las raíces sellan la ruta exterior al pie de la orilla.");
                    break;
            }
        }
        internal void Responder(AccionCumbres accion)
        {
            if(accion==AccionCumbres.Anilla) {Contener();return;}
            if(accion!=AccionCumbres.Firma) return;
            if(GameState.HasFlag(Puerta)) {Messages.Show("La firma ya está reconocida.");return;}
            if(!TodasAprendidas || !CombinacionCorrecta)
            {
                Messages.Show(!TodasAprendidas?"La campanilla suena. Faltan signos de oficio en el cuaderno.":
                    "La campanilla suena. La combinación de los discos todavía no encaja.");
                CumbresSonido.Tocar(CumbresSonido.SinRespuesta,jugador.transform.position,CumbresSonido.RetardoRespuesta);
                return;
            }
            GameState.SetFlag(Puerta);
            FindAnyObjectByType<NaraTower>()?.RefreshObjective();
            Notebook.NotePlace("Umbral de Nara","Combinaste círculo con ondas, espiral y doble arco. La puerta reconoció la firma original de la campanilla.");
            CumbresSonido.Tocar(CumbresSonido.Respuesta,jugador.transform.position,CumbresSonido.RetardoRespuesta);
            Messages.Show("Repite tu firma. El cerrojo del pórtico se retira.");
        }
        void Contener()
        {
            if(GameState.HasFlag(Raices)) {Messages.Show("La anilla mantiene las raíces apartadas de la grada.");return;}
            GameState.SetFlag(Raices);
            Notebook.NotePlace("Anilla de la grada","El soporte sujeta las raíces blancas en el borde de la escalera.");
            Messages.Show("Las raíces se recogen contra la baranda. El centro de los escalones queda libre.");
        }
        void ColocarDisco(int i)
        {
            discos[i].localRotation=girosDiscos[i]*Quaternion.AngleAxis(120f*(Disco(i)-i),Vector3.forward);
        }
        IEnumerator MostrarDiscos(int i)
        {
            inscripcion.Abrir("Discos del oficio · izquierda a derecha",new[]{firmas[Disco(0)],firmas[Disco(1)],firmas[Disco(2)]});
            inscripcion.Marcar(i); yield return new WaitForSeconds(3.25f);
            inscripcion.Ocultar(); lectura=null;
        }
        void Reproducir(int i,bool hacerSonar)
        {
            PararLectura(); lectura=StartCoroutine(MostrarSecuencia(i,hacerSonar));
        }
        IEnumerator MostrarSecuencia(int i,bool hacerSonar)
        {
            var signos=partituras[i];
            inscripcion.Abrir(lugares[i]+" · "+CumbresInscripcion.Nombre(firmas[i]),signos);
            for(int j=0;j<signos.Length;j++)
            {
                inscripcion.Marcar(j);
                float duracion=signos[j]==SignoCumbres.Rio?.68f:signos[j]==SignoCumbres.Espiral?.84f:.52f;
                if(hacerSonar)
                {
                    campanaEnMovimiento=i;
                    CumbresSonido.TocarNota(signos[j],i,campanas[i].position,j==0?.85f:.58f);
                }
                for(float t=0;t<duracion;t+=Time.deltaTime)
                {
                    if(hacerSonar)
                    {
                        float angulo=Mathf.Sin(Mathf.PI*2*t/duracion)*(1f-t/duracion)*11f;
                        Quaternion rot=Quaternion.AngleAxis(angulo,girosCampanas[i]*Vector3.forward);
                        campanas[i].localRotation=rot*girosCampanas[i];
                        campanas[i].localPosition=ejesCampanas[i]+rot*(basesCampanas[i]-ejesCampanas[i]);
                    }
                    yield return null;
                }
            }
            Reposar(); inscripcion.Marcar(-1); yield return new WaitForSeconds(2.8f);
            inscripcion.Ocultar(); lectura=null;
        }
        void PararLectura()
        {
            if(lectura!=null) { StopCoroutine(lectura); lectura=null; }
            Reposar(); inscripcion?.Ocultar();
        }
        void Reposar()
        {
            if(campanaEnMovimiento<0) return;
            int i=campanaEnMovimiento; campanaEnMovimiento=-1;
            campanas[i].SetLocalPositionAndRotation(basesCampanas[i],girosCampanas[i]);
        }
    }
}
