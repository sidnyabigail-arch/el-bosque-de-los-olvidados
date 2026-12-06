using ElBosque.Core;
using ElBosque.Vfx;
using UnityEngine;
using UnityEngine.Rendering;

namespace ElBosque.Combat
{
    /// <summary>Las grietas pertenecen a la pista. Cada tramo se abre y enfría con el mismo frente que usa el daño.</summary>
    internal sealed class GrietasDelEmbate
    {
        const float Radio = .45f, Retraso = .12f, Calor = 2.25f, Ceniza = .38f, EntreQuemaduras = 1.1f;
        static readonly int Longitud = Shader.PropertyToID("_Longitud"), Ancho = Shader.PropertyToID("_Radio"),
            Frente = Shader.PropertyToID("_Frente"), Cierre = Shader.PropertyToID("_Cierre"),
            Presencia = Shader.PropertyToID("_Presencia"), Serena = Shader.PropertyToID("_Serena");
        // La orden más corta ocupa más de un segundo. Cuatro ranuras cubren todo el intervalo hasta la ceniza.
        readonly Trazo[] trazos = new Trazo[4];
        readonly Mesh losas;
        readonly ParticleSystem chispas;
        readonly Light reflejo;
        readonly Health gato;
        float proximoDano;
        int turno;

        internal GrietasDelEmbate(Transform jefe, Health objetivo)
        {
            gato = objetivo;
            var material = Resources.Load<Material>("Conservador/GrietaCandenteEmbate");
            var plano = Resources.GetBuiltinResource<Mesh>("Quad.fbx");
            losas = BordesDeLaGrieta.CrearMalla();
            var piedra = Resources.Load<Material>("Conservador/BordesDeLaGrieta");
            for (int i = 0; i < trazos.Length; i++)
                trazos[i] = new Trazo(jefe, material, plano, piedra, losas);

            var capas = new VfxLibrary.Builder(VfxKey.PolvoFrenada, jefe, VfxAssets.Shared);
            chispas = capas.Layer("Ascuas de la grieta", false, VfxShape.Esquirla, 1f, 32);
            capas.Look(chispas, AnimationCurve.Linear(0f, -.12f, 1f, .26f), .12f, .28f, .60f);
            capas.Fade(chispas, .48f);
            var main = chispas.main;
            main.loop = true;
            var emision = chispas.emission;
            emision.enabled = false;

            var luz = new GameObject("Resplandor de savia del Embate");
            luz.transform.SetParent(jefe, false);
            reflejo = luz.AddComponent<Light>();
            reflejo.type = LightType.Point;
            reflejo.color = new Color(1f, .36f, .085f);
            reflejo.range = 2.4f;
            reflejo.shadows = LightShadows.None;
            reflejo.enabled = false;
        }

        internal void Abrir(Vector3 salida, Vector3 llegada, float duracion, float alPartir)
        {
            bool baja = GameSettings.GraphicsQuality == GameSettings.GraphicsLevel.Low;
            bool reducida = ElBosque.Vfx.Vfx.ReducedMotion;
            var r = trazos[turno];
            turno = (turno + 1) % trazos.Length;
            r.Iniciar(salida, llegada, duracion, alPartir, baja, reducida);
            if (!reducida && !chispas.isPlaying) chispas.Play(false);
        }

        internal void ProtegerTrasImpacto() => proximoDano = Time.time + EntreQuemaduras;

        internal void Avanzar()
        {
            Trazo tocado = null, iluminado = null;
            Vector3 pie = gato.transform.position;
            for (int i = 0; i < trazos.Length; i++)
            {
                var trazo = trazos[i];
                if (!trazo.Activo) continue;
                trazo.Avanzar(Time.time, chispas);
                if (!trazo.Caliente) continue;
                if (trazo.Contiene(pie)) tocado = trazo;
                if (!trazo.Baja && !trazo.Reducida && (iluminado == null || trazo.Partida > iluminado.Partida))
                    iluminado = trazo;
            }
            reflejo.enabled = iluminado != null;
            if (iluminado != null)
            {
                reflejo.transform.position = iluminado.PuntoDeLuz + Vector3.up * .38f;
                reflejo.intensity = iluminado.IntensidadLuz;
            }
            if (tocado == null || Time.time < proximoDano || gato.ProtectionRemaining > 0f) return;
            int antes = gato.HitsTaken;
            gato.TakeHit(new Hit { Source = tocado.Objeto, Amount = 1, Point = pie + Vector3.up * .12f,
                HasPoint = true, Direction = Vector3.up });
            if (gato.HitsTaken > antes) ProtegerTrasImpacto();
        }

        internal void Cancelar()
        {
            foreach (var t in trazos) t.Apagar();
            if (reflejo) reflejo.enabled = false;
            if (chispas && chispas.isPlaying) chispas.Stop(false, ParticleSystemStopBehavior.StopEmittingAndClear);
            proximoDano = 0f;
        }

        internal void Liberar()
        {
            if (losas) Object.Destroy(losas);
        }

        sealed class Trazo
        {
            readonly Transform soporte;
            readonly MeshRenderer lecho, cantos;
            readonly MaterialPropertyBlock dibujo = new MaterialPropertyBlock();
            Vector3 salida, rumbo, lado;
            float largo, duracion, cabeza, cola, proximaAscua;
            int ascua;

            internal bool Activo { get; private set; }
            internal bool Caliente => Activo && cabeza >= 0f && cola <= cabeza;
            internal bool Baja { get; private set; }
            internal bool Reducida { get; private set; }
            internal float Partida { get; private set; }
            internal GameObject Objeto => lecho.gameObject;
            internal Vector3 PuntoDeLuz => salida + rumbo * Mathf.Lerp(Mathf.Max(0f, cola), cabeza, .83f);
            internal float IntensidadLuz => 2.2f * Mathf.Clamp01((cabeza - Mathf.Max(0f,cola)) / .8f);

