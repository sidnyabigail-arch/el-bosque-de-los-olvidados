using ElBosque.Cameras;
using ElBosque.Combat;
using ElBosque.Core;
using ElBosque.Dialogue;
using ElBosque.Interaction;
using ElBosque.Mission;
using UnityEngine;
using UnityEngine.UIElements;

namespace ElBosque.UI
{
    /// <summary>Rótulo de tinta en la esquina del HUD. La aguja se orienta según la cámara actual.</summary>
    internal sealed class ObjectiveNotice : VisualElement
    {
        const float CardWidthFraction = .35f;
        const float CardMaxWidth = 540f;
        const float SideInset = 28f;
        const float Delay = 24f;
        const float ProgressMetres = 2f;
        readonly FloodedVillage flooded;
        readonly bool inGarden;
        readonly Transform player;
        readonly Camera camera;
        readonly Label message;
        readonly Label toast;
        readonly VisualElement hud;
        readonly VisualElement eleccionDeArraigo;
        readonly VisualElement notebookPanel;
        readonly VisualElement bearing;
        readonly Transform plaza;
        readonly Transform retreat, nightPip;
        readonly Transform flowersSouth, flowersEast, gardenStairs, westBend, westBank;
        readonly Transform claroDelMojon;
        readonly Transform stoneBridge, libraryBridge, libraryStairs, millFootbridge, millNorthLamp;
        readonly Corteza[] enemies;
        readonly Color ink = new Color32(28, 22, 28, 249);
        readonly Color gold = new Color32(238, 186, 97, 255);

        ValdaraGuide previous;
        string previousGardenHint;
        float idle;
        float bestDistance = float.PositiveInfinity;
        float reveal;
        float nextLookup;
        Transform destination;
        bool besideInspection;

        public ObjectiveNotice(VisualElement hud, Transform player, Camera camera)
        {
            this.hud = hud;
            eleccionDeArraigo = hud.Q("anchorChoice");
            notebookPanel = hud.Q("notebook");
            toast = hud.Q<Label>("toast");
            toast.style.whiteSpace = WhiteSpace.Normal;
            toast.style.unityTextAlign = TextAnchor.MiddleCenter;
            this.player = player;
            if (player.gameObject.scene.name == "AldeaSumergida") flooded = Object.FindAnyObjectByType<FloodedVillage>();
            inGarden = player.gameObject.scene.name == GardenPassage.Garden;
            this.camera = camera;
            if (inGarden)
            {
                const string terracePath = "Mundo/Fuente/La luz que repite/Flores hacia la terraza/";
                westBend = GameObject.Find(terracePath + "Recodo de las conchas")?.transform;
                westBank = GameObject.Find(terracePath + "Paso oeste del brocal")?.transform;
                flowersSouth = GameObject.Find("Mundo/Fuente/La luz que repite/Flores hacia la terraza/Corolas del camino 1")?.transform;
                flowersEast = GameObject.Find("Mundo/Fuente/La luz que repite/Flores hacia la terraza/Corolas del camino 2")?.transform;
                gardenStairs = GameObject.Find("Mundo/Terraza de la Guardiana/Escalera_Terraza")?.transform;
            }
            millFootbridge = GameObject.Find("Mundo/Arraigo/" + ValdaraGuide.MillFootbridge)?.transform;
            var faroles = GameObject.Find("Mundo/Faroles");
            if (faroles != null)
                foreach (Transform farol in faroles.transform)
                    if (Vector2.Distance(new Vector2(farol.position.x, farol.position.z), new Vector2(-3.5f,55.7f)) < .6f)
                    {
                        millNorthLamp = farol;
                        break;
                    }
            stoneBridge = GameObject.Find(ValdaraGuide.StoneBridge)?.transform;
            libraryBridge = GameObject.Find(ValdaraGuide.LibraryBridge)?.transform;
            libraryStairs = GameObject.Find(ValdaraGuide.LibraryStairs)?.transform;
            var arrival = GameObject.Find("Llegada a la plaza");
            if (arrival != null) plaza = arrival.transform;
            nightPip = GameObject.Find("Mundo/Sector de Pip")?.transform.Find("Pip");
            var safe = GameObject.Find(NightSequence.RetreatPointName);
            if (safe != null) retreat = safe.transform;
            foreach (var encounter in Object.FindObjectsByType<EncounterController>(FindObjectsInactive.Include))
            {
                if (encounter.PersistentId != ValdaraGuide.ClaroDelMojon) continue;
                claroDelMojon = encounter.transform;
                break;
            }
            enemies = Object.FindObjectsByType<Corteza>(FindObjectsInactive.Include);
            name = "objectiveNotice";
            pickingMode = PickingMode.Ignore;
            style.position = Position.Absolute;
            style.top = 24f;
            style.right = SideInset;
            style.width = Length.Percent(CardWidthFraction * 100f);
            style.maxWidth = CardMaxWidth;
            style.minHeight = 70f;
            style.display = DisplayStyle.None;
            style.flexDirection = FlexDirection.Row;
            style.alignItems = Align.Center;
            style.paddingLeft = 23f;
            style.paddingRight = 27f;
            style.paddingTop = 9f;
            style.paddingBottom = 12f;
            generateVisualContent += PaintPaper;
            hud.Insert(0, this);

            bearing = new VisualElement { name = "objectiveBearing", pickingMode = PickingMode.Ignore };
            bearing.style.width = 29f;
            bearing.style.height = 29f;
            bearing.style.flexShrink = 0;
            bearing.style.marginRight = 10f;
            bearing.style.display = DisplayStyle.None;
            bearing.generateVisualContent += PaintBearing;
            Add(bearing);

            message = new Label { name = "objectiveText", pickingMode = PickingMode.Ignore };
            message.style.whiteSpace = WhiteSpace.Normal;
            message.style.flexShrink = 1;
            message.style.fontSize = 37f;
            message.style.color = (Color)new Color32(255, 245, 222, 255);
            var assets = PauseMenuAssets.Load();
            if (assets != null && assets.textFont != null)
                message.style.unityFontDefinition = FontDefinition.FromFont(assets.textFont);
            Add(message);
        }

