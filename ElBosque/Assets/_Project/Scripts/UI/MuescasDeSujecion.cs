using ElBosque.Combat;
using UnityEngine;
using UnityEngine.UIElements;

namespace ElBosque.UI
{
    // El farol y el desenfoque se componen antes que estas señales. Cada fila conserva
    // el cuerpo al que pertenece durante el relevo de las dos guardianas del porche.
    internal sealed class MuescasDeSujecion : VisualElement
    {
        readonly Corteza defensa;
        int mostradas = -1;

        internal MuescasDeSujecion(Corteza defensa, int numero)
        {
            this.defensa = defensa;
            name = "sujecion-" + numero;
            pickingMode = PickingMode.Ignore;
            AddToClassList("sujecion");
            for (int i = 0; i < defensa.Health.Max; i++)
            {
                var muesca = new VisualElement { pickingMode = PickingMode.Ignore };
                muesca.AddToClassList("sujecion__muesca");
                Add(muesca);
            }
        }

        internal void Situar(Camera camara, bool enCombate)
        {
            bool visible = enCombate && defensa && defensa.isActiveAndEnabled && !defensa.IsDisarmed;
            Vector3 punto = default;
            if (visible)
            {
                punto = defensa.PuntoSobreElSello + camara.transform.up * .34f;
                Vector3 pantalla = camara.WorldToViewportPoint(punto);
                visible = pantalla.z > 0f && pantalla.x >= 0f && pantalla.x <= 1f && pantalla.y >= 0f && pantalla.y <= 1f;
                if (visible)
                {
                    Ray rayo = camara.ViewportPointToRay(pantalla);
                    visible = !Physics.Linecast(rayo.origin, punto, out RaycastHit golpe, Physics.DefaultRaycastLayers,
                        QueryTriggerInteraction.Ignore) || golpe.transform.IsChildOf(defensa.transform);
                }
            }
            EnableInClassList("hidden", !visible);
            if (!visible) return;
            Vector2 posicion = RuntimePanelUtils.CameraTransformWorldToPanel(panel, punto, camara);
            style.left = posicion.x;
            style.top = posicion.y;
            int restantes = defensa.Health.Current;
            if (mostradas == restantes) return;
            mostradas = restantes;
            for (int i = 0; i < childCount; i++) this[i].EnableInClassList("sujecion__muesca--rota", i >= restantes);
        }
    }
}
