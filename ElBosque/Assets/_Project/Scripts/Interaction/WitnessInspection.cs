using ElBosque.Audio;
using ElBosque.Cameras;
using ElBosque.Core;
using ElBosque.Mission;
using ElBosque.Player;
using UnityEngine;

namespace ElBosque.Interaction
{
    public sealed class WitnessInspection : InspectionPoint
    {
        static readonly string[] Actions = { "Destino", "Girar el cierre", "Resguardo" };
        static readonly int[] Match = { 1, 2, 1 };
        static readonly string[][] Detail = {
            new[] { "Muela del molino", "Paso del farol", "Torre de campanas" },
            new[] { "Anverso", "Canto del pasador", "Reverso de la bisagra" },
            new[] { "Aceite · rueda", "Harina y sal · casa", "Bronce · casa" }
        };
        static readonly string[] Wrong = {
            "Mora vio salir el carro por el paso del farol.",
            "El surco de la lima atraviesa las dos hojas por detrás.",
            "Compara la carga y las dos puntadas del recibo con el paquete."
        };
        static readonly string[] Notes = {
            "Mora entregó los víveres en el paso del farol para que otro carro siguiera hacia el refugio. Marcó el relevo antes de que cambiara el camino.",
            "Brumo limó juntas las dos hojas de este cierre. La marca del reverso coincide con la de la casa de Pip.",
            "Lira vio entrar el paquete de harina y sal con dos puntadas. Su asiento conserva la misma marca de casa."
        };
        [SerializeField] int witness;
        [SerializeField] Transform pointer, clasp;
        [SerializeField] CameraDirector view;
        [SerializeField] PlayerInputReader input;
        readonly RaycastHit[] obstacles = new RaycastHit[12];
        CharacterController cat;
        int index, held;
        bool opened, mistake;

        public override Availability GetAvailability(Interactor interactor, out string reason)
        {
            var availability = base.GetAvailability(interactor, out reason);
            if (availability != Availability.Ready) return availability;
            if (!cat) cat = interactor.Motor.GetComponent<CharacterController>();

            // El director alinea en línea recta. Comprobar desde el sitio libre del lector detecta
            // también al gato pegado al otro lado del mueble, donde un barrido saliente empezaría dentro.
            Vector3 floor = ActorPosition;
            Vector3 backToCat = Vector3.ProjectOnPlane(cat.transform.position - floor, Vector3.up);
            float distance = backToCat.magnitude;
            if (distance <= .02f) return Availability.Ready;
            float radius = cat.radius;
            Vector3 lower = floor + Vector3.up * (radius + cat.stepOffset);
            Vector3 upper = floor + Vector3.up * (cat.height - radius);
            int hits = Physics.CapsuleCastNonAlloc(lower, upper, radius, backToCat / distance,
                obstacles, distance, ~0, QueryTriggerInteraction.Ignore);
            for (int i = 0; i < hits; i++)
            {
                if (obstacles[i].collider.transform.IsChildOf(cat.transform)) continue;
                reason = "Rodea la mesa hasta el paño violeta del suelo.";
                return Availability.Blocked;
            }
            return Availability.Ready;
        }

        public string Controls(PlayerInputReader reader)
        {
            string hint = mistake ? Wrong[witness] : Detail[witness][index];
            return hint + "   ·   ← → " + Actions[witness] + "   ·   " + reader.ConfirmGlyph + " Señalar   ·   " + reader.CancelGlyph + " Volver";
        }

        void Update()
        {
            if (view.ActiveInspection != this || input.IsPaused) { if (view.ActiveInspection != this) opened = false; return; }
            if (!opened) { index = held = 0; mistake = false; opened = true; PositionEvidence(); }
            float horizontal = input.Navigate.x;
            int step = horizontal < -.5f ? -1 : horizontal > .5f ? 1 : 0;
            if (step != 0 && step != held)
            {
                index = (index + step + 3) % 3;
                mistake = false;
                PositionEvidence();
                GameAudio.Play(witness == 1 ? SoundKeys.StepWood : SoundKeys.NotebookPage);
            }
            held = step;
            if (!input.ConfirmPressedThisFrame) return;
            if (index != Match[witness]) { mistake = true; return; }
            GameState.SetFlag(PlazaTestigos.Proofs[witness]);
            Notebook.NotePlace("Testimonio de " + new[]{"Mora","Brumo","Lira"}[witness], Notes[witness]);
            GameAudio.Play(SoundKeys.NotebookPage);
            view.CloseInspection();
        }

        void PositionEvidence()
        {
            if (pointer) pointer.localPosition = new Vector3((index-1)*.278f,witness==0?-.223f:.141f,-.024f);
            if (clasp) clasp.localRotation = Quaternion.Euler(0,index == 1 ? 88 : index == 2 ? 180 : 0,0);
        }
    }
}
