using ElBosque.Core;
using UnityEngine;

namespace ElBosque.Mission
{
    /// <summary>La cocina copiada y el comedor familiar comparten carpintería, pero solo el primero duplica la taza.</summary>
    internal static class CasasDeAlma
    {
        internal static void Cocina(Transform sala)
        {
            if (!sala || sala.Find("CocinaDelRecuerdo")) return;
            var casa = InteriorKit.Load(sala, "LasDosCasas_v1");
            if (!casa) return;
            var hogar = casa.Place("CocinaDelRecuerdo", sala, Vector3.zero);
            var tela = InteriorKit.Load(hogar, "CasaNaraInvierno_v1");
            if (tela)
            {
                // Se deja el cristal en la pared oriental, enfrente del hogar, según el croquis de C13.02.
                tela.Place("CortinasDeLana", hogar, new Vector3(2.865f, .38f, 0), 90);
                tela.Place("AlfombraDeTelar", hogar, new Vector3(.13f, .003f, .41f));
                tela.Place("PañoDeLasDosTazas", hogar, new Vector3(.12f, .805f, .401f));
            }
            InteriorKit.Lamp(hogar, new Vector3(.1f, 1.93f, .31f), new Color(1,.78f,.52f), 5.4f, 3.1f);
            InteriorKit.Lamp(hogar, new Vector3(2.43f, 1.37f, 0), new Color(.60f,.80f,1), 3.6f, 1.35f);
        }

        internal static void Reencuentro(Transform sala, Transform mesa)
        {
            if (!sala || !mesa || sala.Find("RegresoDeAlma")) return;
            var casa = InteriorKit.Load(sala, "LasDosCasas_v1");
            if (!casa) return;
            var hogar = casa.Place("RegresoDeAlma", sala, Vector3.zero);
            var viaje = InteriorKit.Load(hogar, "CasaNaraInvierno_v1");
            if (viaje)
            {
                // Cada asiento recupera su propia taza de Cumbres, en el tablero y con los giros originales.
                foreach (Transform pieza in mesa)
                    if (pieza.name == "TazaDelTaller")
                        viaje.Replace(pieza.localPosition.x < 0f ? "TazaDeNara" : "TazaDeAlma", pieza);
                viaje.Place("PañoDeLasDosTazas", mesa, new Vector3(0,.803f,0));
                viaje.Place("VidrieraDeLaNevada", hogar, new Vector3(2.59f,.95f,.10f),90);
                viaje.Place("CortinasDeLana", hogar, new Vector3(2.59f,.95f,.10f),90);
            }
            InteriorKit.Lamp(hogar, new Vector3(0,1.94f,-1.24f), new Color(1,.74f,.46f),4.7f,2.12f);
            InteriorKit.Lamp(hogar, new Vector3(-1.11f,1.82f,2.43f), new Color(1,.79f,.6f),3.2f,1.63f);
        }
    }
}
