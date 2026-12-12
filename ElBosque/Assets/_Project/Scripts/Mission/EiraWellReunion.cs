using System.Collections.Generic;
using ElBosque.Core;
using ElBosque.Interaction;
using ElBosque.Player;
using ElBosque.UI;
using UnityEngine;

namespace ElBosque.Mission
{
    /// <summary>El encuentro opcional de las hermanas en el brocal, antes o después del pacto.</summary>
    [DefaultExecutionOrder(185)]
    public sealed class EiraWellReunion : PersistentInteractable
    {
        public const string Well = "valdara.eira.junto_al_pozo";
        const string Film = "eira.conversacion_del_pozo";
        static readonly Vector3 MeetingPlace = new(-2.85f, .02f, -2.7f);
        public static bool Awaiting => GameState.Reached(EiraExpedition.Return) &&
                                       !GameState.Reached(EiraExpedition.Chart);
        internal static bool NearWell(Vector3 position) => (position - MeetingPlace).sqrMagnitude < 81f;

        readonly List<Renderer> hiddenForFilm = new();
        readonly List<SeatedFigure> figures = new();
        GameObject mora;
        GameObject eira;
        GameObject junco;
        CatMotor cat;
        Cutscene film;
        bool pending;

        public static void Install(SwampInvestigation region)
        {
            EiraTrailReading.Install(region);
            if (!GameState.Reached(EiraExpedition.Return)) return;
            var plaza = region.transform.parent.Find("Plaza");
            if (!plaza || plaza.GetComponentInChildren<EiraWellReunion>(true)) return;
            var gathering = new GameObject("Eira junto al pozo");
            gathering.transform.SetParent(plaza, true);
            // El torno del Subbosque queda al este y la tapa al sur. El lado suroeste deja ambos pasos libres.
            gathering.transform.position = MeetingPlace;
            var reunion = gathering.AddComponent<EiraWellReunion>();
            reunion.SetRuntimeId(Well);
            reunion.SetRuntimePriority(4);
            reunion.Prepare(plaza);
        }

        void Prepare(Transform plaza)
        {
            cat = FindAnyObjectByType<CatMotor>();
            eira = EiraAppearance.Spawn(transform);
            Seat(eira, new Vector3(-.78f, 0, .22f), 126);
            if (GameState.Reached(EiraExpedition.Accepted))
            {
                junco = EiraAppearance.Spawn(transform, true);
                Seat(junco, new Vector3(.87f, 0, .22f), -126);
            }

            // El modelo aislado comparte el vestuario de la Mora que el jugador conoció.
            // Su rutina, diálogos y posición de campaña siguen a cargo de la propia aldeana.
            var original = plaza.Find("Mora (plaza)/Mora/Visual");
            mora = Instantiate(original.gameObject, transform, false);
            mora.name = "Mora con el mapa";
            Seat(mora, new Vector3(.02f, 0, .60f), 176);
            mora.SetActive(false);

            var reader = FindAnyObjectByType<MoraMapReading>(FindObjectsInactive.Include);
            if (reader)
            {
                var sheet = new GameObject("Mapa desplegado en el brocal");
                sheet.transform.SetParent(transform, false);
                sheet.transform.localPosition = new Vector3(.04f, .046f, .19f);
                sheet.transform.localRotation = Quaternion.Euler(90, -14, 0);
                sheet.transform.localScale = new Vector3(.58f, .43f, 1);
                sheet.AddComponent<MeshFilter>().sharedMesh = reader.GetComponent<MeshFilter>().sharedMesh;
                var copy = sheet.AddComponent<MeshRenderer>();
                var source = reader.GetComponent<MeshRenderer>();
                copy.sharedMaterial = source.sharedMaterial;
                var ink = new MaterialPropertyBlock();
                source.GetPropertyBlock(ink);
                copy.SetPropertyBlock(ink);
            }
        }

        void Seat(GameObject actor, Vector3 position, float yaw)
        {
            actor.transform.SetLocalPositionAndRotation(position, Quaternion.Euler(0, yaw, 0));
            var acting = actor.AddComponent<NpcAnimator>();
            acting.SetMoving(false);
            figures.Add(new SeatedFigure(actor.transform));
        }

        public override string Prompt => Awaiting ? "Escuchar a Eira y Mora junto al pozo" : "Consultar la ruta de Eira";
        public override Vector3 InteractionPoint => transform.position + new Vector3(0, .4f, -.26f);
        public override Availability GetAvailability(Interactor actor, out string reason)
        {
            reason = null;
            return !pending && GameState.Reached(EiraExpedition.Return) ? Availability.Ready : Availability.Hidden;
        }

