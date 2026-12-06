using ElBosque.Core;
using ElBosque.Dialogue;
using ElBosque.Cameras;
using ElBosque.Interaction;
using ElBosque.Mission;
using ElBosque.Player;
using UnityEngine;
using UnityEngine.UIElements;

namespace ElBosque.UI
{
    /// <summary>Una marca de tinta sobre cada interlocutor con noticias, a tamaño de lectura en las dos cámaras.</summary>
    [DefaultExecutionOrder(210)]
    public class VillageTalkMarkers : MonoBehaviour
    {
        [SerializeField] Talker[] villagers;
        [SerializeField] Camera worldCamera;
        [SerializeField] Interactor interactor;
        const float BadgeWidth = 46f;
        const float BadgeHeight = 60f;
        Label[] labels;
        CapsuleCollider[] bodies;
        VisualElement prompt;
        bool[] news;
        float nextCheck;
        CameraDirector director;

        void OnEnable()
        {
            var root = GetComponent<UIDocument>().rootVisualElement;
            prompt = root.Q("prompt");
            director = worldCamera ? worldCamera.GetComponent<CameraDirector>() : null;
            var assets = PauseMenuAssets.Load();
            labels = new Label[villagers.Length];
            news = new bool[villagers.Length];
            bodies = new CapsuleCollider[villagers.Length];
            nextCheck = 0f;
            for (int i = 0; i < villagers.Length; i++)
            {
                var label = new Label("!") { pickingMode = PickingMode.Ignore };
                label.style.position = Position.Absolute;
                label.style.width = BadgeWidth;
                label.style.height = BadgeHeight;
                label.style.paddingLeft = label.style.paddingRight = 0;
                label.style.paddingTop = label.style.paddingBottom = 0;
                label.style.fontSize = 52;
                label.style.unityTextAlign = TextAnchor.MiddleCenter;
                if (assets != null && assets.titleFont != null)
                    label.style.unityFontDefinition = FontDefinition.FromFont(assets.titleFont);
                Color gold = (Color)new Color32(251, 205, 116, 255);
                label.style.backgroundColor = (Color)new Color32(54, 33, 30, 252);
                label.style.color = (Color)new Color32(255, 231, 169, 255);
                label.style.unityTextOutlineColor = gold;
                label.style.unityTextOutlineWidth = 1.4f;
                label.style.borderTopColor = label.style.borderLeftColor = gold;
                label.style.borderBottomColor = label.style.borderRightColor = (Color)new Color32(197, 142, 72, 255);
                label.style.borderTopWidth = label.style.borderBottomWidth = 2.5f;
                label.style.borderLeftWidth = label.style.borderRightWidth = 2f;
                label.style.borderTopLeftRadius = 19;
                label.style.borderTopRightRadius = 14;
                label.style.borderBottomLeftRadius = 7;
                label.style.borderBottomRightRadius = 20;
                label.style.rotate = new Rotate(new Angle(-6f));
                // Los Talker de Pip y Elio pueden ser hijos: la cápsula del cuerpo sí sigue la altura del personaje.
                var actor = villagers[i] != null ? villagers[i].GetComponentInParent<NpcAnimator>(true) : null;
                if (actor != null) bodies[i] = actor.GetComponent<CapsuleCollider>();
                label.style.display = DisplayStyle.None;
                root.Add(label);
                labels[i] = label;
            }
        }

        void OnDisable()
        {
            if (labels == null) return;
            foreach (var label in labels) label.RemoveFromHierarchy();
        }

        void LateUpdate()
        {
            bool refresh = Time.unscaledTime >= nextCheck;
            if (refresh) nextCheck = Time.unscaledTime + 0.25f;
            bool exploring = interactor.Input.Context == InputContext.Exploration && !Cutscene.AnyPlaying && !Cinematics.Playing
                && !PlazaTestigos.VisionVisible && (!director || director.FadeAlpha < .02f);
            bool nocheDePip = refresh && GameState.HasFlag("noche") && !GameState.HasFlag("amanecer");
            for (int i = 0; i < villagers.Length; i++)
            {
                Talker npc = villagers[i];
                Label label = labels[i];
                if (refresh) news[i] = npc != null && npc.isActiveAndEnabled
                    && !(nocheDePip && npc.DisplayName == "Mora") && npc.HasNews();
                bool visible = exploring && news[i] && npc != null && npc.isActiveAndEnabled
                    && (interactor.transform.position - npc.transform.position).sqrMagnitude < 18f * 18f;
                Vector3 point = default;
                if (visible)
                {
                    point = npc.InteractionPoint;
                    var body = bodies[i];
                    if (body != null && body.enabled)
                        point.y = body.bounds.max.y + (npc.DisplayName == "Mora" ? .17f : .035f);
                    else point.y += .5f;
                    Vector3 viewport = worldCamera.WorldToViewportPoint(point);
                    visible = viewport.z > 0 && viewport.x > 0 && viewport.x < 1 && viewport.y > 0 && viewport.y < 1;
                }
                label.style.display = visible ? DisplayStyle.Flex : DisplayStyle.None;
                if (!visible || label.panel == null) continue;
                Vector2 pos = RuntimePanelUtils.CameraTransformWorldToPanel(label.panel, point, worldCamera);
                float top = pos.y - BadgeHeight - 6f;
                if (ReferenceEquals(interactor.Current, npc) && prompt != null && prompt.resolvedStyle.display != DisplayStyle.None)
                    top = Mathf.Min(top, prompt.worldBound.yMin - BadgeHeight - 6f);
                label.style.left = pos.x - BadgeWidth / 2f;
                label.style.top = top;
            }
        }
    }
}
