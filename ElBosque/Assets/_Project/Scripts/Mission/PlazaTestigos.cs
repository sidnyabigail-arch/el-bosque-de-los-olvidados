using ElBosque.Audio;
using ElBosque.Core;
using ElBosque.Interaction;
using ElBosque.UI;
using UnityEngine;

namespace ElBosque.Mission
{
    /// <summary>Los tres testimonios se pueden recuperar por separado. La visión es una proyección sin colisiones.</summary>
    [DefaultExecutionOrder(80)]
    public sealed class PlazaTestigos : MonoBehaviour
    {
        public const string Ribbon = "plaza_cinta_expuesta";
        public const string Complete = "memoria_compartida";
        const string Showing = "plaza_vision_en_curso";
        public const string Table = "valdara.testigos.cinta";
        public static readonly string[] Voices = { "plaza_voz_mora", "plaza_voz_brumo", "plaza_voz_lira" };
        public static readonly string[] Proofs = { "plaza_prueba_mora", "plaza_prueba_brumo", "plaza_prueba_lira" };
        public static readonly string[] Objects = { "valdara.testigos.mapa", "valdara.testigos.cierre", "valdara.testigos.paquete" };
        public static readonly string[] Speakers = { "Testigo_Mora", "Testigo_Brumo", "Testigo_Lira" };
        static readonly string[] Names = { "Mora", "Brumo", "Lira" };
        static readonly string[] ObjectGoals = { "Señala en el mapa dónde Mora entregó los sacos al siguiente carro.", "Gira el cierre de Brumo y busca la huella de su lima.", "Compara el recibo con los paquetes del registro de Lira." };

        [SerializeField] GameObject furniture, ribbon, originalBrumo, originalLira, witnesses, mora, outline;
        [SerializeField] GameObject moraDelPatio;
        [SerializeField] FlagGate liraGate;
        [SerializeField] Transform player;
        [SerializeField] LineRenderer[] outlines;
        float elapsed;
        bool suppressedLira, suppressedBrumo;

        public static bool VisionVisible => GameState.Reached(Showing);
        public static bool AllProofs => GameState.Reached(Proofs[0]) && GameState.Reached(Proofs[1]) && GameState.Reached(Proofs[2]);
        public static bool Guide(out string objetivo, out string destino)
        {
            objetivo = destino = null;
            if (!GameState.Reached(ArchiveDrawer.Delivered) || GameState.Reached(Complete)) return false;
            destino = Table;
            if (!GameState.Reached(Ribbon))
                objetivo = "Lleva la cinta y el recibo a la mesa del solar de Pip, al este de la plaza.";
            else if (GameState.Reached(Showing))
            {
                objetivo = "Mira la casa de Pip. Puedes acercarte al umbral.";
                destino = null;
            }
            else if (AllProofs)
                objetivo = "Reúne las tres marcas con la cinta en la mesa central.";
            else
            {
                for (int i = 0; i < 3; i++)
                    if (!GameState.Reached(Proofs[i]) && GameState.Reached(Voices[i]))
                    {
                        objetivo = ObjectGoals[i]; destino = Objects[i]; return true;
                    }
                for (int i = 0; i < 3; i++)
                {
                    if (GameState.Reached(Proofs[i]) || i == 0 && !GameState.Reached("plaza_mora_llego")) continue;
                    objetivo = "Muestra la cinta a los testigos del solar. Puedes seguir con " + Names[i] + ".";
                    destino = Speakers[i]; return true;
                }
                objetivo = "Mora viene desde el molino al solar del este. Espérala junto al mapa.";
            }
            return true;
        }

        public void Arrange()
        {
            if (!GameState.Reached(Ribbon))
            {
                GameState.SetFlag(Ribbon);
                GameAudio.Play(SoundKeys.NotebookOpen);
                Messages.Show("Cinta y recibo sobre la mesa. Puedes empezar con cualquiera de los testigos.");
            }
            else if (AllProofs && !GameState.Reached(Showing))
            {
                elapsed = 0;
                GameState.SetFlag(Showing);
                GameAudio.PlayAt(SoundKeys.BellAnswer, outline.transform.position);
            }
        }

        void Update()
        {
            bool delivered = GameState.Reached(ArchiveDrawer.Delivered);
            bool complete = GameState.Reached(Complete);
            bool active = delivered && !complete;
            // Quienes acaban de presenciar la visión se despiden en el solar hasta que el gato se aleja.
            bool nearby = (player.position - furniture.transform.position).sqrMagnitude < 100f;
            if (complete && !nearby && !GameState.IsConsumed("plaza/testigos_al_archivo"))
                GameState.TryConsume("plaza/testigos_al_archivo");
            bool gathered = active || (complete && !GameState.IsConsumed("plaza/testigos_al_archivo"));
            Show(furniture, gathered);
            Show(witnesses, gathered);
            bool moraEnElSolar = GameState.Reached("plaza_mora_llego");
            if (moraEnElSolar) Show(moraDelPatio, false);
            Show(mora, moraEnElSolar);
            Show(ribbon, GameState.Reached(Ribbon));
            if (gathered != suppressedLira)
            {
                suppressedLira = gathered;
                liraGate.enabled = !gathered;
                if (gathered) Show(originalLira, false);
            }
            bool hideBrumo = delivered && (!GameState.IsConsumed("ceremonia/testigo_regresa") || gathered);
            if (hideBrumo != suppressedBrumo)
            {
                suppressedBrumo = hideBrumo;
                Show(originalBrumo, !hideBrumo);
            }

            bool vision = active && GameState.Reached(Showing);
            Show(outline, vision);
            if (!vision) return;
            elapsed += Time.deltaTime;
            // La línea nace y se apaga progresivamente, sin arrebatar el control al gato.
            float alpha = Mathf.Min(Mathf.Clamp01(elapsed/.65f), Mathf.Clamp01((7f-elapsed)/1.2f));
            foreach (var line in outlines) line.widthMultiplier = .038f * Mathf.Max(.025f,alpha);
            if (elapsed < 7) return;
            GameState.SetFlag(Showing, false);
            GameState.SetFlag(Complete);
            GameState.SetFlag("arraigos_comunitarios");
            Notebook.NotePlace("Solar de Pip", "La cinta enlazó el encargo, el cierre reparado y el paquete. Entre varios podemos sostener una memoria. El paso principal sigue dentro del archivo.");
            Messages.Show("Lira señala el puente. «Reunámonos en la biblioteca del árbol, con Brumo».");
        }

        static void Show(GameObject target, bool visible)
        {
            if (target.activeSelf != visible) target.SetActive(visible);
        }
    }
}
