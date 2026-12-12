using ElBosque.Core;
using UnityEngine;

namespace ElBosque.Regiones.Cumbres
{
    internal static class HogarDeNara
    {
        internal static void Montar(Transform room, Transform cup, InteriorKit kit)
        {
            const string decoracion = "Invierno en casa de Nara";
            if (!room || !kit || room.Find(decoracion)) return;

            var hogar = new GameObject(decoracion).transform;
            hogar.SetParent(room, false);
            foreach (Transform objeto in room)
            {
                var punto = objeto.localPosition;
                switch (objeto.name)
                {
                    case "VentanalDeNara":
                        bool oeste = punto.x < -3.5f;
                        float giro = oeste ? -90f : 0f;
                        if (kit.Place("VidrieraDeLaNevada", hogar, punto, giro))
                        {
                            OcultarMalla(objeto);
                            if (punto.x < 0f)
                                kit.Place("CortinasDeLana", hogar, punto, giro);
                        }
                        break;
                    case "TazaDelTaller":
                        kit.Replace(objeto == cup ? "TazaDeNara" : "TazaDeAlma", objeto);
                        break;
                }
            }

            if (kit.Place("DespensaDeInvierno", hogar, new Vector3(-3.35f, .812f, .27f), -90f))
                OcultarMalla(room.Find("Conservas"));
            if (kit.Place("HuertoDeVentana", hogar, new Vector3(-3.36f, .008f, 1.73f)))
            {
                OcultarMalla(room.Find("Maceta_De_Altura"));
                OcultarMalla(room.Find("Cojin_De_Flores"));
            }

            kit.Place("PuertaDeLaCampanera", hogar, Vector3.zero);
            kit.Place("RetabloDeLasTablillas", hogar, Vector3.zero);
            kit.Place("RepisaDeAfinacion", hogar, new Vector3(.05f, 2.052f, 2.683f));
            kit.Place("PañoDeLasDosTazas", hogar, new Vector3(-1.67f, .81f, .70f));
            kit.Place("AlfombraDeTelar", hogar, new Vector3(-1.42f, .012f, .68f));
            for (int x = -3; x <= 3; x += 2)
                kit.Place("FrisoDelTaller", hogar, new Vector3(x, 2.68f, 2.812f));
        }

        static void OcultarMalla(Transform objeto)
        {
            if (objeto && objeto.TryGetComponent<MeshRenderer>(out var malla))
                malla.enabled = false;
        }
    }
}
