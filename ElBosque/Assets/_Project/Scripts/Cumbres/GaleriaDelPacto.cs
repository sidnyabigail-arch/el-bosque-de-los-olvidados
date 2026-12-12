using ElBosque.Core;
using UnityEngine;

namespace ElBosque.Regiones.Cumbres
{
    internal static class GaleriaDelPacto
    {
        internal static void Montar(Transform room, Transform gate, Transform[] apoyos, InteriorKit kit)
        {
            const string nombre = "Galería del pacto nevado";
            if (!room || !gate || !kit || room.Find(nombre)) return;
            var grupo = new GameObject(nombre).transform;
            grupo.SetParent(room, false);
            for (int x = 5; x <= 11; x += 2)
            {
                kit.Place("TramoDeBoveda", grupo, new Vector3(x, 0f, 0f));
                kit.Place("GuiaDeBronce", grupo, new Vector3(x, .007f, -.62f));
                kit.Place("GuiaDeBronce", grupo, new Vector3(x, .007f, .62f));
            }
            foreach (float x in new[] { 5.2f, 8f, 10.85f })
            {
                if (kit.Place("FarolDeBoveda", grupo, new Vector3(x, 2.42f, 0f)))
                    InteriorKit.Lamp(grupo, new Vector3(x, 2.48f, 0f), new Color(1f, .76f, .48f), 3.4f, .85f);
            }
            foreach (float x in new[] { 5.15f, 7.52f, 9.67f, 11.55f })
                kit.Place("ApliqueDeNicho", grupo, new Vector3(x, 1.63f, .848f));
            foreach (float x in new[] { 6.1f, 8.35f, 10.9f })
                kit.Place("ApliqueDeNicho", grupo, new Vector3(x, 1.63f, -.848f), 180f);
            kit.Place("CartelaMemoria", grupo, new Vector3(8.8f, 1.22f, -0.853f), 180f);
            kit.Place("CartelaCambio", grupo, new Vector3(9.48f, 1.22f, -0.853f), 180f);
            kit.Place("CartelaDespedida", grupo, new Vector3(10.16f, 1.22f, -0.853f), 180f);
            kit.Place("CartelaLlave", grupo, new Vector3(8.34f, 1.22f, 0.853f), 0f);
            kit.Place("PortadaDeLosTestigos", grupo, new Vector3(12f, 0f, 0f), 0f);
            // La hoja física tiene un giro local de +90 grados.
            kit.Place("HerrajesDelPorton", gate, Vector3.zero, -90f);
            for (int lado = -1; lado <= 1; lado += 2)
            {
                for (int x = 13; x <= 17; x += 2)
                    kit.Place("PretilNevado", grupo, new Vector3(x, 0f, lado), lado < 0 ? 180f : 0f);
                foreach (float x in new[] { 12.8f, 15.35f })
                    kit.Place("BalizaDelDeshielo", grupo, new Vector3(x, .71f, lado * 1.06f));
            }
            // El mirador conserva los pivotes animados por NaraTower. Solo cambia su talla.
            if (apoyos != null && apoyos.Length > 0 && apoyos[0])
            {
                var saliente = apoyos[0].parent.Find("Saliente de los tres apoyos");
                if (saliente && saliente.TryGetComponent<MeshRenderer>(out var roca))
                {
                    kit.Place("IslaDeLosApoyos", saliente.parent, saliente.localPosition);
                    roca.enabled = false;
                }
                foreach (var apoyo in apoyos)
                {
                    if (!apoyo) continue;
                    foreach (var antiguo in apoyo.GetComponentsInChildren<MeshRenderer>(true))
                        antiguo.enabled = false;
                    kit.Place("CampanarioDeEnlace", apoyo, Vector3.zero);
                }
            }
            kit.Place("CrestasDelHorizonte", grupo, new Vector3(33f, -3.8f, 11f));
            kit.Place("CrestasDelHorizonte", grupo, new Vector3(37f, -4.5f, -12f), 180f);
        }
    }
}
