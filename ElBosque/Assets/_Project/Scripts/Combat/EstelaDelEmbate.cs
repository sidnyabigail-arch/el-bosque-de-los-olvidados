using ElBosque.Core;
using ElBosque.Vfx;
using UnityEngine;
using UnityEngine.Rendering;

namespace ElBosque.Combat
{
    /// <summary>La marca se fija entre los dos pies de la orden. Las partículas quedan donde la falda roza las losas.</summary>
    internal sealed class EstelaDelEmbate
    {
        static readonly int BaseColor = Shader.PropertyToID("_BaseColor");
        static readonly int Radio = Shader.PropertyToID("_Radio");
        static readonly int Longitud = Shader.PropertyToID("_Longitud");
        static readonly int Carga = Shader.PropertyToID("_Carga");
        static readonly int Frente = Shader.PropertyToID("_Frente");
        static readonly int Recogida = Shader.PropertyToID("_Recogida");
        static readonly int Fibra = Shader.PropertyToID("_Fibra");
        static readonly int Serena = Shader.PropertyToID("_Serena");

        readonly Transform raiz;
        readonly Material materialAviso;
        readonly MeshRenderer huellas, larga, corta;
        readonly ParticleSystem polvo, corteza, savia;
        readonly MaterialPropertyBlock dibujo = new MaterialPropertyBlock();

        Vector3 salida, direccion, lateral;
        Quaternion orientacion;
        Color tono;
        float longitud, siguienteRoce;
        int pisada;
        bool baja, reducida, arranco, frenando;

        internal EstelaDelEmbate(Transform jefe, Material aviso)
        {
            materialAviso = aviso;
            raiz = new GameObject("Estela del Embate").transform;
            raiz.SetParent(jefe, false);
            raiz.gameObject.SetActive(false);
            var material = Resources.Load<Material>("Conservador/SurcosDelEmbate");
            huellas = Hoja("Huellas de la falda", Resources.GetBuiltinResource<Mesh>("Quad.fbx"), material);
            var plano = Resources.GetBuiltinResource<Mesh>("Plane.fbx");
            larga = Hoja("Fibra larga del manto", plano, material);
            corta = Hoja("Fibra corta del manto", plano, material);

            var capas = new VfxLibrary.Builder(VfxKey.PolvoFrenada, raiz, VfxAssets.Shared);
            polvo = capas.Layer("Polvo de piedra del Embate", false, VfxShape.Voluta, 1f, 40);
            capas.Cells(polvo, VfxShape.Voluta, VfxShape.Voluta2);
            capas.Look(polvo, AnimationCurve.EaseInOut(0f,-.19f,1f,.84f), .20f,.82f,0f);
            capas.SizeOverLife(polvo, AnimationCurve.EaseInOut(0f,.55f,1f,1.42f));
            capas.Alpha(polvo,0f,.66f,.22f,.95f,1f,0f);
            corteza = capas.Layer("Astillas del Embate", false, VfxShape.Astilla, 1f, 32);
            capas.Look(corteza, AnimationCurve.Linear(0f,-.11f,1f,.24f),.15f,.88f,.04f);
            capas.Fade(corteza,.57f);
            savia = capas.Layer("Gotas de savia del Embate", false, VfxShape.Esquirla, 1f, 28);
            capas.Look(savia, AnimationCurve.Linear(0f,-.25f,1f,.24f),.15f,.35f,.64f);
            capas.Fade(savia,.41f);
            EmisionManual(polvo,0f);
            EmisionManual(corteza,.54f);
            EmisionManual(savia,.36f);
        }

        MeshRenderer Hoja(string nombre, Mesh malla, Material material)
        {
            var trazo = new GameObject(nombre);
            trazo.transform.SetParent(raiz,false);
            trazo.AddComponent<MeshFilter>().sharedMesh = malla;
            var r = trazo.AddComponent<MeshRenderer>();
            r.sharedMaterial = material;
            r.shadowCastingMode = ShadowCastingMode.Off;
            r.receiveShadows = false;
            r.lightProbeUsage = LightProbeUsage.Off;
            r.reflectionProbeUsage = ReflectionProbeUsage.Off;
            r.motionVectorGenerationMode = MotionVectorGenerationMode.ForceNoMotion;
            return r;
        }