        public override IInteractionSession Interact(Interactor actor)
        {
            if (GetAvailability(actor, out _) != Availability.Ready) return null;
            if (!Awaiting)
            {
                Messages.Show("Eira: «En el embarcadero, busca mi señal de dos muescas. Desde allí puedes ir por el canal hasta la estación y volver».");
                return null;
            }
            if (GameState.IsConsumed(Film))
            {
                Finish();
                return null;
            }
            pending = true;
            film = Cutscene.CreateManual(gameObject, Film, actor.Motor);
            // Ver la hoja por el hombro libre. Desde el sur, un contraplano bajo queda detrás de la cabeza del gato.
            float flank = actor.Motor.transform.position.x >= transform.position.x ? -1f : 1f;
            film.Steps.Add(new CutsceneStep {
                kind = CutsceneStepKind.Shot, frame = CutsceneFrame.Follow, target = transform,
                from = new Vector3(1.28f * flank, 1.96f, -2.45f), lookAt = new Vector3(.04f, .31f, .30f),
                fieldOfView = 40f, blend = .38f, stillWhenReduced = true
            });
            Line(.25f, 3.4f, "Mora", "Aquí está el pozo. Desde este lado del mapa yo ya no sabía seguirte.");
            Line(3.85f, 4.2f, "Eira", "Nos turnábamos para llevar agua. Yo hacía dos muescas en cada poste, por si venías detrás.");
            Line(8.25f, 3.25f, "Mora", "Dos muescas… ¿Me enseñas por dónde volvías?");
            Line(11.7f, 3.5f, "Eira", "Por este canal. Dame el lápiz y te dibujo las dos orillas.");
            float end = 15.4f;
            if (junco)
            {
                Line(end, 3.7f, "Junco", "¿Me guardáis un sitio? Del pozo para allá todavía me pierdo.");
                Line(end + 3.9f, 3.5f, "Mora", "Ven, Junco. Eira dibuja el canal y tú me enseñas dónde crecen tus juncos.");
                end += 7.6f;
            }
            film.Steps.Add(new CutsceneStep { kind = CutsceneStepKind.ReturnToGame, start = end, seconds = .55f });
            film.Finished.AddListener(Finish);
            film.Play();
            return null;
        }

        void Line(float start, float duration, string speaker, string words)
        {
            film.Steps.Add(new CutsceneStep {
                kind = CutsceneStepKind.Line, start = start, seconds = duration, speaker = speaker, text = words,
                target = (speaker == "Mora" ? mora : speaker == "Eira" ? eira : junco).transform
            });
        }

        void LateUpdate()
        {
            if (!pending && cat && (cat.transform.position - transform.position).sqrMagnitude > 625f) return;
            if (pending && film && film.IsPlaying && !mora.activeSelf)
            {
                foreach (var npc in FindObjectsByType<NpcAnimator>(FindObjectsInactive.Exclude))
                {
                    if (npc.name != "Mora" && npc.name != "Mora del solar") continue;
                    foreach (var visible in npc.GetComponentsInChildren<Renderer>())
                    {
                        if (visible.forceRenderingOff) continue;
                        hiddenForFilm.Add(visible);
                        visible.forceRenderingOff = true;
                    }
                }
                mora.SetActive(true);
            }
            foreach (var figure in figures) figure.Pose();
        }

        void Finish()
        {
            pending = false;
            RestoreMora();
            if (GameState.Reached(EiraExpedition.Chart)) return;
            GameState.SetFlag(EiraExpedition.Chart);
            Notebook.NotePlace("El canal de las dos muescas", "Eira dibujó el canal con Mora junto al pozo. El poste de dos muescas del embarcadero y el de la estación de mantenimiento permiten cruzarlo en ambos sentidos.");
            Notebook.NotePlace("Las hermanas junto al pozo", GameState.Reached(EiraExpedition.Accepted)
                ? "Mora y Eira volvieron a abrir el mapa. Junco se presentó con su propio nombre y las tres empezaron a dibujar juntas."
                : "Mora escuchó a su hermana contar cómo llevaban el agua. Junco eligió cuidar los juncos en la estación.");
            Notebook.SetObjective(ValdaraGuide.Current(position: transform.position).Text);
            var saves = FindAnyObjectByType<SaveSystem>();
            if (saves) saves.RequestSave("La ruta que dibujaron Mora y Eira");
        }

        void RestoreMora()
        {
            if (mora) mora.SetActive(false);
            foreach (var visible in hiddenForFilm) if (visible) visible.forceRenderingOff = false;
            hiddenForFilm.Clear();
        }

        protected override void OnDisable()
        {
            RestoreMora();
            base.OnDisable();
        }

        // En este rig genérico, las tres figuras comparten los nombres de los huesos del FBX de Mora.
        // El torso conserva la respiración de reposo. Los pies descansan junto al mapa sobre el suelo.
        sealed class SeatedFigure
        {
            readonly Transform model;
            readonly Transform[] hips = new Transform[2], knees = new Transform[2], feet = new Transform[2];
            public SeatedFigure(Transform actor)
            {
                model = actor;
                var bones = actor.GetComponentsInChildren<Transform>(true);
                for (int i = 0; i < 2; ++i)
                {
                    string side = i == 0 ? "Left" : "Right";
                    hips[i] = System.Array.Find(bones, b => b.name == side + "UpLeg");
                    knees[i] = System.Array.Find(bones, b => b.name == side + "Leg");
                    feet[i] = System.Array.Find(bones, b => b.name == side + "Foot");
                }
            }
            public void Pose()
            {
                if (!model.gameObject.activeInHierarchy || !feet[0] || !feet[1]) return;
                for (int i = 0; i < 2; ++i)
                {
                    var outward = model.right * (i == 0 ? -1f : 1f);
                    Aim(hips[i], knees[i], model.forward + outward * .62f - Vector3.up * .16f);
                    Aim(knees[i], feet[i], -outward * .83f + model.forward * .16f - Vector3.up * .46f);
                }
                float lift = model.parent.position.y + .035f - Mathf.Min(feet[0].position.y, feet[1].position.y);
                model.position += Vector3.up * lift;
            }
            static void Aim(Transform bone, Transform tip, Vector3 direction)
            {
                if (!bone || !tip) return;
                bone.rotation = Quaternion.FromToRotation(tip.position - bone.position, direction) * bone.rotation;
            }
        }
    }
}
