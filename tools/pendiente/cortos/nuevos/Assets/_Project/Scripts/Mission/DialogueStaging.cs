using ElBosque.Dialogue;
using ElBosque.UI;
using UnityEngine;

namespace ElBosque.Mission
{
    /// <summary>
    /// Pone en escena cualquier conversación con un personaje, sin montarla una a una: al empezar un diálogo fuera de un
    /// corto, busca el Talker que habla (el más cercano al gato con ese nombre) y se la da a su escenario (un
    /// <see cref="Cutscene"/> sin pasos propios, <see cref="Cutscene.Stage"/>): encuadre cercano de los dos, el personaje se
    /// gira hacia el gato, quien habla de cerca con sus gestos, bandas, avanzar con A y vuelta suave a la cámara del juego.
    /// No inmoviliza de más (C08.03): el gato solo espera lo que dura la conversación, y la vuelta ya es con él al mando.
    /// Los ajustes de cada conversación van en un <see cref="DialogueStage"/> junto a su Talker.
    /// </summary>
    public class DialogueStaging : MonoBehaviour
    {
        [SerializeField] DialogueRunner runner;
        [SerializeField] Cutscene stage;
        [SerializeField] Transform cat;
        [Tooltip("Hasta dónde se busca, desde el gato, al personaje que habla.")]
        [SerializeField] float partnerRange = 4.5f;
        [SerializeField] DialogueStage.Settings defaults = DialogueStage.Settings.Default;

        void OnEnable()
        {
            if (runner != null) runner.Changed += OnChanged;
        }

        void OnDisable()
        {
            if (runner != null) runner.Changed -= OnChanged;
        }

        void OnChanged()
        {
            if (!runner.IsRunning || stage == null || stage.IsPlaying || Cutscene.AnyPlaying || Cinematics.Playing) return;
            Talker talker = FindTalker(runner.DefaultSpeaker);
            if (talker == null) return;
            DialogueStage custom = talker.GetComponentInParent<DialogueStage>();
            DialogueStage.Settings settings = custom != null ? custom.Current : defaults;
            if (!settings.staged) return;
            stage.Stage(Character(talker.transform), settings);
        }

        /// <summary>El Talker con ese nombre más cercano al gato y a su alcance (el que acaba de empezar a hablar).</summary>
        Talker FindTalker(string speaker)
        {
            if (string.IsNullOrEmpty(speaker) || cat == null) return null;
            Talker best = null;
            float bestDistance = partnerRange;
            foreach (Talker talker in FindObjectsByType<Talker>(FindObjectsInactive.Exclude))
            {
                if (!talker.isActiveAndEnabled || talker.DisplayName != speaker) continue;
                float distance = Vector3.ProjectOnPlane(talker.transform.position - cat.position, Vector3.up).magnitude;
                if (distance > bestDistance) continue;
                bestDistance = distance;
                best = talker;
            }
            return best;
        }

        /// <summary>El personaje entero: el de su NpcAnimator (las charlas de Pip y Elio van en hijos) o el propio Talker.</summary>
        static Transform Character(Transform talker)
        {
            NpcAnimator npc = talker.GetComponentInParent<NpcAnimator>();
            return npc != null ? npc.transform : talker;
        }
    }
}
