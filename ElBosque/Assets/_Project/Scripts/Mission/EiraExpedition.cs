using ElBosque.Audio;
using ElBosque.Core;
using ElBosque.Interaction;
using ElBosque.UI;
using UnityEngine;

namespace ElBosque.Mission
{
    /// <summary>La estación de mantenimiento utiliza las tablas transitables entre la caseta y el refugio.</summary>
    public sealed class EiraExpedition : PersistentInteractable
    {
        public const string Trail = "eira.ruta_identificada", Anchor = "eira.ancla_retorno",
            Encounter = "eira.encuentro", Register = "eira.ficha_refugio", Witness = "eira.testimonio_junco",
            Rescued = "eira.original_rescatada", Accepted = "eira.arraigo_aceptado",
            Staying = "eira.permanece_estacion", Return = "eira.regreso_disponible", Chart = "eira.ruta_cartografiada";
        enum Site { Dock, Anchor, Junco, Refuge, Roll, Offer, Stay, Back }
        Site site;
        SwampInvestigation region;
        Transform dock, station;
        GameObject resident, marker;
        Vector3 departure;
        float walkAway;
        static bool Has(string key) => GameState.Reached(key);
        static bool Decided => Has(Accepted) || Has(Staying);
        static string Id(Site site) => "pantano.eira." + site.ToString().ToLowerInvariant();

        internal static bool Following => Has(Trail) && !Has(Return);
        internal static string Question => !Has(Anchor) ? "Desde el embarcadero, sigue la pasarela de Timo. Activa el poste de dos muescas antes de la caseta."
            : !Has(Encounter) ? "Pregunta a la habitante de la estación por las señales de Eira, junto a la caseta."
            : !Has(Register) ? "Busca el libro de guardias en las tablas secas del refugio, camino del laboratorio."
            : !Has(Rescued) ? "Lleva la ficha del libro a la mujer del refugio. Pregúntale por la venda."
            : !Has(Witness) ? "Lleva a la mujer de la caseta el testimonio de Eira."
            : "En la caseta, ofrece arraigo junto al poste o ayuda a Junco a quedarse junto al banco.";
        internal static string Target => Id(!Has(Anchor) ? Site.Anchor : !Has(Encounter) ? Site.Junco :
            !Has(Register) ? Site.Roll : !Has(Rescued) ? Site.Refuge : !Has(Witness) ? Site.Junco : Site.Offer);

        internal static void Mount(SwampInvestigation region)
        {
            var walk = region.CompanionWalk;
            var dry = region.transform.Find("Tablas secas del refugio");
            var sign = region.transform.Find("El camino de vuelta de las tablas secas/Poste_Rumbos");
            if (!dry || walk.Count < 10) return;
            Vector3 edge = Vector3.Cross(Vector3.up, (walk[8].position-walk[7].position).normalized) * .43f;
            void Place(Site kind, Vector3 where, bool person = false)
            {
                var go = new GameObject(Id(kind));
                go.transform.SetParent(region.transform, true);
                go.transform.position = where;
                var spot = go.AddComponent<EiraExpedition>();
                spot.site = kind;
                spot.region = region;
                spot.dock = walk[0];
                spot.station = walk[6];
                spot.SetRuntimeId(Id(kind));
                spot.SetRuntimePriority(4);
                if (person)
                    spot.resident = EiraAppearance.Spawn(go.transform, kind == Site.Junco);
                else if (kind == Site.Roll || kind == Site.Stay)
                    spot.marker = EiraAppearance.Supplies(go.transform, kind == Site.Roll);
                else if (sign && sign.TryGetComponent<MeshFilter>(out var mesh) && sign.TryGetComponent<MeshRenderer>(out var paint))
                {
                    var board = new GameObject("Señal de mantenimiento");
                    board.transform.SetParent(go.transform, false);
                    board.transform.localScale = sign.lossyScale * .65f;
                    board.AddComponent<MeshFilter>().sharedMesh = mesh.sharedMesh;
                    board.AddComponent<MeshRenderer>().sharedMaterials = paint.sharedMaterials;
                    EiraAppearance.Notches(board.transform, mesh.sharedMesh.bounds.max.y);
                    spot.marker = board;
                }
                spot.Refresh();
            }
            Place(Site.Dock, walk[1].position + edge);
            Place(Site.Anchor, walk[6].position + edge);
            Place(Site.Junco, walk[8].position + edge, true);
            // Eje transitable del meandro medido hasta el refugio. El poste de viaje queda en su orilla.
            Vector3 landing = new Vector3(-3.19f, dry.position.y, 17.57f);
            Vector3 ledger = new Vector3(-2.08f, dry.position.y, 17.14f);
            Place(Site.Refuge, landing + Vector3.forward * .17f, true);
            Place(Site.Roll, ledger + Vector3.forward * .16f);
            Place(Site.Back, ledger + Vector3.forward * .16f);
            Place(Site.Offer, walk[8].position - edge);
            Place(Site.Stay, walk[9].position - edge);
        }