        static void EmisionManual(ParticleSystem ps, float gravedad)
        {
            var principal = ps.main;
            principal.loop = true;
            principal.gravityModifier = gravedad;
            var emision = ps.emission;
            emision.enabled = false;
        }

        internal void Iniciar(Vector3 origen, Vector3 destino, float radio)
        {
            Cancelar();
            salida = origen;
            Vector3 tramo = Vector3.ProjectOnPlane(destino-origen,Vector3.up);
            longitud = tramo.magnitude;
            direccion = longitud > .001f ? tramo / longitud : Vector3.forward;
            lateral = Vector3.Cross(Vector3.up,direccion);
            orientacion = Quaternion.LookRotation(direccion);
            Fijar();
            baja = GameSettings.GraphicsQuality == GameSettings.GraphicsLevel.Low;
            reducida = ElBosque.Vfx.Vfx.ReducedMotion;
            tono = materialAviso.GetColor(BaseColor);
            siguienteRoce = 0f;
            pisada = 0;
            arranco = frenando = false;

            // El shader construye el piso y dos cintas en metros desde la salida. Sus cotas incluyen la cola al arrancar.
            var limites = new Bounds(new Vector3(0f,.6f,longitud*.5f),new Vector3(3f,2f,longitud+2.8f));
            huellas.localBounds = larga.localBounds = corta.localBounds = limites;
            dibujo.SetColor(BaseColor,tono);
            dibujo.SetFloat(Radio,radio);
            dibujo.SetFloat(Longitud,longitud);
            dibujo.SetFloat(Serena,reducida ? 1f : 0f);
            dibujo.SetFloat(Frente,-1f);
            dibujo.SetFloat(Recogida,0f);
            larga.enabled = corta.enabled = false;
            raiz.gameObject.SetActive(true);
            Avisar(0f);
            if (!reducida)
            {
                polvo.Play(false);
                corteza.Play(false);
                savia.Play(false);
            }
        }

        void Fijar() => raiz.SetPositionAndRotation(salida + Vector3.up*.039f,orientacion);

        internal void Avisar(float progreso)
        {
            dibujo.SetFloat(Carga, Mathf.Clamp01(progreso));
            Pintar();
        }

        internal void Avanzar(Vector3 pie)
        {
            Fijar();
            float distancia = Mathf.Clamp(Vector3.Dot(pie-salida,direccion),0f,longitud);
            if (!arranco)
            {
                arranco = true;
                larga.enabled = !reducida;
                corta.enabled = !reducida && !baja;
                dibujo.SetFloat(Carga,1f);
                if (!reducida) Abanico(salida,false);
            }
            dibujo.SetFloat(Frente,distancia);
            Pintar();
            if (reducida) return;
            // Por distancia y sobre la huella real: incluso en un fotograma largo se conserva la separación.
            float intervalo = baja ? .91f : .51f;
            while (siguienteRoce <= distancia)
            {
                Vector3 roce = salida + direccion*siguienteRoce;
                Rozar(roce);
                siguienteRoce += intervalo;
                pisada++;
            }
        }

        internal void Frenar(Vector3 pie)
        {
            if (frenando) return;
            frenando = true;
            if (!reducida) Abanico(pie,true);
        }

        internal void Asentar(float progreso)
        {
            dibujo.SetFloat(Recogida,Mathf.Clamp01(progreso));
            Pintar();
        }

        void Pintar()
        {
            dibujo.SetFloat(Fibra,0f);
            huellas.SetPropertyBlock(dibujo);
            if (larga.enabled)
            {
                dibujo.SetFloat(Fibra,-1f);
                larga.SetPropertyBlock(dibujo);
            }
            if (corta.enabled)
            {
                dibujo.SetFloat(Fibra,1f);
                corta.SetPropertyBlock(dibujo);
            }
        }

