using ElBosque.Cameras;
using ElBosque.Interaction;
using UnityEngine;

namespace ElBosque.EditorTools
{
    /// <summary>
    /// Parte de P03 del sandbox (§13.1, §15.3): la casa se convierte en zona TER y su diario en
    /// inspección INS desde TER; un cartel junto al sendero prueba INS desde ISO.
    /// </summary>
    public static partial class SandboxBuilder
    {
        static void BuildP03(Transform world, Transform house, CameraDirector director)
        {
            BuildHouseZone(house);
            BuildDiaryInspection(house, director);
            BuildTrailSign(world, director);
        }

        static void BuildHouseZone(Transform house)
        {
            // Volumen interior (entre muros). Para volver a ISO hay que salir 0,6 m más allá (§11.8).
            Transform zone = Group("Zona TER", house);
            var volume = zone.gameObject.AddComponent<BoxCollider>();
            volume.isTrigger = true;
            volume.center = new Vector3(0f, 1.1f, 0f);
            volume.size = new Vector3(4.3f, 2.2f, 3.3f);
            var cameraZone = zone.gameObject.AddComponent<CameraZone>();
            SetString(cameraZone, "zoneId", "sandbox.casa");
        }

        static void BuildDiaryInspection(Transform house, CameraDirector director)
        {
            Transform diary = house.Find("Mesa/Diario");

            // El gato se coloca delante de la mesa y mira al norte; la cámara queda «sobre el diario».
            Transform actor = Group("Punto del gato (diario)", house);
            actor.localPosition = new Vector3(0.75f, 0f, 0f);
            Transform socket = Group("Cámara INS (diario)", house);
            socket.position = diary.position + new Vector3(0f, 0.33f, -0.28f);
            socket.rotation = Quaternion.LookRotation(diary.position - socket.position);

            var inspection = diary.gameObject.AddComponent<InspectionPoint>();
            SetString(inspection, "persistentId", "sandbox.diario");
            SetString(inspection, "label", "diario");
            SetString(inspection, "title", "Diario de la molinera");
            SetString(inspection, "body", "«El mecanismo sigue la casa que recuerda, no la que está delante. He marcado la conexión del este para no volver a perderla».");
            SetRef(inspection, "director", director);
            SetRef(inspection, "actorPoint", actor);
            SetRef(inspection, "cameraSocket", socket);
            SetRef(inspection, "subject", diary);
        }

        static void BuildTrailSign(Transform world, CameraDirector director)
        {
            Material wood = Mat("MaderaCalida", new Color(0.55f, 0.36f, 0.22f));
            Material paper = Mat("Papel", new Color(0.92f, 0.86f, 0.7f));
            Transform sign = Group("Cartel del sendero", world);
            sign.localPosition = new Vector3(-2.6f, 0f, -10f);
            Primitive(PrimitiveType.Cylinder, "Poste", sign, new Vector3(0f, 0.5f, 0f), new Vector3(0.08f, 0.5f, 0.08f), wood);
            GameObject board = Box("Tablero", sign, new Vector3(0f, 0.85f, -0.05f), new Vector3(0.7f, 0.4f, 0.05f), wood);
            Part(PrimitiveType.Cube, "Papel", sign, new Vector3(0f, 0.85f, -0.08f), new Vector3(0.6f, 0.3f, 0.01f), paper);

            Transform actor = Group("Punto del gato (cartel)", sign);
            actor.localPosition = new Vector3(0f, 0f, -0.75f);
            Transform socket = Group("Cámara INS (cartel)", sign);
            socket.localPosition = new Vector3(0f, 0.8f, -0.68f);
            socket.rotation = Quaternion.LookRotation(board.transform.position - socket.position);

            var inspection = sign.gameObject.AddComponent<InspectionPoint>();
            SetString(inspection, "persistentId", "sandbox.cartel");
            SetString(inspection, "label", "cartel");
            SetString(inspection, "title", "Cartel del sendero");
            SetString(inspection, "body", "Valdara, al norte.\nSigue las piedras blancas y no te fíes de las curvas.");
            SetRef(inspection, "director", director);
            SetRef(inspection, "actorPoint", actor);
            SetRef(inspection, "cameraSocket", socket);
            SetRef(inspection, "subject", board.transform);
            SetRef(inspection, "point", board.transform);
        }
    }
}