        public void Tick(bool exploring, CameraDirector director)
        {
            bool comparandoDestinos = eleccionDeArraigo != null && !eleccionDeArraigo.ClassListContains("hidden");
            bool notebookOpen = notebookPanel != null && !notebookPanel.ClassListContains("hidden");
            if (notebookOpen || comparandoDestinos || !GameSettings.ShowObjective || director.Reading || director.ActiveInspection is WitnessInspection || Cinematics.Playing || Cutscene.AnyPlaying)
            {
                style.display = DisplayStyle.None;
                FitToast(false);
                return;
            }
            bool porch = director.Zone != null && director.Zone.ZoneId == "valdara.porche_pip";
            ValdaraGuide current = flooded ? (flooded.InCampaign ? ValdaraGuide.Flooded(flooded) : default) : player.gameObject.scene.name switch
            {
                "PantanoOlvido" => ValdaraGuide.Swamp(),
                "JardinUltimo" => ValdaraGuide.Garden(),
                "Valdara" => ValdaraGuide.Current(director.CombatActive, porch,
                    director.Zone != null && director.Zone.ZoneId == "valdara.biblioteca.archivo", player.position),
                "Sandbox" => ValdaraGuide.Current(director.CombatActive, porch, false, player.position),
                _ => ValdaraGuide.RegionalObjective()
            };
            style.display = string.IsNullOrEmpty(current.Text) ? DisplayStyle.None : DisplayStyle.Flex;
            FitToast(!string.IsNullOrEmpty(current.Text));
            if (string.IsNullOrEmpty(current.Text)) return;

            // La ficha de INS ocupa la esquina derecha. Conserva ambas lecturas en esquinas opuestas.
            bool inspecting = director.ActiveInspection != null;
            if (inspecting != besideInspection)
            {
                besideInspection = inspecting;
                StyleLength automatic = new StyleLength(StyleKeyword.Auto);
                style.left = inspecting ? new StyleLength(SideInset) : automatic;
                style.right = inspecting ? automatic : new StyleLength(SideInset);
            }

            bool fawn = inGarden && GardenFawnInvestigation.Investigating;
            string precise = fawn ? GardenFawnInvestigation.NextHint : null;
            if (current.Text != previous.Text || current.Target != previous.Target || current.Alternative != previous.Alternative || previousGardenHint != precise)
            {
                if (current.Text != previous.Text) reveal = 1f;
                message.text = current.Text;
                previous = current;
                previousGardenHint = precise;
                destination = null;
                bestDistance = float.PositiveInfinity;
                idle = 0f;
                nextLookup = 0f;
            }
            if (reveal > 0f)
            {
                reveal = Mathf.Max(0f, reveal - Time.deltaTime / 0.42f);
                style.opacity = 1f - 0.10f * reveal;
                style.translate = new Translate(director.ReducedTransitions ? 0f : 12f * reveal * reveal, 0f);
            }
            if (!exploring || current.Target == null)
            {
                if (fawn && message.text != current.Text) message.text = current.Text;
                bearing.style.display = DisplayStyle.None;
                return;
            }

            // Elige entre destinos válidos en intervalos, sigue al actor móvil cada fotograma.
            nextLookup -= Time.deltaTime;
            if (nextLookup <= 0f)
            {
                nextLookup = 0.45f;
                Transform next = FindDestination(current);
                if (next != destination)
                {
                    destination = next;
                    idle = 0f;
                    bestDistance = float.PositiveInfinity;
                }
            }
            if (destination == null || !destination.gameObject.activeInHierarchy)
            {
                if (fawn && message.text != current.Text) message.text = current.Text;
                bearing.style.display = DisplayStyle.None;
                return;
            }

            Vector3 punto = current.Target == ValdaraGuide.LibraryBridgeToPlaza
                ? destination.TransformPoint(Vector3.right * ValdaraGuide.LibraryDeckHalfLength) : destination.position;
            Vector3 delta = Vector3.ProjectOnPlane(punto - player.position, Vector3.up);
            float distance = delta.magnitude;
            if (distance < bestDistance - ProgressMetres)
            {
                idle = 0f;
                bestDistance = distance;
            }
            else idle += Time.deltaTime;

            if (fawn)
            {
                string clue = idle >= Delay ? precise : current.Text;
                if (message.text != clue) message.text = clue;
            }
            bool point = idle >= Delay && distance > 2.2f;
            bearing.style.display = point ? DisplayStyle.Flex : DisplayStyle.None;
            if (point)
            {
                Vector3 forward = Vector3.ProjectOnPlane(camera.transform.forward, Vector3.up).normalized;
                float degrees = Vector3.SignedAngle(forward, delta, Vector3.up);
                bearing.style.rotate = new Rotate(new Angle(degrees, AngleUnit.Degree));
            }
        }