        public override Vector3 InteractionPoint => transform.position + Vector3.up * .38f;
        public override string Prompt => site switch {
            Site.Dock => "Seguir la ruta cartografiada a la estación",
            Site.Back => "Llamar al ancla para volver a la estación",
            Site.Anchor => Has(Chart) ? "Volver al embarcadero por el canal" : "Activar el ancla de retorno",
            Site.Junco => Has(Rescued) ? "Entregar la declaración de Eira" : "Escuchar a la mujer de la estación",
            Site.Roll => "Leer el libro de guardias y la ficha de la venda",
            Site.Refuge => "Contrastar la ficha y abrir el refugio",
            Site.Offer => "Ofrecer a Junco un arraigo en Valdara",
            _ => "Dejar a Junco provisiones para quedarse en la estación"
        };
        bool Ready => site switch {
            Site.Dock => Has(Chart),
            Site.Back => Has(Anchor) && Has(Rescued),
            Site.Anchor => Has(Chart) || (Has(Trail) && !Has(Anchor)),
            Site.Junco => Has(Anchor) && (!Has(Encounter) || (Has(Rescued) && !Has(Witness))),
            Site.Roll => Has(Encounter) && !Has(Register),
            Site.Refuge => Has(Register) && !Has(Rescued),
            _ => Has(Witness) && !Decided
        };
        public override Availability GetAvailability(Interactor actor, out string reason)
        {
            reason = null;
            return Ready ? Availability.Ready : Availability.Hidden;
        }
        void Update() => Refresh();
        void Refresh()
        {
            if (resident)
            {
                bool seen = site == Site.Junco ? Has(Anchor) && !Has(Accepted) : Has(Encounter) && !Has(Rescued);
                if (walkAway > 0)
                {
                    walkAway = Mathf.Max(0f, walkAway - Time.deltaTime);
                    resident.transform.position = Vector3.Lerp(transform.position, departure, 1f - walkAway / 1.8f);
                    seen = walkAway > 0;
                }
                if (resident.activeSelf != seen) resident.SetActive(seen);
            }
            bool markVisible = Ready || (site == Site.Anchor && Has(Anchor));
            if (marker && marker.activeSelf != markVisible) marker.SetActive(markVisible);
        }
        public override IInteractionSession Interact(Interactor actor)
        {
            if (!Ready || !actor) return null;
            if (site == Site.Back || (Has(Chart) && (site == Site.Dock || site == Site.Anchor)))
            {
                Transform landing = site == Site.Anchor ? dock : station;
                actor.Motor.Teleport(landing.position, landing.rotation);
                GameAudio.PlayAt(SoundKeys.BellAnswer, landing.position);
                Messages.Show(site == Site.Back ? "El ancla de las dos muescas te devuelve a la estación." : site == Site.Dock ? "El canal marcado por Mora sale a la estación." : "Las dos muescas señalan el embarcadero.");
                return null;
            }
            string flag, title, words;
            switch (site)
            {
                case Site.Anchor:
                    flag = Anchor; title = "Ancla de las dos muescas";
                    words = "La campanilla contesta. El ancla fija las tablas hasta el refugio. La estación queda junto a la caseta.";
                    GameAudio.PlayAt(SoundKeys.BellAnswer, transform.position); break;
                case Site.Junco when !Has(Encounter):
                    flag = Encounter; title = "Una guardiana en la estación";
                    words = "«Tengo los recuerdos de Eira, pero estos juncos los planté yo. Ella sigue al norte, en las tablas secas. Busca en el libro quién le vendó la mano»."; break;
                case Site.Roll:
                    flag = Register; title = "El libro de las guardias";
                    words = "Ocho meses de entregas de agua y raciones. La sanadora dibujó la cicatriz en media luna bajo el pulgar de Eira; hay una entrega firmada esta mañana."; break;
                case Site.Refuge:
                    flag = Rescued; title = "Eira sale del refugio";
                    words = "Eira muestra la media luna bajo el pulgar. «Yo firmé el reparto. Puedo volver por tus tablas. Dile a la guardiana que sus juncos nos dieron agua limpia»."; break;
                case Site.Junco:
                    flag = Witness; title = "El nombre que elige Junco";
                    words = "«Me llamaré Junco. Si me ofrecéis sitio, me gustaría conocer Valdara. Si no, quiero cuidar esta toma de agua. Déjame provisiones en el banco»."; break;
                case Site.Offer:
                    flag = Accepted; title = "Junco acepta el arraigo";
                    words = "Junco apoya la mano en el poste. «Sí, elijo ir. En el pozo habrá cosas que aprender». La señal del ancla guarda su nombre."; break;
                case Site.Stay:
                    flag = Staying; title = "Junco conserva la estación";
                    words = "Junco recoge las provisiones. «Aquí planté mi primer junco. Quiero seguir cuidándolo. Dale a Mora recuerdos míos»."; break;
                default: return null;
            }
            if (resident && site == Site.Refuge)
            {
                var path = region.transform.Find("El camino de vuelta de las tablas secas");
                if (path)
                {
                    departure = path.position;
                    Vector3 along = Vector3.ProjectOnPlane(departure - transform.position, Vector3.up);
                    if (along.sqrMagnitude > .001f) resident.transform.rotation = Quaternion.LookRotation(along);
                    var animator = resident.GetComponent<Animator>();
                    if (animator) animator.SetFloat("Paso", 1f);
                    walkAway = 1.8f;
                }
            }
            GameState.SetFlag(flag);
            Notebook.NotePlace(title, words);
            Messages.Show(words);
            if (Decided)
            {
                GameState.SetFlag(Return);
                Notebook.NotePlace("Regreso a Valdara", "Eira tomó el camino seguro. Busca a las hermanas junto al pozo de la plaza.");
            }
            Notebook.SetObjective(Has(Return) ? "Reúnete con Eira y Mora junto al pozo de Valdara." : Question);
            region.SaveCheckpoint(title);
            return null;
        }
    }
}
