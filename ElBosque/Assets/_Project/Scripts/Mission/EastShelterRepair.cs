using ElBosque.Audio;
using ElBosque.Combat;
using ElBosque.Core;
using ElBosque.Interaction;
using ElBosque.Player;
using ElBosque.UI;
using UnityEngine;

namespace ElBosque.Mission
{
    /// <summary>El solar que quedó vacío en C01 se convierte en un resguardo de camino tras el pacto.</summary>
    public sealed class EastShelterRepair : MonoBehaviour
    {
        public const string Surveyed = "epilogo.cobertizo.cimientos", Carried = "epilogo.cobertizo.travesano",
            Seated = "epilogo.cobertizo.encaje", Repaired = "epilogo.cobertizo.reparado";
        public const string SurveySpot = "epilogo.cobertizo.solar", TimberSpot = "epilogo.cobertizo.madera",
            RopeSpot = "epilogo.cobertizo.maroma", BenchSpot = "epilogo.cobertizo.banco";
        public enum Work { Survey, Timber, Rope, Rest }

        CatMotor cat;
        PlayerInputReader input;
        SaveSystem saves;
        Transform beam, roof, frame, bench, socket, timber, ropeFoot;
        Material wood;
        LineRenderer line;
        Vector3 pullStart, pullDirection;
        bool pulling, seated, carried, finished;
        float pullDistance;

        public static string Guide => GameState.Reached(Repaired) ? null
            : GameState.Reached(Seated) ? "La maroma sigue en el solar del este. Puedo izar el techo hasta la estaca."
            : GameState.Reached(Carried) ? "Llevo el travesaño. El encaje está en el cimiento del cobertizo."
            : GameState.Reached(Surveyed) ? "Junto al solar hay un travesaño que aún sirve."
            : "En la calle de Pip quedaron las piedras del viejo cobertizo. Podría acercarme a verlas.";
        public static string Target => GameState.Reached(Repaired) ? null : GameState.Reached(Seated) ? RopeSpot
            : GameState.Reached(Carried) ? SurveySpot : GameState.Reached(Surveyed) ? TimberSpot : SurveySpot;

        public static void Install(HeartJourney journey, CatMotor motor)
        {
            var old = FindAnyObjectByType<ObjetoAusenteCorto>(FindObjectsInactive.Include);
            if (!old || !motor) return;
            Transform source = old.transform.Find("Cobertizo que no encaja");
            if (!source) return;
            var root = new GameObject("Resguardo del camino del este").transform;
            root.SetPositionAndRotation(old.transform.position, old.transform.rotation);
            root.localScale = old.transform.lossyScale;
            root.SetParent(journey.transform, true);
            old.Settle();
            root.gameObject.AddComponent<EastShelterRepair>().Build(source, motor);
        }

        Transform Group(string title, Transform parent, Vector3 point)
        {
            var part = new GameObject(title).transform;
            part.SetParent(parent, false);
            part.localPosition = point;
            return part;
        }

        static void CopyPart(MeshFilter original, Transform parent)
        {
            var item = new GameObject(original.name).transform;
            item.SetParent(parent, false);
            item.SetLocalPositionAndRotation(original.transform.localPosition, original.transform.localRotation);
            item.localScale = original.transform.localScale;
            item.gameObject.AddComponent<MeshFilter>().sharedMesh = original.sharedMesh;
            item.gameObject.AddComponent<MeshRenderer>().sharedMaterials = original.GetComponent<MeshRenderer>().sharedMaterials;
        }

        Transform Board(string name, Transform parent, Vector3 position, Vector3 size)
        {
            var part = GameObject.CreatePrimitive(PrimitiveType.Cube);
            part.name = name;
            var collision = part.GetComponent<Collider>();
            collision.enabled = false;
            Destroy(collision);
            part.transform.SetParent(parent, false);
            part.transform.localPosition = position;
            part.transform.localScale = size;
            part.GetComponent<MeshRenderer>().sharedMaterial = wood;
            return part.transform;
        }

        void Station(Transform anchor, string id, Work action)
        {
            anchor.gameObject.AddComponent<EastShelterStation>().Configure(this, id, action);
        }