        void FitToast(bool cardVisible)
        {
            if (toast.ClassListContains("hidden")) return;
            float width = hud.contentRect.width;
            if (width <= 0f || float.IsNaN(width)) return;
            // El aviso de guardado está centrado. Reserva la esquina en ambos lados para ISO e INS.
            float card = Mathf.Min(width * CardWidthFraction, CardMaxWidth);
            float space = cardVisible ? width - 2f * (SideInset + card + 14f) : width - 2f * SideInset;
            toast.style.maxWidth = Mathf.Max(1f, space);
        }

        Transform FindDestination(ValdaraGuide guide)
        {
            if (inGarden && (guide.Target == GardenFawnInvestigation.Fawn || guide.Target == GardenPassage.Sign))
            {
                if (gardenStairs && player.position.z > gardenStairs.position.z + 1.2f) return gardenStairs;
                if (westBend && player.position.z > westBend.position.z + .25f) return westBend;
                if (westBank && player.position.z > westBank.position.z + .18f) return westBank;
            }
            if (inGarden && guide.Target.StartsWith("jardin.ciclo.", System.StringComparison.Ordinal))
            {
                if (flowersSouth && player.position.z < -.8f && player.position.x < 3.1f) return flowersSouth;
                if (flowersEast && player.position.z < -.15f) return flowersEast;
                if (gardenStairs && player.position.z < gardenStairs.position.z - .35f) return gardenStairs;
            }
            if (guide.Target == ValdaraGuide.EstriboDelMolino) return RouteProgress.EstriboAlTope;
            if (guide.Target == ValdaraGuide.ClaroDelMojon) return claroDelMojon;
            if (guide.Target == ValdaraGuide.MillFootbridge) return millFootbridge;
            if (guide.Target == ValdaraGuide.MillNorthLamp) return millNorthLamp ? millNorthLamp : stoneBridge;
            if (guide.Target == ValdaraGuide.StoneBridge) return stoneBridge;
            if (guide.Target == ValdaraGuide.LibraryBridge || guide.Target == ValdaraGuide.LibraryBridgeToPlaza) return libraryBridge;
            if (guide.Target == ValdaraGuide.LibraryStairs) return libraryStairs;
            if (guide.Target == "Llegada a la plaza") return plaza;
            if (guide.Target == "Pip" && GameState.HasFlag(NightSequence.WakeFlag) && nightPip && nightPip.gameObject.activeInHierarchy)
                return nightPip;
            if (guide.Target == NightSequence.RetreatPointName) return retreat;
            Transform nearest = null;
            float nearestDistance = float.PositiveInfinity;
            if (guide.Target == "Corteza")
            {
                foreach (Corteza enemy in enemies)
                    if (enemy != null && enemy.isActiveAndEnabled && !enemy.IsDisarmed
                        && enemy.Current != Corteza.State.Dormant) Consider(enemy.transform);
            }
            else
            {
                var active = InteractableRegistry.All;
                for (int i = 0; i < active.Count; i++)
                {
                    if (active[i] is Talker npc && (npc.DisplayName == guide.Target || (npc.Conversation && npc.Conversation.name == guide.Target))) Consider(npc.transform);
                    else if (active[i] is PersistentInteractable item &&
                        (item.PersistentId == guide.Target || (guide.Alternative != null && item.PersistentId == guide.Alternative)))
                        Consider(item.transform);
                }
            }
            return nearest;

            void Consider(Transform candidate)
            {
                float distance = (candidate.position - player.position).sqrMagnitude;
                if (distance >= nearestDistance) return;
                nearestDistance = distance;
                nearest = candidate;
            }
        }

