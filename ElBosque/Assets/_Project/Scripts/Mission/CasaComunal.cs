using ElBosque.Core;
using UnityEngine;
using UnityEngine.Rendering;

namespace ElBosque.Mission
{
    internal sealed class CasaComunal : MonoBehaviour
    {
        Transform norte, sur, este, oeste, techo;

        internal static void Montar(Transform room, InteriorKit kit)
        {
            if (!room || !kit || room.GetComponent<CasaComunal>()) return;
            bool vestibulo = room.name == "El vestíbulo";
            if (!vestibulo && room.name != "El sótano") return;

            var sala = room.gameObject.AddComponent<CasaComunal>();
            Transform Frente(string pieza, Vector3 punto, float giro)
                => kit.Place(pieza, room, punto, giro);

            sala.norte = Frente("HastialComunal", new Vector3(0, 0, 3.8f), 0);
            sala.sur = Frente("HastialComunal", new Vector3(0, 0, -3.8f), 180);
            sala.este = Frente("LateralComunal", new Vector3(4.4f, 0, 0), 90);
            sala.oeste = Frente("LateralComunal", new Vector3(-4.4f, 0, 0), -90);
            sala.techo = Frente("CubiertaDelRefugio", Vector3.zero, 0);

            kit.Place("PuertaDeTablones", sala.sur, Vector3.zero);
            if (vestibulo)
            {
                kit.Place("ParedDelRoble", sala.norte, Vector3.zero);
                kit.Place("PuertaDeTablones", sala.norte, Vector3.right * 2.81f);
                kit.Place("SenalDelSotano", sala.norte, Vector3.right * 3.72f);
                kit.Place("BancoDeMantas", sala.oeste, Vector3.right * .30f);
                kit.Place("RegistroDeFamilias", sala.este, Vector3.left * .10f);
                kit.Place("CaminoDeLaAsamblea", room, Vector3.back * 1.44f);
            }
            else
            {
                kit.Place("PozoDeDistribucion", room, Vector3.zero);
                kit.Place("DobleConduccion", room, Vector3.zero);
                kit.Place("FarolDeGaleria", sala.norte, Vector3.zero);
            }

            foreach (Transform hijo in room)
                if (hijo.name == "MuroDelSotano" && hijo.TryGetComponent<MeshRenderer>(out var antiguo))
                    antiguo.enabled = false;
        }

        void OnEnable() => RenderPipelineManager.beginCameraRendering += Encuadrar;
        void OnDisable() => RenderPipelineManager.beginCameraRendering -= Encuadrar;

        void Encuadrar(ScriptableRenderContext context, Camera camera)
        {
            if (camera.cameraType != CameraType.Game || camera != Camera.main || !techo) return;
            Vector3 ojo = transform.InverseTransformPoint(camera.transform.position);
            Mostrar(norte, ojo.z < 3.64f);
            Mostrar(sur, ojo.z > -3.64f);
            Mostrar(este, ojo.x < 4.24f);
            Mostrar(oeste, ojo.x > -4.24f);
            // Perfil del intradós bajo la vertiente. Retirar también el techo si
            // la cámara mira al interior desde el lado de una pared desmontada.
            float altura = 4.52f - Mathf.Clamp01(Mathf.Abs(ojo.x) / 4.49f) * 1.50f;
            Mostrar(techo, ojo.y < altura && (ojo.y < 2.88f ||
                    (Mathf.Abs(ojo.x) < 4.24f && Mathf.Abs(ojo.z) < 3.64f)));
        }

        static void Mostrar(Transform pieza, bool visible)
        {
            if (pieza.gameObject.activeSelf != visible)
                pieza.gameObject.SetActive(visible);
        }
    }
}
