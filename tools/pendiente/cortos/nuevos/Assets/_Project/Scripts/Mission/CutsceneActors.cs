using UnityEngine;

namespace ElBosque.Mission
{
    /// <summary>
    /// Lo que un corto (<see cref="Cutscene"/>) le pide a la animación de un personaje, en un solo sitio: es lo único del
    /// sistema que conoce <see cref="NpcAnimator"/>. Si el actor no lo tiene (el gato, las figuras provisionales, un
    /// objeto) la animación no hace nada y lo demás —moverlo, girarlo, hablar— sigue igual; las piezas se buscan entonces
    /// entre sus hijos por el nombre.
    /// </summary>
    public static class CutsceneActors
    {
        const char Alternatives = '|';

        // En la raíz del personaje y solo ahí: mover una casa no anima a quien vive dentro.
        static NpcAnimator Npc(Transform actor) => actor != null && actor.TryGetComponent(out NpcAnimator npc) ? npc : null;

        /// <summary>El primer clip que tenga el actor de «CorrerCarrete|Llevar»; null si no tiene ninguno.</summary>
        public static string Available(Transform actor, string clips)
        {
            NpcAnimator npc = Npc(actor);
            if (npc == null || string.IsNullOrEmpty(clips)) return null;
            foreach (string clip in clips.Split(Alternatives))
                if (npc.HasClip(clip.Trim())) return clip.Trim();
            return null;
        }

        public static void Play(Transform actor, string clips, float fade)
        {
            string clip = Available(actor, clips);
            if (clip != null) Npc(actor).Play(clip, fade);
            else if (Npc(actor) == null) Trigger(actor, clips);
        }

        /// <summary>
        /// Sin NpcAnimator (el gato): la velocidad de su paso en el Animator («Velocidad»), para que camine cuando un corto lo
        /// mueve sin su motor. CatAnimation la vuelve a poner cada fotograma; esto va después (el corto, orden 1000).
        /// </summary>
        public static void SetPace(Transform actor, float speed)
        {
            if (actor == null || Npc(actor) != null) return;
            Animator animator = actor.GetComponentInChildren<Animator>();
            if (animator == null || animator.runtimeAnimatorController == null || !animator.isInitialized) return;
            foreach (AnimatorControllerParameter parameter in animator.parameters)
                if (parameter.type == AnimatorControllerParameterType.Float && parameter.name == "Velocidad")
                {
                    animator.SetFloat(parameter.nameHash, Mathf.Max(0f, speed));
                    return;
                }
        }

        /// <summary>
        /// Sin NpcAnimator (el gato): mantiene un estado de su Animator que es un sí/no («Sosteniendo»: las patas delante, con
        /// lo que lleva) mientras dura el paso. CatAnimation lo vuelve a poner cada fotograma; esto va después. Solo vale con
        /// el Animator corriendo cada fotograma (fuera de la isométrica dibujada: en TER o en un plano del corto en TER).
        /// </summary>
        public static void HoldParameter(Transform actor, string clips, bool on)
        {
            if (actor == null || string.IsNullOrEmpty(clips) || Npc(actor) != null) return;
            Animator animator = actor.GetComponentInChildren<Animator>();
            if (animator == null || animator.runtimeAnimatorController == null || !animator.isInitialized) return;
            foreach (string clip in clips.Split(Alternatives))
                foreach (AnimatorControllerParameter parameter in animator.parameters)
                    if (parameter.type == AnimatorControllerParameterType.Bool && parameter.name == clip.Trim())
                    {
                        animator.SetBool(parameter.nameHash, on);
                        return;
                    }
        }

