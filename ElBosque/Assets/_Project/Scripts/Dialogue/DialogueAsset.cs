using System;
using System.Collections.Generic;
using UnityEngine;

namespace ElBosque.Dialogue
{
    /// <summary>
    /// Conversación ramificada sencilla: nodos con líneas y, opcionalmente, preguntas.
    /// El primer nodo es la entrada. Una pregunta sin destino termina la conversación.
    /// </summary>
    [CreateAssetMenu(menuName = "El Bosque/Diálogo", fileName = "Dialogo")]
    public class DialogueAsset : ScriptableObject
    {
        [SerializeField] List<DialogueNode> nodes = new List<DialogueNode>();

        public List<DialogueNode> Nodes => nodes;

        public DialogueNode Find(string id) => nodes.Find(node => node.id == id);
    }

    [Serializable]
    public class DialogueNode
    {
        public string id;
        public List<DialogueLine> lines = new List<DialogueLine>();
        public List<DialogueChoice> choices = new List<DialogueChoice>();
        [Tooltip("En cada visita comienza por la primera respuesta disponible, aunque el jugador ya la haya elegido.")]
        public bool focusFirstChoice;
        [Tooltip("Nodo siguiente si no hay preguntas. Vacío = fin.")]
        public string next;
        [Tooltip("Marca de GameState que se activa al entrar (avance de misión).")]
        public string setFlag;
        [Tooltip("Objeto que se entrega al entrar en el nodo, una sola vez.")]
        public ElBosque.Core.ItemDefinition giveItem;
        public int giveAmount = 1;
    }

    [Serializable]
    public class DialogueLine
    {
        [Tooltip("Vacío = quien inicia la conversación.")]
        public string speaker;
        [TextArea(2, 4)] public string text;
        [Tooltip("Gesto de un disparo de quien habla al aparecer la línea (estado de su Animator: «Senalar»); vacío = ninguno.")]
        public string gesture;
        [Tooltip("Antes del gesto se gira hacia gestureTarget y después vuelve (para señalar un sitio de verdad).")]
        public bool aimGesture;
        [Tooltip("Sitio de la escena al que señala, en coordenadas de mundo.")]
        public Vector3 gestureTarget;
        [Tooltip("Desplazamiento desde el objeto señalado hasta la cámara del plano de detalle. Cero conserva el plano de conversación.")]
        public Vector3 detailCameraOffset;
        [Tooltip("Si el jugador ya recogió el objeto, conserva el plano de quien habla.")]
        public string hideDetailAfter;
    }

    [Serializable]
    public class DialogueChoice
    {
        public string text;
        [Tooltip("Nodo de destino. Vacío = terminar la conversación (también con Esc/B).")]
        public string target;
        [Tooltip("Solo aparece si esta marca de GameState está activa.")]
        public string requiresFlag;
        public string alsoRequiresFlag;
        public string hiddenAfter;

        public bool Available => (string.IsNullOrEmpty(requiresFlag) || ElBosque.Core.GameState.Reached(requiresFlag))
            && (string.IsNullOrEmpty(alsoRequiresFlag) || ElBosque.Core.GameState.Reached(alsoRequiresFlag))
            && (string.IsNullOrEmpty(hiddenAfter) || !ElBosque.Core.GameState.Reached(hiddenAfter));
    }
}