        void Rozar(Vector3 pie)
        {
            float signo = (pisada & 1) == 0 ? -1f : 1f;
            float n = .5f + .5f*Mathf.Sin(2.65f*pisada);
            Vector3 costado = signo*lateral;
            Vector3 origen = pie+costado*(.29f+.16f*n)+Vector3.up*.19f;
            Vector3 aire = costado*(.52f+.32f*n) - direccion*(frenando ? .25f : 1.35f);
            float vida = frenando ? .56f : 1f;
            Color arcilla = Color.Lerp(new Color(.62f,.46f,.39f,.75f),new Color(.88f,.73f,.55f,.82f),n);
            Emitir(polvo,origen,aire+Vector3.up*(.32f+.22f*n),arcilla,vida*(.40f+.12f*n),.65f+.32f*n,pisada*81f);
            Emitir(corteza,origen,aire*1.15f+Vector3.up*(1.0f+.65f*n),
                   Color.Lerp(new Color(.39f,.20f,.18f),new Color(.82f,.58f,.36f),n),vida*(.34f+.13f*n),.22f+.09f*n,pisada*47f);
            if (!baja || (pisada & 1) == 0)
                Emitir(savia,origen+Vector3.up*.13f,aire*1.3f+Vector3.up*1.12f,
                       Color.Lerp(tono,Color.white,.26f),vida*(.33f+.12f*n),.17f+.09f*n,pisada*73f);
        }

        void Abanico(Vector3 pie, bool freno)
        {
            // Dos grupos rasantes. El centro despejado conserva la lectura del gato y del pecho del jefe.
            int porLado = baja ? 2 : 4;
            for (int signo = -1; signo <= 1; signo += 2)
                for (int i = 0; i < porLado; i++)
                {
                    float t = (i+.5f)/porLado;
                    Vector3 costado = signo*lateral;
                    Vector3 origen = pie+costado*(.40f+.10f*t)+Vector3.up*(.12f+.14f*t);
                    Vector3 abanico = costado*(.95f+1.4f*t) + direccion*((freno ? 1f : -1f)*(2.90f-1.95f*t));
                    Color arcilla = Color.Lerp(new Color(.61f,.44f,.41f,.86f),new Color(.94f,.79f,.62f,.94f),t);
                    float giro = i*52f+signo*28f;
                    float vida = freno ? .71f : 1f;
                    Emitir(polvo,origen,abanico+Vector3.up*(.36f+.40f*t),arcilla,vida*(.35f+.16f*t),.75f+.35f*t,giro);
                    Emitir(corteza,origen,abanico*1.32f+Vector3.up*(1.08f+1.18f*t),
                           new Color(.69f,.46f,.29f),vida*(.36f+.12f*t),.24f+.08f*t,90f+giro);
                    Emitir(savia,origen,abanico*.78f+Vector3.up*(1.32f+1.20f*t),
                           Color.Lerp(tono,Color.white,.37f),vida*(.29f+.12f*t),.16f+.13f*t,31f+giro);
                }
        }

        static void Emitir(ParticleSystem sistema, Vector3 posicion, Vector3 velocidad, Color color,
                           float vida, float talla, float giro)
        {
            var particula = new ParticleSystem.EmitParams
            {
                position=posicion, velocity=velocidad, startColor=color, startLifetime=vida, startSize=talla, rotation=giro
            };
            sistema.Emit(particula,1);
        }

        internal void Cancelar()
        {
            if (!raiz || !raiz.gameObject.activeSelf) return;
            if (polvo) polvo.Stop(false,ParticleSystemStopBehavior.StopEmittingAndClear);
            if (corteza) corteza.Stop(false,ParticleSystemStopBehavior.StopEmittingAndClear);
            if (savia) savia.Stop(false,ParticleSystemStopBehavior.StopEmittingAndClear);
            raiz.gameObject.SetActive(false);
        }
    }
}