        void Build(Transform source, CatMotor motor)
        {
            cat = motor;
            input = cat.GetComponent<PlayerInputReader>();
            saves = FindAnyObjectByType<SaveSystem>();
            frame = Group("Pies derechos", transform, Vector3.zero);
            roof = Group("Cubierta de tejas recuperadas", transform, Vector3.zero);
            foreach (var mesh in source.GetComponentsInChildren<MeshFilter>(true))
            {
                if (mesh.name == "Cimiento") CopyPart(mesh, transform);
                else if (mesh.name == "Estructura")
                {
                    CopyPart(mesh, frame);
                    wood = mesh.GetComponent<MeshRenderer>().sharedMaterial;
                }
                else if (mesh.name.StartsWith("Tejado_", System.StringComparison.Ordinal) || mesh.name == "Cumbrera")
                    CopyPart(mesh, roof);
            }
            socket = Group("Caja del travesaño", transform, new Vector3(-.7f,.43f,-.85f));
            Station(socket, SurveySpot, Work.Survey);
            timber = Group("Madero sobre caballetes", transform, new Vector3(-2.60f,.35f,-1.16f));
            Station(timber, TimberSpot, Work.Timber);
            for (int side = -1; side <= 1; side += 2)
                Board("Caballetes", timber, new Vector3(side*.46f,-.17f,0), new Vector3(.115f,.31f,.46f));
            beam = Board("Viga con espiga", timber, Vector3.zero, new Vector3(1.48f,.13f,.16f));
            var brake = Group("Quijada de la polea", transform, new Vector3(.85f,.49f,-.76f));
            Station(brake, RopeSpot, Work.Rope);
            ropeFoot = Board("Estaca de amarre", transform, new Vector3(.95f,.16f,-2.68f), new Vector3(.13f,.34f,.13f));
            line = brake.gameObject.AddComponent<LineRenderer>();
            line.useWorldSpace = true;
            line.sharedMaterial = wood;
            line.widthMultiplier = .035f;
            line.positionCount = 3;
            line.numCornerVertices = 3;
            bench = Group("Banco bajo el alero", transform, new Vector3(0,0,-.18f));
            Board("Asiento", bench, Vector3.up*.32f, new Vector3(1,.07f,.33f));
            foreach (float x in new[] { -.39f,.39f })
                Board("Pie", bench, new Vector3(x,.15f,0), new Vector3(.105f,.31f,.29f));
            Station(Group("Extremo del banco", bench, new Vector3(0,.42f,-.38f)), BenchSpot, Work.Rest);
            Refresh();
        }

        void Refresh()
        {
            seated = GameState.Reached(Seated);
            carried = GameState.Reached(Carried);
            finished = GameState.Reached(Repaired);
            bool surveyed = GameState.Reached(Surveyed);
            frame.gameObject.SetActive(surveyed);
            roof.gameObject.SetActive(seated);
            timber.gameObject.SetActive(surveyed && !seated);
            bench.gameObject.SetActive(finished);
            ropeFoot.gameObject.SetActive(seated);
            line.enabled = seated;
            beam.SetParent(seated ? frame : carried ? cat.transform : timber, false);
            beam.localScale = new Vector3(1.48f,.13f,.16f);
            beam.SetLocalPositionAndRotation(seated ? new Vector3(0,1.38f,-.72f) :
                carried ? new Vector3(.27f,.60f,.06f) : Vector3.zero, carried && !seated ? Quaternion.Euler(0,68,-13) : Quaternion.identity);
            PoseRoof(finished ? 1f : 0f);
        }

        void PoseRoof(float t)
        {
            roof.localRotation = Quaternion.Euler(Mathf.Lerp(-19f, 0f, t),0,0);
            roof.localPosition = Vector3.down * Mathf.Lerp(.36f, 0f, t);
            var high = transform.TransformPoint(.90f, Mathf.Lerp(.91f,1.47f,t), -.72f);
            line.SetPosition(0, roof.TransformPoint(.78f,1.52f,-.64f));
            line.SetPosition(1, high);
            line.SetPosition(2, pulling ? cat.transform.TransformPoint(.20f,.44f,.05f) :
                finished ? ropeFoot.position : transform.TransformPoint(.86f,.47f,-.90f));
        }

