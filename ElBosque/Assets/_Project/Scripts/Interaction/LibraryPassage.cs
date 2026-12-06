using System.Collections;
using ElBosque.Cameras;
using ElBosque.Core;
using UnityEngine;

namespace ElBosque.Interaction
{
    /// <summary>Las dos caras de la puerta de Lira. Los puntos de llegada quedan dentro del terreno transitable.</summary>
    public class LibraryPassage : PersistentInteractable
    {
        [SerializeField] Transform arrival;
        [SerializeField] CameraDirector director;
        [SerializeField] bool exit;
        [Tooltip("Vacío abre las visitas desde la llegada a Valdara. La campaña puede exigir la placa del molino.")]
        [SerializeField] string requiredFlag;
        [SerializeField] Transform leftLeaf, rightLeaf;
        bool crossing;

        public override string Prompt => exit ? "Salir a Valdara" : "Entrar en la biblioteca";
        public override Availability GetAvailability(Interactor interactor, out string reason)
        {
            reason = null;
            if (crossing || !director.CanInspect) return Availability.Hidden;
            if (exit || string.IsNullOrEmpty(requiredFlag) || GameState.Reached(requiredFlag)) return Availability.Ready;
            reason = "Trae la placa del molino para visitar el archivo.";
            return Availability.Blocked;
        }

        public override IInteractionSession Interact(Interactor interactor)
        {
            if (GetAvailability(interactor, out _) == Availability.Ready) StartCoroutine(Cross(interactor));
            return null;
        }

        IEnumerator Cross(Interactor interactor)
        {
            crossing = true;
            var motor = interactor.Motor;
            motor.Lock(this);
            try
            {
                for (float t = 0; t < 1; t += Time.deltaTime / .25f)
                {
                    director.OverlayFade = Mathf.SmoothStep(0, 1, t);
                    SetLeaves(t);
                    yield return null;
                }
                director.OverlayFade = 1;
                motor.Teleport(arrival.position, arrival.rotation);
                // La cámara termina su cambio ISO/TER bajo el fundido, también con transiciones reducidas.
                yield return null;
                yield return null;
                while (!director.IsCameraSafe) yield return null;
                SetLeaves(0);
                for (float t = 0; t < 1; t += Time.deltaTime / .22f)
                {
                    director.OverlayFade = 1-Mathf.SmoothStep(0, 1, t);
                    yield return null;
                }
            }
            finally
            {
                SetLeaves(0);
                director.OverlayFade = 0;
                motor.Unlock(this);
                crossing = false;
            }
        }

        void SetLeaves(float t)
        {
            if (leftLeaf) leftLeaf.localRotation = Quaternion.Euler(0,-75*t,0);
            if (rightLeaf) rightLeaf.localRotation = Quaternion.Euler(0,75*t,0);
        }
    }
}