        /// <summary>
        /// Sin NpcAnimator (el gato, con CatAnimation): el primer disparador de su Animator que se llame así («Usar»,
        /// «Resonar»). Es de una vez, así que no se mantiene ni se para como un clip.
        /// </summary>
        static void Trigger(Transform actor, string clips)
        {
            if (actor == null || string.IsNullOrEmpty(clips)) return;
            Animator animator = actor.GetComponentInChildren<Animator>();
            if (animator == null || animator.runtimeAnimatorController == null || !animator.isInitialized) return;
            foreach (string clip in clips.Split(Alternatives))
                foreach (AnimatorControllerParameter parameter in animator.parameters)
                    if (parameter.type == AnimatorControllerParameterType.Trigger && parameter.name == clip.Trim())
                    {
                        animator.SetTrigger(parameter.nameHash);
                        return;
                    }
        }

        /// <summary>Si ese clip del actor es un bucle (Recoger, CorrerCarrete) o de una vez (Tropezar, Oreja).</summary>
        public static bool IsLooping(Transform actor, string clip)
        {
            NpcAnimator npc = Npc(actor);
            if (npc == null || npc.Animator == null || npc.Animator.runtimeAnimatorController == null) return false;
            foreach (AnimationClip source in npc.Animator.runtimeAnimatorController.animationClips)
                if (source != null && source.name == clip) return source.isLooping;
            return false;
        }

        /// <summary>Si NpcAnimator lo da por en marcha (lo que vio en su último Update).</summary>
        public static bool IsMoving(Transform actor)
        {
            NpcAnimator npc = Npc(actor);
            return npc != null && npc.IsMoving;
        }

        /// <summary>El clip puesto a mano que sigue sonando; null si no hay ninguno.</summary>
        public static string CurrentClip(Transform actor)
        {
            NpcAnimator npc = Npc(actor);
            return npc != null ? npc.CurrentClip : null;
        }

        public static void Stop(Transform actor)
        {
            NpcAnimator npc = Npc(actor);
            if (npc != null) npc.Stop();
        }

        public static void SetMoving(Transform actor, bool moving)
        {
            NpcAnimator npc = Npc(actor);
            if (npc != null) npc.SetMoving(moving);
        }

        /// <summary>Vuelve a deducir de su velocidad si camina (lo deja como estaba antes del corto).</summary>
        public static void ClearMoving(Transform actor)
        {
            NpcAnimator npc = Npc(actor);
            if (npc != null) npc.ClearMoving();
        }

        public static void SetTalking(Transform actor, bool talking)
        {
            NpcAnimator npc = Npc(actor);
            if (npc != null) npc.SetTalking(talking);
        }

        // ---------- Piezas ----------

        public static Transform Part(Transform actor, string part)
        {
            if (actor == null || string.IsNullOrEmpty(part)) return null;
            NpcAnimator npc = Npc(actor);
            if (npc != null) return npc.Part(part);
            foreach (Transform child in actor.GetComponentsInChildren<Transform>(true))
                if (child.name == part) return child;
            return null;
        }

        public static void ShowPart(Transform actor, string part, bool visible)
        {
            NpcAnimator npc = Npc(actor);
            if (npc != null)
            {
                npc.SetPartVisible(part, visible);
                return;
            }
            Transform found = Part(actor, part);
            if (found != null) found.gameObject.SetActive(visible);
        }

        /// <summary>Que se vea lo que lleva en las manos aunque el clip puesto no lo sujete (NpcAnimator.KeepHeldVisible).</summary>
        public static void KeepHeldVisible(Transform actor, bool keep)
        {
            NpcAnimator npc = Npc(actor);
            if (npc != null) npc.KeepHeldVisible = keep;
        }

        public static void DropPart(Transform actor, string part)
        {
            NpcAnimator npc = Npc(actor);
            if (npc != null)
            {
                npc.DropPart(part);
                return;
            }
            Transform found = Part(actor, part);
            if (found != null) found.SetParent(null, true);
        }

        public static void PickUpPart(Transform actor, string part)
        {
            NpcAnimator npc = Npc(actor);
            if (npc != null) npc.PickUpPart(part);
            else ShowPart(actor, part, true);
        }
    }
}
