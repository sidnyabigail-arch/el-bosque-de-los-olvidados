using ElBosque.Core;
using ElBosque.Vfx;
using UnityEngine;
using UnityEngine.Rendering;

namespace ElBosque.Combat
{
    /// <summary>La posición del anillo queda fijada al anunciarlo. Las paredes sólo se cierran alrededor de una presa.</summary>
    internal sealed class CarcelDeRaices
    {
        internal const float Radio = 1.72f;
        const float RadioCaptura = 1.53f, Permanencia = 1.72f, Retirada = .33f;
        const int Lados = 16;
        readonly Transform raiz;
        readonly SkinnedMeshRenderer madera;
        readonly MeshRenderer grieta;
        readonly GameObject muro;
        readonly ParticleSystem polvo, ascuas;
        readonly int enterrar, apretar, vena;
        readonly MaterialPropertyBlock propiedades = new MaterialPropertyBlock();
        bool resuelta, huboCaptura, baja, reducida;
        Color tono;

        internal bool Capturado { get; private set; }

        internal CarcelDeRaices(Transform grupo, GameObject escultura, Material suelo)
        {
            raiz = new GameObject("Cárcel de raíces").transform;
            raiz.SetParent(grupo, false);
            var modelo = Object.Instantiate(escultura, raiz, false);
            madera = modelo.GetComponentInChildren<SkinnedMeshRenderer>(true);
            enterrar = madera.sharedMesh.GetBlendShapeIndex("Enterrar");
            apretar = madera.sharedMesh.GetBlendShapeIndex("Apretar");
            vena = System.Array.FindIndex(madera.sharedMaterials, m => m && m.name == "VenaDeSavia");

            var sello = new GameObject("Fractura anular");
            sello.transform.SetParent(raiz, false);
            sello.transform.localRotation = Quaternion.Euler(90f, 0f, 0f);
            sello.transform.localScale = Vector3.one * 4.8f;
            sello.AddComponent<MeshFilter>().sharedMesh = Resources.GetBuiltinResource<Mesh>("Quad.fbx");
            grieta = sello.AddComponent<MeshRenderer>();
            grieta.sharedMaterial = suelo;
            grieta.shadowCastingMode = ShadowCastingMode.Off;
            grieta.receiveShadows = false;

            muro = new GameObject("Pared física del cerco");
            muro.transform.SetParent(raiz, false);
            muro.SetActive(false);
            float medioAngulo = Mathf.PI / Lados;
            float ancho = 2f * Radio * Mathf.Tan(medioAngulo) + .03f;
            for (int i = 0; i < Lados; i++)
            {
                var tramo = new GameObject("Tramo " + (i + 1));
                tramo.layer = Physics.IgnoreRaycastLayer;
                tramo.transform.SetParent(muro.transform, false);
                var giro = Quaternion.Euler(0f, 360f * i / Lados, 0f);
                tramo.transform.SetLocalPositionAndRotation(giro * Vector3.forward * Radio, giro);
                var pared = tramo.AddComponent<BoxCollider>();
                pared.center = Vector3.up * .72f;
                pared.size = new Vector3(ancho, 1.56f, .10f);
            }

            var b = new VfxLibrary.Builder(VfxKey.CortezaRaizSale, raiz, VfxAssets.Shared);
            polvo = b.Layer("Tierra desplazada por el cerco", false, VfxShape.Voluta, 1f, 32);
            b.Cells(polvo,VfxShape.Voluta,VfxShape.Voluta2);
            b.Look(polvo, AnimationCurve.EaseInOut(0f, -.17f, 1f, .74f), .2f, .76f, 0f, .016f);
            b.SizeOverLife(polvo, AnimationCurve.EaseInOut(0f, .6f, 1f, 1.52f));
            b.Alpha(polvo,0f,.7f,.2f,.88f,1f,0f);
            ascuas = b.Layer("Savia en los nudos del cerco", false, VfxShape.Esquirla, 1f, 24);
            b.Look(ascuas, AnimationCurve.Linear(0f, -.15f, 1f, .24f), .18f, .22f, .70f);
            b.Fade(ascuas,.50f);
            var gravedad = ascuas.main;
            gravedad.gravityModifier = .44f;
            ConfigurarEmision(polvo);
            ConfigurarEmision(ascuas);
            raiz.gameObject.SetActive(false);
        }

        static void ConfigurarEmision(ParticleSystem sistema)
        {
            var main = sistema.main;
            main.loop = true;
            var emision = sistema.emission;
            emision.enabled = false;
        }

