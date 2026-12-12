using ElBosque.Cameras;
using ElBosque.Core;
using ElBosque.Mission;
using UnityEngine;
using ElBosque.UI;
using UnityEngine.UIElements;

namespace ElBosque.Interaction
{
    /// <summary>C02.06. Se levanta el mismo pliego de la mesa sin apartar al gato.
    /// La placa conserva la casa durante la ausencia de sus dos habitantes.</summary>
    [DefaultExecutionOrder(180)]
    [RequireComponent(typeof(InspectionPoint), typeof(MeshRenderer))]
    public sealed class MoraMapReading : MonoBehaviour
    {
        public const string Id = "valdara.mapa_de_la_plaza";
        [SerializeField] CameraDirector director;
        [SerializeField] Texture2D unnamed;

        InspectionPoint point;
        MeshRenderer sheet;
        VisualElement shade;
        Image page;
        MaterialPropertyBlock ink;
        static readonly int BaseMap = Shader.PropertyToID("_BaseMap");
        float amount;
        bool? hiddenNames;

        void Awake()
        {
            point = GetComponent<InspectionPoint>();
            sheet = GetComponent<MeshRenderer>();
            ink = new MaterialPropertyBlock();
        }

        void OnEnable()
        {
            hiddenNames = null;
            RefreshInk();
        }

        void RefreshInk()
        {
            bool hidden = GameState.Reached("pip_desplazado") && !GameState.Reached(HeartJourney.Restored);
            if (hiddenNames == hidden) return;
            hiddenNames = hidden;
            sheet.GetPropertyBlock(ink);
            ink.SetTexture(BaseMap, hidden ? unnamed : sheet.sharedMaterial.GetTexture(BaseMap));
            sheet.SetPropertyBlock(ink);
            if (page != null) page.image = ink.GetTexture(BaseMap);
        }

        // La geometría de la mesa sigue en el mundo y en el corto. Al acercar la hoja para leer,
        // presentar la misma tinta después de la profundidad de campo y el resplandor del amanecer.
        bool PreparePage()
        {
            if (shade?.panel != null) return true;
            var hud = FindAnyObjectByType<HudView>();
            if (!hud || hud.Root == null) return false;
            if (shade == null)
            {
                shade = new VisualElement { name = "lecturaMapaMora", pickingMode = PickingMode.Ignore };
                shade.style.position = Position.Absolute;
                shade.style.left = shade.style.top = shade.style.right = shade.style.bottom = 0;
                shade.style.backgroundColor = new Color(.025f, .018f, .01f, .52f);
                shade.style.alignItems = Align.Center;
                shade.style.justifyContent = Justify.Center;
                page = new Image { image = ink.GetTexture(BaseMap), scaleMode = ScaleMode.StretchToFill,
                    pickingMode = PickingMode.Ignore };
                shade.Add(page);
                shade.RegisterCallback<GeometryChangedEvent>(e =>
                {
                    // Las dos hojas originales son de 1000 × 740 antes de la importación.
                    float w = Mathf.Min(e.newRect.width * .92f, e.newRect.height * .81f / .74f);
                    page.style.width = w;
                    page.style.height = w * .74f;
                    page.style.marginBottom = e.newRect.height * .055f;
                });
            }
            hud.Root.Insert(0, shade);
            return true;
        }

        void LateUpdate()
        {
            RefreshInk();
            bool reading = director.ActiveInspection == point;
            if (!reading && amount <= 0f) return;
            if (reading && !PreparePage()) return;
            float goal = reading ? 1f : 0f;
            amount = Vfx.Vfx.ReducedMotion ? goal : Mathf.MoveTowards(amount, goal, Time.unscaledDeltaTime / (reading ? .24f : .14f));
            float ease = Mathf.SmoothStep(0f, 1f, amount);
            if (shade == null) return;
            shade.style.opacity = ease;
            page.style.scale = new Scale(Vector3.one * (.88f + .12f * ease));
            if (amount <= 0f) shade.RemoveFromHierarchy();
        }

        void OnDisable()
        {
            amount = 0f;
            shade?.RemoveFromHierarchy();
        }
    }
}
