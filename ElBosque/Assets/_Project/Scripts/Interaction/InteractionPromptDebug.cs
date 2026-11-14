using UnityEngine;

namespace ElBosque.Interaction
{
    /// <summary>Indicador provisional (IMGUI) del objetivo actual, hasta que P02 tenga interfaz real.</summary>
    public class InteractionPromptDebug : MonoBehaviour
    {
        [SerializeField] Interactor interactor;

        GUIStyle style;

        void OnGUI()
        {
            IInteractable current = interactor.Current;
            if (current == null) return;

            style ??= new GUIStyle(GUI.skin.box)
            {
                fontSize = 22,
                alignment = TextAnchor.MiddleCenter,
                padding = new RectOffset(18, 18, 8, 8),
            };
            var content = new GUIContent($"E  ·  {current.Prompt}");
            Vector2 size = style.CalcSize(content);
            GUI.Box(new Rect((Screen.width - size.x) * 0.5f, Screen.height - size.y - 48f, size.x, size.y), content, style);
        }
    }
}