        void Mark(string flag, string note)
        {
            GameState.SetFlag(flag);
            Notebook.NotePlace("El cobertizo del este", note);
            Messages.Show(note);
            if (saves) saves.RequestSave("Resguardo del camino del este", string.Empty);
        }

        internal bool Available(Work action) => action switch {
            Work.Survey => !GameState.Reached(Surveyed),
            Work.Timber => GameState.Reached(Surveyed) && !carried,
            Work.Rope => seated && !finished && !pulling,
            Work.Rest => finished,
            _ => false
        };

        internal void Use(Work action)
        {
            if (!Available(action)) return;
            switch (action)
            {
                case Work.Survey:
                    Mark(Surveyed,"Quedan las cajas de los postes. Con el travesaño de los caballetes puedo levantar un alero para quien pase.");
                    break;
                case Work.Timber:
                    Mark(Carried,"El madero encaja por el lado de la espiga. Llévalo a las piedras de la esquina delantera.");
                    break;
                case Work.Rope:
                    pullStart = cat.transform.position;
                    pullDirection = Vector3.ProjectOnPlane(ropeFoot.position - pullStart, Vector3.up);
                    pullDistance = pullDirection.magnitude;
                    if (pullDistance < .65f)
                    {
                        Messages.Show("Acércate al casquillo junto al poste para agarrar la maroma con recorrido.");
                        return;
                    }
                    pullDirection /= pullDistance;
                    pulling = true;
                    Messages.Show("La maroma está tensa. Camina hasta la estaca que sobresale enfrente para izar y amarrar el techo.");
                    return;
                case Work.Rest:
                    if (cat.TryGetComponent<Health>(out var health) && health.Current < health.Max)
                    {
                        health.Restore();
                        if (saves) saves.RequestSave("Descanso en el cobertizo del este", string.Empty);
                    }
                    Messages.Show("El banco está seco bajo el alero. Recuperas el aliento y los corazones.");
                    GameAudio.PlayAt(SoundKeys.StepWood, bench.position);
                    return;
            }
            Refresh();
        }

        void Update()
        {
            if (!cat || finished || !carried || Time.timeScale == 0 || cat.IsLocked || (input && !input.IsGameplay)) return;
            if (!seated)
            {
                Vector3 delta = cat.transform.position - socket.position;
                if (Mathf.Abs(delta.y) > 1.15f || new Vector2(delta.x,delta.z).sqrMagnitude > .85f*.85f) return;
                GameAudio.PlayAt(SoundKeys.Repair, socket.position);
                Mark(Seated,"La espiga asienta en el poste. Falta tensar la maroma del otro extremo.");
                Refresh();
                return;
            }
            if (!pulling) return;
            Vector3 offset = Vector3.ProjectOnPlane(cat.transform.position - pullStart, Vector3.up);
            float distance = Vector3.Dot(offset,pullDirection);
            if ((offset - distance * pullDirection).sqrMagnitude > 1.7f*1.7f || distance < -1f)
            {
                pulling = false;
                PoseRoof(0);
                Messages.Show("La cuerda se afloja. Puedes volver a tomarla junto al poste.");
                return;
            }
            float tension = Mathf.Clamp01(distance / pullDistance);
            PoseRoof(tension);
            if (tension < .90f || Vector3.ProjectOnPlane(cat.transform.position-ropeFoot.position,Vector3.up).sqrMagnitude > .70f*.70f) return;
            pulling = false;
            GameAudio.PlayAt(SoundKeys.Repair, ropeFoot.position);
            Mark(Repaired,"La lazada aguanta. El camino de Pip vuelve a tener un cobertizo abierto, con un banco a cubierto para los viajeros.");
            Refresh();
        }

        void OnDestroy()
        {
            if (beam && cat && beam.parent == cat.transform) Destroy(beam.gameObject);
        }
    }
}
