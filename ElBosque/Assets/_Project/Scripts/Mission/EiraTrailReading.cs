using ElBosque.Cameras;
using ElBosque.Core;
using ElBosque.Interaction;
using ElBosque.UI;
using UnityEngine;
using UnityEngine.UIElements;

namespace ElBosque.Mission
{
    /// <summary>La ficha y el dibujo que Mora deja juntos tras cotejar la bobina.</summary>
    public sealed class EiraTrailReading : InspectionPoint
    {
        public const string Id = "valdara.eira.ficha_de_guardia";
        MeshRenderer paper;
        CameraDirector cameraDirector;
        Texture2D ink;
        VisualElement shade;

        public static void Install(SwampInvestigation region)
        {
            var world = region.transform.parent;
            var desk = world.Find("Plaza/Mesa_Mapas");
            if (!desk || desk.GetComponentInChildren<EiraTrailReading>(true)) return;
            var map = world.GetComponentInChildren<MoraMapReading>(true);
            var texture = Resources.Load<Texture2D>("FichaDeGuardiaEira");
            if (!map || !texture) return;

            // El extremo sur da al fonógrafo. El mapa abierto ocupa el centro de la mesa.
            var sheet = new GameObject("Dibujo y ficha de guardia de Eira");
            sheet.transform.SetParent(desk, false);
            sheet.transform.localPosition = new Vector3(.49f, .585f, -.18f);
            sheet.transform.localRotation = Quaternion.Euler(79f, 90f, 0f);
            sheet.transform.localScale = new Vector3(.33f, .183f, 1f);
            sheet.AddComponent<MeshFilter>().sharedMesh = map.GetComponent<MeshFilter>().sharedMesh;
            var render = sheet.AddComponent<MeshRenderer>();
            render.sharedMaterial = map.GetComponent<MeshRenderer>().sharedMaterial;
            render.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
            var block = new MaterialPropertyBlock();
            block.SetTexture("_BaseMap", texture);
            render.SetPropertyBlock(block);

            var stand = new GameObject("Borde sur para leer la ficha").transform;
            stand.SetParent(desk, false);
            stand.localPosition = new Vector3(.93f, .02f, -.42f);
            stand.rotation = Quaternion.LookRotation(Vector3.ProjectOnPlane(sheet.transform.position - stand.position, Vector3.up));
            var reading = sheet.AddComponent<EiraTrailReading>();
            reading.ConfigureInterior(Id, "el dibujo y la ficha de Eira", "Dos figuras junto al poste", "", stand, sheet.transform);
            reading.SetRuntimePriority(1);
            reading.paper = render;
            reading.cameraDirector = FindAnyObjectByType<CameraDirector>();
            reading.ink = texture;
            render.enabled = GameState.Reached(EiraExpedition.Trail);
        }

        public override Vector3 InteractionPoint => transform.position + Vector3.up * .07f;

        public override Availability GetAvailability(Interactor actor, out string reason)
        {
            reason = null;
            if (!GameState.Reached(EiraExpedition.Trail)) return Availability.Hidden;
            return base.GetAvailability(actor, out reason);
        }

        void LateUpdate()
        {
            paper.enabled = GameState.Reached(EiraExpedition.Trail);
            if (cameraDirector.ActiveInspection != this)
            {
                shade?.RemoveFromHierarchy();
                return;
            }
            if (shade?.panel != null) return;
            var hud = FindAnyObjectByType<HudView>();
            if (!hud || hud.Root == null) return;
            if (shade == null)
            {
                shade = new VisualElement { pickingMode = PickingMode.Ignore };
                shade.style.position = Position.Absolute;
                shade.style.top = shade.style.left = shade.style.right = shade.style.bottom = 0;
                shade.style.alignItems = Align.Center;
                shade.style.justifyContent = Justify.Center;
                shade.style.backgroundColor = new Color(.06f,.04f,.03f,.65f);
                var page = new Image { name = "laminaDeEira", image = ink, scaleMode = ScaleMode.ScaleToFit, pickingMode = PickingMode.Ignore };
                page.style.width = Length.Percent(88);
                page.style.height = Length.Percent(72);
                shade.Add(page);
            }
            hud.Root.Insert(0, shade);
        }

        protected override void OnDisable()
        {
            shade?.RemoveFromHierarchy();
            base.OnDisable();
        }
    }
}
