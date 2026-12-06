using ElBosque.Audio;
using ElBosque.Core;
using ElBosque.Player;
using UnityEngine;

namespace ElBosque.Interaction
{
    /// <summary>La nota elegida, la marca en cera y el hilo que enlaza los dos muebles se reconstruyen al cargar.</summary>
    public sealed class CeremonyBinding : MonoBehaviour
    {
        public const string Pencil = "Dejé el lápiz junto a la campanilla, en el atril.";
        public const string RibbonLine = "Conté dos puntadas en la cinta de Pip.";
        public const string HouseLine = "Vi la puerta de la casa de Pip dibujarse en el aire.";
        const string NoteName = "Mi anotación en el atril";
        [SerializeField] GameObject note, imprint, brumo;
        [SerializeField] Transform bell, support;
        [SerializeField] LineRenderer thread;
        [SerializeField] CatMotor cat;
        [SerializeField] EvidenceDefinition record;
        [SerializeField] Transform lightSeed;
        float travel = -1f;
        bool lastWritten, lastRegistered;
        int exteriorFrames;

        void Start()
        {
            lastWritten = CeremonyStation.HasNote;
            lastRegistered = GameState.HasFlag(CeremonyStation.Registered);
            ShowSteps(lastWritten, lastRegistered);
        }

        void Update()
        {
            bool written = CeremonyStation.HasNote;
            bool registered = GameState.HasFlag(CeremonyStation.Registered);
            // En una carga, SaveSystem recoloca al gato en Start. Solo una salida estable devuelve a Brumo al porche.
            bool leaving = registered && !GameState.IsConsumed("ceremonia/testigo_regresa")
                           && cat.transform.position.y > transform.position.y + 8;
            exteriorFrames = leaving ? exteriorFrames + 1 : 0;
            if (exteriorFrames >= 2) GameState.TryConsume("ceremonia/testigo_regresa");
            ShowSteps(written, registered);
            if (written && !lastWritten) GameAudio.PlayAt(SoundKeys.NotebookPage, bell.position);
            if (registered && !lastRegistered) SoundLink();
            lastWritten = written;
            lastRegistered = registered;
            if (travel < 0) return;
            travel += Time.deltaTime;
            if (travel >= 1.2f)
            {
                travel = -1;
                lightSeed.gameObject.SetActive(false);
            }
            else if (lightSeed.gameObject.activeSelf)
            {
                float along = Mathf.SmoothStep(0, thread.positionCount - 1, travel/1.2f);
                int first = Mathf.FloorToInt(along);
                lightSeed.localPosition = Vector3.Lerp(thread.GetPosition(first),
                    thread.GetPosition(Mathf.Min(first+1, thread.positionCount-1)), along-first);
            }
        }

        void ShowSteps(bool written, bool registered)
        {
            bool arrived = GameState.IsConsumed("plaza/testigos_al_archivo");
            bool touching = GameState.HasFlag(CeremonyStation.Touched);
            SetVisible(brumo, arrived && !GameState.IsConsumed("ceremonia/testigo_regresa"));
            SetVisible(note, written);
            SetVisible(imprint, touching);
            if (thread.enabled != touching) thread.enabled = touching;
            if (written && !GameState.IsConsumed("ceremonia/nota_en_cuaderno"))
            {
                string memory = GameState.HasFlag(CeremonyStation.RibbonNote) ? RibbonLine : HouseLine;
                Notebook.NotePlace(NoteName, memory + " " + Pencil);
                GameState.TryConsume("ceremonia/nota_en_cuaderno");
            }
            // La plaza permite preparar el arraigo. La firma abre la red, también al recuperar una partida.
            if (registered && !GameState.HasFlag(CeremonyStation.SharedNetwork))
                GameState.SetFlag(CeremonyStation.SharedNetwork);
            if (registered && !GameState.IsConsumed("ceremonia/cuaderno_enlazado") && record)
            {
                Notebook.Record(record, "Atril de la biblioteca · Lira y Brumo");
                GameState.TryConsume("ceremonia/cuaderno_enlazado");
            }
        }

        public void LightLink()
        {
            travel = 0;
            SetVisible(lightSeed.gameObject, !ElBosque.Vfx.Vfx.ReducedMotion);
            lightSeed.localPosition = thread.GetPosition(0);
        }

        public void SoundLink()
        {
            LightLink();
            GameAudio.PlayAt(SoundKeys.BellRing, bell.position);
            GameAudio.PlayAt(SoundKeys.BellAnswer, support.position, .42f);
        }

        static void SetVisible(GameObject target, bool visible)
        {
            if (target.activeSelf != visible) target.SetActive(visible);
        }
    }
}