        internal void Iniciar(Color color)
        {
            tono = color;
            resuelta = huboCaptura = Capturado = false;
            reducida = ElBosque.Vfx.Vfx.ReducedMotion;
            baja = GameSettings.GraphicsQuality == GameSettings.GraphicsLevel.Low;
            propiedades.SetColor("_BaseColor", tono);
            propiedades.SetFloat("_Pulso", reducida ? .25f : 1f);
            muro.SetActive(false);
            madera.SetBlendShapeWeight(enterrar, 100f);
            madera.SetBlendShapeWeight(apretar, 0f);
            raiz.gameObject.SetActive(true);
            if (!reducida)
            {
                polvo.Play(false);
                ascuas.Play(false);
            }
        }

        internal bool Avanzar(float tiempo, float aviso, Vector3 pie)
        {
            float edad = tiempo - aviso;
            float progreso = Mathf.Clamp01(tiempo / aviso);
            if (!resuelta && edad >= 0f)
            {
                var local = raiz.InverseTransformPoint(pie);
                huboCaptura = local.y > -.45f && local.y < 1.4f &&
                    local.x * local.x + local.z * local.z <= RadioCaptura * RadioCaptura;
                resuelta = true;
                Capturado = huboCaptura;
                muro.SetActive(Capturado);
                if (!reducida) Expulsar();
            }
            float empiezaRetirada = huboCaptura ? Permanencia : .15f;
            if (Capturado && edad >= empiezaRetirada)
            {
                muro.SetActive(false);
                Capturado = false;
            }
            float hundir = Mathf.SmoothStep(0f, 1f, (edad - empiezaRetirada) / Retirada);
            float emerger = Mathf.SmoothStep(0f, 1f, (edad + .13f) / .25f);
            float altura = emerger * (1f - hundir);
            // Durante el aviso sólo asoman los brotes. El cierre y la colisión comparten el mismo reloj.
            madera.enabled = altura > .001f;
            if (madera.enabled)
            {
                madera.SetBlendShapeWeight(enterrar, 100f * (1f - altura));
                float pulso = reducida ? 0f : .19f * Mathf.Sin(edad * 6.3f);
                madera.SetBlendShapeWeight(apretar, (53f + 100f * pulso) * altura);
                if (vena >= 0)
                {
                    propiedades.SetFloat("_EdadBrote", Mathf.Max(0f, edad + .12f));
                    madera.SetPropertyBlock(propiedades, vena);
                }
            }
            propiedades.SetFloat("_Carga", progreso);
            propiedades.SetFloat("_Intensidad", (1f - hundir) * (1f - .65f * emerger));
            grieta.SetPropertyBlock(propiedades);
            return edad >= empiezaRetirada + Retirada;
        }

        void Expulsar()
        {
            int cantidad = baja ? 4 : 8;
            for (int i = 0; i < cantidad; i++)
            {
                float a = i * (2f * Mathf.PI / cantidad);
                Vector3 radial = raiz.TransformDirection(new Vector3(Mathf.Cos(a), 0f, Mathf.Sin(a)));
                Vector3 punto = raiz.position + radial * Radio + Vector3.up * .09f;
                float variante = .5f + .5f * Mathf.Sin(i * 11.8f);
                var p = new ParticleSystem.EmitParams
                {
                    position = punto, velocity = radial * (.66f + variante * .48f) + Vector3.up * .5f,
                    startColor = new Color(.77f,.63f,.50f,.83f), startLifetime = .48f + .18f * variante,
                    startSize = .62f + .23f * variante, rotation = i * 47f
                };
                polvo.Emit(p,1);
                p.velocity = -radial * .56f + Vector3.up * (1.5f + .95f * variante);
                p.startColor = Color.Lerp(tono, Color.white, .26f);
                p.startSize = .10f + .10f * variante;
                ascuas.Emit(p,1);
            }
        }

        internal void Cancelar()
        {
            Capturado = false;
            // Unity puede descargar la huella de la escena antes de desactivar al invocador.
            if (!raiz || !raiz.gameObject.activeSelf) return;
            if (muro) muro.SetActive(false);
            if (polvo) polvo.Stop(false, ParticleSystemStopBehavior.StopEmittingAndClear);
            if (ascuas) ascuas.Stop(false, ParticleSystemStopBehavior.StopEmittingAndClear);
            raiz.gameObject.SetActive(false);
        }
    }
}