            internal Trazo(Transform jefe, Material material, Mesh plano, Material piedra, Mesh losas)
            {
                var objeto = new GameObject("Grieta candente del Embate");
                soporte = objeto.transform;
                soporte.SetParent(jefe, false);
                lecho = Dibujar(objeto, plano, material);
                var orilla = new GameObject("Losas levantadas por el Embate");
                orilla.transform.SetParent(soporte, false);
                cantos = Dibujar(orilla, losas, piedra);
            }

            static MeshRenderer Dibujar(GameObject objeto, Mesh malla, Material material)
            {
                objeto.AddComponent<MeshFilter>().sharedMesh = malla;
                var render = objeto.AddComponent<MeshRenderer>();
                render.sharedMaterial = material;
                render.shadowCastingMode = ShadowCastingMode.Off;
                render.receiveShadows = false;
                render.lightProbeUsage = LightProbeUsage.Off;
                render.reflectionProbeUsage = ReflectionProbeUsage.Off;
                render.motionVectorGenerationMode = MotionVectorGenerationMode.ForceNoMotion;
                render.enabled = false;
                return render;
            }

            internal void Iniciar(Vector3 origen, Vector3 fin, float viaje, float alPartir, bool baja, bool reducida)
            {
                salida = origen;
                largo = Vector3.Distance(origen, fin);
                rumbo = (fin - origen).normalized;
                lado = Vector3.Cross(Vector3.up, rumbo);
                Partida = alPartir;
                duracion = viaje;
                Activo = true;
                Baja = baja;
                Reducida = reducida;
                cabeza = cola = -1f;
                ascua = 0;
                proximaAscua = Partida + Retraso + .05f;
                dibujo.SetFloat(Longitud, largo);
                dibujo.SetFloat(Ancho, Radio);
                dibujo.SetFloat(Serena, reducida ? 1f : 0f);
                lecho.localBounds = cantos.localBounds = new Bounds(new Vector3(0f, .18f, largo * .5f),
                    new Vector3(2.85f, 1.10f, largo + 2.65f));
                lecho.enabled = cantos.enabled = false;
            }

            float Distancia(float tiempo) => largo * EmbateConservador.DistanciaNormalizada(Mathf.Clamp01(tiempo / duracion));

            internal void Avanzar(float ahora, ParticleSystem brasas)
            {
                float edad = ahora - Partida - Retraso;
                if (edad < 0f) return;
                float fria = edad - Calor - duracion;
                if (fria >= Ceniza) { Apagar(); return; }
                // El jefe puede emprender otra orden mientras la grieta anterior sigue en el mundo.
                soporte.SetPositionAndRotation(salida + Vector3.up * .060f, Quaternion.LookRotation(rumbo));
                cabeza = Distancia(edad);
                cola = edad <= Calor ? -1f : fria >= 0f ? largo + Radio + .1f : Distancia(edad - Calor);
                dibujo.SetFloat(Frente, cabeza);
                dibujo.SetFloat(Cierre, cola);
                dibujo.SetFloat(Presencia, 1f - Mathf.Clamp01(fria / Ceniza));
                lecho.SetPropertyBlock(dibujo);
                cantos.SetPropertyBlock(dibujo);
                lecho.enabled = cantos.enabled = true;
                if (Reducida || !Caliente || ahora < proximaAscua || cabeza < .12f) return;
                proximaAscua = ahora + (Baja ? .22f : .10f);
                float n = Mathf.Repeat(.63f + ++ascua * .618034f, 1f);
                float desde = Mathf.Max(0f, cola);
                float avance = Mathf.Lerp(desde, cabeza, n);
                float cruzado = Mathf.Sin(ascua * 4.13f);
                Seccion(avance, out float centro, out float radio);
                var particula = new ParticleSystem.EmitParams {
                    position = salida + rumbo * avance + lado * (centro + radio * .6f * cruzado) + Vector3.up * .09f,
                    velocity = lado * (.28f * cruzado) + Vector3.up * (.76f + .57f*n),
                    startSize = .11f + .10f * n, startLifetime = .42f + .20f * n,
                    startColor = Color.Lerp(new Color(1f,.37f,.08f), new Color(1f,.86f,.46f), n), rotation = ascua * 61f
                };
                brasas.Emit(particula, 1);
            }

            void Seccion(float z, out float centro, out float radio)
            {
                // Usar la misma sección en el lecho, las losas y el contacto bajo los pies.
                float e = Mathf.SmoothStep(0f, 1f, Mathf.Min(z, largo - z) / .65f);
                centro = e * (.16f * Mathf.Sin(1.73f*z) + .075f * Mathf.Sin(3.45f*z + .65f));
                radio = Radio * (.68f + .32f*e) + e * (.060f * Mathf.Sin(1.93f*z + .4f) + .034f * Mathf.Sin(4.51f*z - .8f));
            }

            internal bool Contiene(Vector3 pie)
            {
                Vector3 delta = pie - salida;
                if (delta.y < -.30f || delta.y > .42f) return false;
                float axial = Mathf.Clamp(Vector3.Dot(delta, rumbo), Mathf.Max(0f, cola), cabeza);
                Seccion(axial, out float centro, out float radio);
                float x = Vector3.Dot(delta, lado) - centro;
                float z = Vector3.Dot(delta, rumbo) - axial;
                return x*x + z*z <= radio*radio;
            }

            internal void Apagar()
            {
                Activo = false;
                if (lecho) lecho.enabled = false;
                if (cantos) cantos.enabled = false;
            }
        }
    }
}
