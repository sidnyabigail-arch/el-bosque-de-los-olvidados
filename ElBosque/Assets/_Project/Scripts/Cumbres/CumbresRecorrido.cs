using System.Collections;
using System.Linq;
using ElBosque.Core;
using ElBosque.Interaction;
using ElBosque.Resonance;
using ElBosque.UI;
using ElBosque.Mission;
using ElBosque.Player;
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
        int instrumento=-1, paso, cuerda, frameDeEntrada;
        CuerdasDeAtril[] atriles;
        bool navegando;
        Coroutine balanceo;
        InputContext previo;
        SignoCumbres[] cuerdas;
        public int PasoMusical => paso;
        public int CuerdaSeleccionada => cuerda;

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
            var materiales=Resources.FindObjectsOfTypeAll<Material>();
            var respaldo=campanas[0].GetComponentInChildren<Renderer>().sharedMaterial;
            Material fibra=materiales.FirstOrDefault(m=>m.name=="LinoCuerda Cierres") ?? respaldo;
            Material bronce=materiales.FirstOrDefault(m=>m.name=="Bronce Cierres") ?? respaldo;
            atriles=new CuerdasDeAtril[partituras.Length];
            foreach(var p in FindObjectsByType<CumbresPunto>())
                if(p.Accion==AccionCumbres.Atril)
                    atriles[p.Indice]=new CuerdasDeAtril(p.transform,partituras[p.Indice].Length,fibra,bronce);
        }
        sealed class CuerdasDeAtril
        {
            readonly Transform[] nudos;
            readonly LineRenderer[] hilos;
            readonly Vector3[] anclajes;
            readonly Material fibra, bronce;
            int seleccion=-1;
            float golpe;

            public CuerdasDeAtril(Transform atril,int cantidad,Material hilo,Material metal)
            {
                fibra=hilo; bronce=metal;
                nudos=new Transform[cantidad]; hilos=new LineRenderer[cantidad]; anclajes=new Vector3[cantidad];
                for(int n=0;n<cantidad;n++)
                {
                    // El canto de lectura de los tres pupitres mira a −Z local.
                    float x=Mathf.Lerp(-1.08f,1.08f,n/(cantidad-1f));
                    anclajes[n]=new Vector3(x,.94f,-.49f);
                    var go=new GameObject("Cuerda "+(n+1));
                    go.transform.SetParent(atril,false);
                    var trazo=go.AddComponent<LineRenderer>();
                    trazo.useWorldSpace=false;trazo.positionCount=3;trazo.numCapVertices=4;
                    trazo.sharedMaterial=fibra;trazo.widthMultiplier=.05f;hilos[n]=trazo;
                    var punta=new GameObject("Tirador con "+(n+1)+" nudos").transform;
                    punta.SetParent(atril,false);nudos[n]=punta;
                    for(int k=0;k<=n;k++)
                    {
                        var bola=GameObject.CreatePrimitive(PrimitiveType.Sphere);
                        var col=bola.GetComponent<Collider>();col.enabled=false;Object.Destroy(col);
                        bola.transform.SetParent(punta,false);
                        bola.transform.localPosition=new Vector3(0,k*.075f,0);
                        bola.transform.localScale=new Vector3(.17f,.105f,.14f);
                        bola.GetComponent<Renderer>().sharedMaterial=bronce;
                    }
                }
                Colocar();
            }
            public void Elegir(int n){seleccion=n;golpe=0f;Colocar();}
            public void Tocar(){golpe=1f;Colocar();}
            public void Actualizar()
            {
                if(golpe<=0)return;
                golpe=Mathf.MoveTowards(golpe,0f,Time.deltaTime*3.1f);Colocar();
            }
            void Colocar()
            {
                for(int i=0;i<nudos.Length;i++)
                {
                    bool tomada=seleccion==i;
                    Vector3 anclaje=anclajes[i];
                    Vector3 punta=anclaje+new Vector3(0,tomada?-.58f-.12f*golpe:-.46f,tomada?-.52f-.08f*golpe:-.22f);
                    nudos[i].localPosition=punta;
                    hilos[i].widthMultiplier=tomada?.067f:.05f;
                    hilos[i].sharedMaterial=tomada?bronce:fibra;
                    hilos[i].SetPosition(0,anclaje);
                    hilos[i].SetPosition(1,Vector3.Lerp(anclaje,punta,.54f)+Vector3.down*(tomada?.008f:.045f));
                    hilos[i].SetPosition(2,punta);
                }
            }
        }

        void OnDisable()
        {
            if(balanceo!=null){StopCoroutine(balanceo);balanceo=null;}
            CerrarInstrumento(); PararLectura(); inscripcion?.Quitar(); inscripcion=null;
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
                case AccionCumbres.Atril:
                    if(GameState.HasFlag(claves[i])) Reproducir(i,true);
                    else AbrirInstrumento(i);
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
        void AbrirInstrumento(int i)
        {
            PararLectura();
            instrumento=i;
            cuerdas=partituras[i].OrderBy(signo=>(int)signo).ToArray();
            paso=0; cuerda=cuerdas.Length-1;
            previo=jugador.Input.Context;
            jugador.Input.SetContext(InputContext.Inspection);
            jugador.Input.DeviceChanged+=ActualizarGlifos;
            frameDeEntrada=Time.frameCount; navegando=false;
            inscripcion.Abrir(lugares[i]+" · Lee de izquierda a derecha",partituras[i]);
            MostrarCuerda("");
        }

        string respuestaActual;
        void ActualizarGlifos(InputDeviceKind _) => MostrarCuerda(respuestaActual);

        void MostrarCuerda(string respuesta)
        {
            respuestaActual=respuesta;
            string elegir=jugador.Input.LastDevice==InputDeviceKind.Gamepad?"Cruceta o stick ←/→":"A/D o flechas ←/→";
            atriles[instrumento]?.Elegir(cuerda);
            inscripcion.Marcar(paso);
            inscripcion.Indicar(respuesta+"Toque "+(paso+1)+" de "+cuerdas.Length+
                "    ◀  "+CumbresInscripcion.Nombre(cuerdas[cuerda])+"  ▶"+
                "\n"+elegir+" elegir cuerda    "+jugador.Input.ConfirmGlyph+" tocar    "+jugador.Input.CancelGlyph+" salir");
        }

        void CerrarInstrumento()
        {
            if(instrumento<0)return;
            atriles[instrumento]?.Elegir(-1);
            instrumento=-1;
            if(jugador && jugador.Input)jugador.Input.DeviceChanged-=ActualizarGlifos;
            if(jugador && jugador.Input && jugador.Input.Context==InputContext.Inspection)
                jugador.Input.SetContext(previo);
            inscripcion?.Ocultar();
        }

        void Update()
        {
            if(instrumento<0 || Time.frameCount==frameDeEntrada)return;
            atriles[instrumento]?.Actualizar();
            var input=jugador.Input;
            if(input.IsPaused)return;
            if(input.Context!=InputContext.Inspection){CerrarInstrumento();return;}
            if(input.CancelPressedThisFrame){CerrarInstrumento();return;}
            float x=input.Navigate.x;
            if(Mathf.Abs(x)<.35f)navegando=false;
            else if(!navegando && Mathf.Abs(x)>.55f)
            {
                navegando=true;
                cuerda=(cuerda+(x>0?1:-1)+cuerdas.Length)%cuerdas.Length;
                MostrarCuerda("");
            }
            if(!input.ConfirmPressedThisFrame)return;
            int i=instrumento;
            SignoCumbres nota=cuerdas[cuerda];
            if(balanceo!=null)StopCoroutine(balanceo);
            balanceo=StartCoroutine(Balancear(i));
            CumbresSonido.TocarNota(nota,i,campanas[i].position,.8f);
            if(nota!=partituras[i][paso])
            {
                paso=0;
                MostrarCuerda("El eco se corta. Vuelve al primer signo.\n");
                atriles[i]?.Tocar();
                return;
            }
            if(++paso<partituras[i].Length){MostrarCuerda("");atriles[i]?.Tocar();return;}
            CerrarInstrumento();
            GameState.SetFlag(claves[i]);
            Notebook.NotePlace(lugares[i],"Signo del oficio: "+CumbresInscripcion.Nombre(firmas[i])+
                ". Tablilla: "+CumbresInscripcion.Texto(partituras[i])+".");
            if(i==0) MostrarRastrillo();
            else Messages.Show(i==1?"La hoja encadenada se abre.":"El puente alto queda libre.");
            FindAnyObjectByType<SaveSystem>()?.RequestSave(lugares[i]);
        }

        IEnumerator Balancear(int i)
        {
            campanaEnMovimiento=i;
            for(float t=0;t<.42f;t+=Time.deltaTime)
            {
                Inclinar(i,Mathf.Sin(t/.42f*Mathf.PI*2f)*(1f-t/.42f)*9f);
                yield return null;
            }
            Reposar(); balanceo=null;
        }

        void Inclinar(int i,float angulo)
        {
            Quaternion rot=Quaternion.AngleAxis(angulo,girosCampanas[i]*Vector3.forward);
            campanas[i].SetLocalPositionAndRotation(ejesCampanas[i]+rot*(basesCampanas[i]-ejesCampanas[i]),rot*girosCampanas[i]);
        }

        void MostrarRastrillo()
        {
            var vano=GetComponentsInChildren<CumbresBarrera>().FirstOrDefault(b=>b.Id=="rastrillo");
            if(!vano || vano.Obstaculos.Length==0){Messages.Show("El rastrillo sube.");return;}
            Vector3 centro=vano.Obstaculos[0].bounds.center;
            Vector3 lado=Vector3.ProjectOnPlane(jugador.transform.position-centro,Vector3.up).normalized;
            var corto=Cutscene.CreateManual(gameObject,"cumbres.c08.eco_del_rastrillo",jugador.Motor);
            corto.Steps.Add(new CutsceneStep {kind=CutsceneStepKind.Shot,frame=CutsceneFrame.World,
                from=centro+lado*5+Vector3.up*2.5f,lookAt=centro+Vector3.up*.65f,
                fieldOfView=49, blend=.12f, stillWhenReduced=true});
            corto.Steps.Add(new CutsceneStep {kind=CutsceneStepKind.Line,start=.12f,seconds=2.6f,
                speaker="Lira",text="¡El rastrillo! Desde aquí se oye el bronce de la siguiente terraza."});
            corto.Steps.Add(new CutsceneStep {kind=CutsceneStepKind.ReturnToGame,start=2.9f,seconds=.35f});
            corto.Play();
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
                        Inclinar(i,angulo);
                    }
                    yield return null;
                }
            }
            Reposar(); inscripcion.Marcar(-1); yield return new WaitForSeconds(2.8f);
            inscripcion.Ocultar(); lectura=null;
        }
        void PararLectura()
        {
            if(balanceo!=null){StopCoroutine(balanceo);balanceo=null;}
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
