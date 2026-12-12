using System.Collections.Generic;
using ElBosque.Core;
using UnityEngine;

namespace ElBosque.UI
{
    /// <summary>
    /// Ayuda breve mientras el gato está en un volumen (C01.03: atacar y esquivar se enseñan por
    /// separado). El HUD muestra el texto con el glifo de la acción en el dispositivo en uso.
    /// </summary>
    [RequireComponent(typeof(BoxCollider))]
    public class TutorialHint : MonoBehaviour
    {
        public enum Action { Attack, Dodge, Interact, Resonate, Run, Notebook, Move }

        static readonly List<TutorialHint> all = new List<TutorialHint>();

        [SerializeField] Action action;
        [SerializeField] string text = "Golpear";
        [SerializeField] string hideAfterFlag;

        BoxCollider volume;

        public Action Kind => action;
        public string Text => text;

        void Awake()
        {
            volume = GetComponent<BoxCollider>();
            volume.isTrigger = true;
        }

        void OnEnable() => all.Add(this);

        void OnDisable() => all.Remove(this);

        /// <summary>Primera ayuda cuyo volumen contiene el punto, o null.</summary>
        public static TutorialHint At(Vector3 point)
        {
            foreach (TutorialHint hint in all)
            {
                Vector3 local = hint.transform.InverseTransformPoint(point) - hint.volume.center;
                Vector3 half = hint.volume.size * 0.5f;
                if (Mathf.Abs(local.x) <= half.x && Mathf.Abs(local.y) <= half.y && Mathf.Abs(local.z) <= half.z
                    && (string.IsNullOrEmpty(hint.hideAfterFlag) || !GameState.HasFlag(hint.hideAfterFlag))) return hint;
            }
            return null;
        }
    }
}
