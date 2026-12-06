using ElBosque.Vfx;
using UnityEngine;
using UnityEngine.Rendering;

namespace ElBosque.Combat
{
    // Una marca sobre la guardiana que lleva el turno y dos huellas cortas a los pies del gato.
    // Se dibujan en el mundo, con profundidad y borde de tinta para conservar el contraste sobre el porche.
    internal sealed class GuiaDelSelloNocturno
    {
        static readonly Color Tinta = new Color(.09f,.04f,.11f);
        static readonly Color Marfil = new Color(.97f,.84f,.59f);
        static readonly Color Menta = new Color(.38f,1f,.81f);
        readonly Transform grupo, sello, huellas, arco;
        readonly LineRenderer caraSello;
        readonly MaterialPropertyBlock papel = new MaterialPropertyBlock();

        internal GuiaDelSelloNocturno(Transform encuentro)
        {
            grupo = Hijo("Señales de la defensa del porche", encuentro);
            sello = Hijo("Sello de la Corteza que avanza", grupo);
            huellas = Hijo("Pasos hacia el sello", grupo);
            papel.SetTexture("_MainTex", Texture2D.whiteTexture);
            papel.SetTexture("_BaseMap", Texture2D.whiteTexture);
            var rombo = new[] { new Vector3(0,-.14f,0), new Vector3(.105f,0,0), new Vector3(0,.14f,0), new Vector3(-.105f,0,0) };
            caraSello = Trazar(sello, rombo, true, Vector3.back * .009f);
            for (int i=0; i<2; i++)
            {
                float z=.74f+i*.50f;
                Trazar(huellas, new[] {new Vector3(-.13f,0,z), new Vector3(0,0,z+.20f), new Vector3(.13f,0,z)}, false, Vector3.up * .012f);
            }
            // Borde de alcance por el lado del gato. Solo se pinta durante su oportunidad de zarpazo.
            arco = Hijo("Borde del alcance del zarpazo", grupo);
            var curva = new Vector3[11];
            for (int i=0; i<curva.Length; i++)
                curva[i] = Quaternion.Euler(0f, Mathf.Lerp(-44f,44f,i/(curva.Length-1f)), 0f) * Vector3.forward;
            var trazo = Trazar(arco, curva, false, Vector3.up * .012f);
            trazo.startColor = trazo.endColor = Menta;
            grupo.gameObject.SetActive(false);
        }

        static Transform Hijo(string nombre, Transform padre)
        {
            var hijo = new GameObject(nombre).transform;
            hijo.SetParent(padre, false);
            return hijo;
        }

        LineRenderer Trazar(Transform marco, Vector3[] vertices, bool cerrar, Vector3 delante)
        {
            LineRenderer Capa(string nombre, Color tinte, float ancho, Vector3 margen, int orden)
            {
                var t = Hijo(nombre, marco);
                t.localPosition = margen;
                var linea = t.gameObject.AddComponent<LineRenderer>();
                linea.useWorldSpace = false;
                linea.loop = cerrar;
                linea.numCornerVertices = 3;
                linea.numCapVertices = 2;
                linea.widthMultiplier = ancho;
                linea.positionCount = vertices.Length;
                linea.SetPositions(vertices);
                linea.startColor = linea.endColor = tinte;
                linea.sharedMaterial = VfxAssets.Shared.Material;
                linea.SetPropertyBlock(papel);
                linea.shadowCastingMode = ShadowCastingMode.Off;
                linea.receiveShadows = false;
                linea.sortingOrder = orden;
                return linea;
            }
            Capa("Tinta", Tinta, .073f, Vector3.zero, 0);
            return Capa("Trazo", Marfil, .035f, delante, 1);
        }

        internal void Ocultar() { if (grupo.gameObject.activeSelf) grupo.gameObject.SetActive(false); }

        internal void Situar(Transform gato, Transform camara, Corteza defensa, Vector3 destino)
        {
            if (!grupo.gameObject.activeSelf) grupo.gameObject.SetActive(true);
            if (sello.gameObject.activeSelf != (defensa != null)) sello.gameObject.SetActive(defensa != null);
            if (defensa)
            {
                sello.SetPositionAndRotation(defensa.PuntoSobreElSello,camara.rotation);
                caraSello.startColor = caraSello.endColor = defensa.SelloExpuesto ? Menta : Marfil;
            }
            Vector3 paso = Vector3.ProjectOnPlane(destino-gato.position, Vector3.up);
            bool abierto = defensa && defensa.SelloExpuesto && paso.sqrMagnitude > .0001f;
            if (arco.gameObject.activeSelf != abierto) arco.gameObject.SetActive(abierto);
            if (abierto)
            {
                arco.SetPositionAndRotation(defensa.transform.position + Vector3.up * .068f, Quaternion.LookRotation(-paso));
                arco.localScale = new Vector3(defensa.RadioDeZarpazo, 1f, defensa.RadioDeZarpazo);
            }
            bool acercarse = paso.sqrMagnitude > 1.65f*1.65f && (!defensa || (defensa.Current != Corteza.State.Windup && defensa.Current != Corteza.State.Strike));
            if (huellas.gameObject.activeSelf != acercarse) huellas.gameObject.SetActive(acercarse);
            if (acercarse) huellas.SetPositionAndRotation(gato.position + Vector3.up * .085f,Quaternion.LookRotation(paso));
        }
    }
}