        void PaintPaper(MeshGenerationContext context)
        {
            // Silueta de pincel seco. Un solo relleno y dos trazos se ajustan al alto que ocupe el texto.
            var p = context.painter2D;
            float w = layout.width;
            float h = layout.height;
            if (!(w > 0f && h > 0f)) return;
            p.fillColor = ink;
            p.BeginPath();
            p.MoveTo(new Vector2(12f, 3f));
            p.LineTo(new Vector2(w * 0.34f, 1f));
            p.LineTo(new Vector2(w - 4f, 3f));
            p.LineTo(new Vector2(w - 7f, h * 0.39f));
            p.LineTo(new Vector2(w, h * 0.47f));
            p.LineTo(new Vector2(w - 9f, h - 5f));
            p.LineTo(new Vector2(w * 0.44f, h - 1f));
            p.LineTo(new Vector2(2f, h - 3f));
            p.LineTo(new Vector2(7f, h * 0.59f));
            p.LineTo(new Vector2(2f, h * 0.55f));
            p.ClosePath();
            p.Fill();
            p.strokeColor = gold;
            p.lineWidth = 2f;
            p.BeginPath();
            p.MoveTo(new Vector2(8f, h - 5f));
            p.LineTo(new Vector2(w * 0.28f, h - 4f));
            p.Stroke();
        }

        void PaintBearing(MeshGenerationContext context)
        {
            var p = context.painter2D;
            p.fillColor = gold;
            p.BeginPath();
            p.MoveTo(new Vector2(14.5f, 1f));
            p.LineTo(new Vector2(25f, 26f));
            p.LineTo(new Vector2(14.5f, 20f));
            p.LineTo(new Vector2(4f, 26f));
            p.ClosePath();
            p.Fill();
        }
    }
}
