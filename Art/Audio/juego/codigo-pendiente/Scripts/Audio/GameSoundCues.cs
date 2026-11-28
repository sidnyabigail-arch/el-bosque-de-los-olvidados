using System.Collections.Generic;
using ElBosque.Combat;
using ElBosque.Core;
using ElBosque.Dialogue;
using ElBosque.Interaction;
using UnityEngine;

namespace ElBosque.Audio
{
    /// <summary>
    /// Sonidos que nacen de lo que la escena ya avisa o deja ver, sin tocar a quien los provoca:
    /// - una prueba nueva en el cuaderno (<see cref="Notebook.EntryAdded"/>): el lápiz que anota, un momento
    ///   después, para no pisar la campanilla de la caja de testigos ni el cierre de la inspección;
    /// - la raíz de práctica (<see cref="Breakable"/>): el golpe que entra y la rotura al agotarse;
    /// - una verja o compuerta que empieza a hundirse (<see cref="SlidingGate.IsOpen"/>) y la cerradura de símbolos
    ///   que encaja (<see cref="SymbolLock.IsSolved"/>);
    /// - el diálogo (<see cref="DialogueRunner.Changed"/>): avanzar línea, mover la selección y elegir.
    /// Verjas y cerraduras se vigilan por su estado: lo que ya estaba abierto al cargar la escena (una palanca
    /// accionada en una partida guardada abre su verja en Start) se toma como punto de partida y no suena.
    /// Al cargar una partida no se anota ni se rompe nada con aviso (Notebook.Import y Health.SetEmpty no avisan).
    /// </summary>
    public static class GameSoundCues
    {
        const float NoteDelay = 0.7f;

        sealed class Watched<T> where T : Object
        {
            public T Target;
            public bool Was;
        }

        sealed class DialogueState
        {
            public DialogueRunner Runner;
            public bool Running, Choices;
            public int Selected;
            public DialogueLine Line;
        }

        static bool attached;
        static bool baselinePending;
        static readonly List<Watched<SlidingGate>> gates = new List<Watched<SlidingGate>>();
        static readonly List<Watched<SymbolLock>> locks = new List<Watched<SymbolLock>>();
        static readonly List<DialogueState> dialogues = new List<DialogueState>();

        /// <summary>Avisos que no dependen de la escena (el cuaderno es estático).</summary>
        public static void Attach()
        {
            if (attached) return;
            attached = true;
            Notebook.EntryAdded += OnEvidence;
        }

        public static void Detach()
        {
            if (!attached) return;
            attached = false;
            Notebook.EntryAdded -= OnEvidence;
            Unbind();
        }

        /// <summary>Lo llama el servicio una vez por escena cargada: recoge lo que hay que escuchar en ella.</summary>
        public static void Bind()
        {
            Unbind();
            foreach (Breakable breakable in Object.FindObjectsByType<Breakable>(FindObjectsInactive.Include))
            {
                var health = breakable.GetComponent<Health>();
                if (health == null) continue;
                Transform at = breakable.transform;
                health.Damaged += hit => GameAudio.PlayAt(SoundKeys.HitLands, at.position + Vector3.up * 0.4f);
                health.Died += () => GameAudio.PlayAt(SoundKeys.ObjectBreak, at.position + Vector3.up * 0.3f, 0.05f);
            }
            foreach (SlidingGate gate in Object.FindObjectsByType<SlidingGate>(FindObjectsInactive.Include))
                gates.Add(new Watched<SlidingGate> { Target = gate });
            foreach (SymbolLock symbolLock in Object.FindObjectsByType<SymbolLock>(FindObjectsInactive.Include))
                locks.Add(new Watched<SymbolLock> { Target = symbolLock });
            foreach (DialogueRunner runner in Object.FindObjectsByType<DialogueRunner>(FindObjectsInactive.Include))
            {
                var state = new DialogueState { Runner = runner };
                Snapshot(state);
                runner.Changed += () => OnDialogueChanged(state);
                dialogues.Add(state);
            }
            baselinePending = true;
        }

        static void Unbind()
        {
            // Los eventos de Health y DialogueRunner mueren con su escena; aquí solo se olvidan las listas.
            gates.Clear();
            locks.Clear();
            dialogues.Clear();
        }

        /// <summary>Cada fotograma, desde el servicio. El primero tras cargar la escena solo toma el punto de partida.</summary>
        public static void Tick()
        {
            if (baselinePending)
            {
                baselinePending = false;
                foreach (Watched<SlidingGate> gate in gates) gate.Was = gate.Target != null && gate.Target.IsOpen;
                foreach (Watched<SymbolLock> symbolLock in locks) symbolLock.Was = symbolLock.Target != null && symbolLock.Target.IsSolved;
                return;
            }
            foreach (Watched<SlidingGate> gate in gates)
            {
                if (gate.Target == null) continue;
                bool open = gate.Target.IsOpen;
                if (open && !gate.Was) GameAudio.PlayAt(SoundKeys.GateSlide, gate.Target.transform.position);
                gate.Was = open;
            }
            foreach (Watched<SymbolLock> symbolLock in locks)
            {
                if (symbolLock.Target == null) continue;
                bool solved = symbolLock.Target.IsSolved;
                if (solved && !symbolLock.Was) GameAudio.PlayAt(SoundKeys.LockOpen, symbolLock.Target.transform.position);
                symbolLock.Was = solved;
            }
        }

        static void OnEvidence(Notebook.Entry entry) => GameAudio.Play(SoundKeys.EvidenceNoted, NoteDelay);

        /// <summary>Qué cambió en la conversación desde el último aviso, y su sonido de interfaz.</summary>
        static void OnDialogueChanged(DialogueState s)
        {
            DialogueRunner r = s.Runner;
            if (r == null) return;
            bool running = r.IsRunning;
            if (s.Running && running)
            {
                if (s.Choices && r.ShowingChoices && r.Selected != s.Selected) GameAudio.Play(SoundKeys.UiMove);
                else if (s.Choices && !r.ShowingChoices) GameAudio.Play(SoundKeys.UiConfirm);
                else if (!s.Choices && (r.ShowingChoices || r.CurrentLine != s.Line)) GameAudio.Play(SoundKeys.UiAdvance);
            }
            else if (s.Running)
            {
                // Termina: con una elección o pasando la última línea. Empezar no suena (ya suena lo que lo provoca).
                GameAudio.Play(s.Choices ? SoundKeys.UiConfirm : SoundKeys.UiAdvance);
            }
            Snapshot(s);
        }

        static void Snapshot(DialogueState s)
        {
            s.Running = s.Runner.IsRunning;
            s.Choices = s.Runner.ShowingChoices;
            s.Selected = s.Runner.Selected;
            s.Line = s.Runner.CurrentLine;
        }

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        static void ResetOnEnterPlayMode()
        {
            attached = false;
            baselinePending = false;
            Unbind();
        }
    }
}
