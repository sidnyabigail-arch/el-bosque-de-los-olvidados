using ElBosque.Combat;
using UnityEngine;
using UnityEngine.UIElements;

namespace ElBosque.UI
{
    internal sealed class MuescasDeSujecion : VisualElement
    {
        readonly Corteza defensa;
        readonly int numero;
        readonly VisualElement aviso;
        MuescasDeSujecion segunda;
        int mostradas = -1;
        int ladoVertical;

        internal MuescasDeSujecion(Corteza defensa, int numero)
        {
            this.defensa = defensa;
            this.numero = numero;
            name = "sujecion-" + numero;
            pickingMode = PickingMode.Ignore;
            AddToClassList("sujecion");
            for (int i = 0; i < defensa.Health.Max; i++)
            {
                var muesca = new VisualElement { pickingMode = PickingMode.Ignore };
                muesca.AddToClassList("sujecion__muesca");
                Add(muesca);
            }

            // Banderín fuera de la tira. La posición absoluta conserva las dimensiones de la salud.
            aviso = new VisualElement { name = "aviso-corteza-" + numero, pickingMode = PickingMode.Ignore };
            aviso.style.position = Position.Absolute;
            aviso.style.right = Length.Percent(100);
            aviso.style.top = -2;
            aviso.style.width = 17;
            aviso.style.height = 17;
            aviso.generateVisualContent += DibujarAviso;
            aviso.AddToClassList("hidden");
            Add(aviso);
        }

        static void DibujarAviso(MeshGenerationContext context)
        {
            var p = context.painter2D;
            p.fillColor = new Color32(40, 29, 41, 255);
            p.strokeColor = new Color32(255, 202, 77, 255);
            p.lineWidth = 2f;
            p.BeginPath();
            p.MoveTo(new Vector2(2, 2));
            p.LineTo(new Vector2(8, 2));
            p.LineTo(new Vector2(15, 8.5f));
            p.LineTo(new Vector2(8, 15));
            p.LineTo(new Vector2(2, 15));
            p.ClosePath();
            p.Fill();
            p.Stroke();
            p.BeginPath();
            p.MoveTo(new Vector2(5, 5));
            p.LineTo(new Vector2(9, 8.5f));
            p.LineTo(new Vector2(5, 12));
            p.Stroke();
        }

        internal void Situar(Camera camara, bool enCombate)
        {
            // HudView llama a ambas filas en orden. La primera proyecta el mismo fotograma para las dos.
            if (numero == 2) return;
            segunda ??= parent?.Q<MuescasDeSujecion>("sujecion-2");
            bool visible = Proyectar(camara, enCombate, out var a);
            Vector2 b = default;
            bool otraVisible = segunda != null && segunda.Proyectar(camara, enCombate, out b);
            if (visible && otraVisible)
            {
                float dx = Mathf.Abs(a.x - b.x);
                float dy = a.y - b.y;
                // Ancho real de ambas tiras y espacio para el banderín en el extremo.
                float ancho = (Ancho() + segunda.Ancho()) * .5f + 18f;
                if (dx > ancho + 5f || Mathf.Abs(dy) > 26f)
                    ladoVertical = 0;
                if (dx < ancho && Mathf.Abs(dy) < 20f && ladoVertical == 0)
                    ladoVertical = dy <= 0f ? -1 : 1;
                if (ladoVertical != 0)
                {
                    float hueco = Mathf.Max(0f, (20f - dy * ladoVertical) * .5f);
                    float mezcla = Mathf.Clamp01((ancho + 5f - dx) / 5f);
                    a.y += ladoVertical * hueco * mezcla;
                    b.y -= ladoVertical * hueco * mezcla;
                }
            }
            else ladoVertical = 0;
            if (visible) Colocar(a);
            if (otraVisible) segunda.Colocar(b);
        }

        float Ancho() => layout.width > 0f ? layout.width : defensa.Health.Max * 11f + 8f;

        bool Proyectar(Camera camara, bool enCombate, out Vector2 posicion)
        {
            posicion = default;
            bool visible = enCombate && defensa && defensa.isActiveAndEnabled && !defensa.IsDisarmed;
            if (visible)
            {
                var punto = defensa.PuntoSobreElSello + camara.transform.up * .34f;
                Vector3 v = camara.WorldToViewportPoint(punto);
                visible = v.z > 0f && v.x >= 0f && v.x <= 1f && v.y >= 0f && v.y <= 1f;
                // El aviso del ataque se lee también bajo el alero. Fuera del aviso se mantiene la oclusión original.
                if (visible && defensa.Current != Corteza.State.Windup)
                {
                    var rayo = camara.ViewportPointToRay(v);
                    visible = !Physics.Linecast(rayo.origin, punto, out var golpe, Physics.DefaultRaycastLayers,
                        QueryTriggerInteraction.Ignore) || golpe.transform.IsChildOf(defensa.transform);
                }
                if (visible) posicion = RuntimePanelUtils.CameraTransformWorldToPanel(panel, punto, camara);
            }
            EnableInClassList("hidden", !visible);
            aviso.EnableInClassList("hidden", !visible || defensa.Current != Corteza.State.Windup);
            return visible;
        }

        void Colocar(Vector2 posicion)
        {
            style.left = posicion.x;
            style.top = posicion.y;
            int restantes = defensa.Health.Current;
            if (mostradas == restantes) return;
            mostradas = restantes;
            for (int i = 0; i < defensa.Health.Max; i++)
                this[i].EnableInClassList("sujecion__muesca--rota", i >= restantes);
        }
    }
}
