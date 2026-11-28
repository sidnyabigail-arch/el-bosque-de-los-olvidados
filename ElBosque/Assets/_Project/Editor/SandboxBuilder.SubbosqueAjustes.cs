using System;
using UnityEditor;
using UnityEngine;

namespace ElBosque.EditorTools
{
    public static partial class SandboxBuilder
    {
        // Edición de nivel anterior al encargo del 24-XI. El ordinal cuenta sólo los hermanos del mismo modelo.
        static void SubColocacionesAutor(Transform mundo)
        {
            var edificios = mundo.Find("Edificios, memorias y soportes");
            var lamparas = mundo.Find("Lámparas de la ciudad archivada");
            var setas = mundo.Find("Raíces, peñas y luz del subsuelo");
            var jardines = mundo.Find("Hiedra en las juntas y flor del subsuelo");

            Transform Pieza(Transform grupo, string nombre, int ordinal)
            {
                foreach (Transform candidata in grupo)
                    if (candidata.name == nombre && ordinal-- == 0)
                        return candidata;
                throw new InvalidOperationException($"Falta {nombre} en {grupo.name} al montar la edición del Subbosque.");
            }

            Transform Mover(Transform grupo, string nombre, int ordinal, Vector3 posicion)
            {
                var pieza = Pieza(grupo, nombre, ordinal);
                pieza.localPosition = posicion;
                return pieza;
            }

            void Orientar(Transform pieza, Quaternion giro, Vector3 inspector)
            {
                pieza.localRotation = giro;
                var datos = new SerializedObject(pieza);
                datos.FindProperty("m_LocalEulerAnglesHint").vector3Value = inspector;
                datos.ApplyModifiedPropertiesWithoutUndo();
            }

            Transform Duplicar(Transform original, string nombre, int distancia, Vector3 posicion)
            {
                var copia = UnityEngine.Object.Instantiate(original.gameObject, original.parent).transform;
                copia.name = nombre;
                copia.localPosition = posicion;
                copia.SetSiblingIndex(original.GetSiblingIndex() + distancia);
                return copia;
            }

            // Edificios, memorias y soportes.
            var alfombraDelMercado0 = Mover(edificios, "Alfombra_Del_Mercado", 0, new Vector3(-5.5034423f, 0.015f, -14.4881115f));
            Orientar(alfombraDelMercado0, new Quaternion(0f, -0.087088f, 0f, 0.9962006f), new Vector3(0f, -9.992f, 0f));
            var arcoRotoB0 = Mover(edificios, "Arco_Roto_B", 0, new Vector3(-16.582f, 0.456f, 0.98652f));
            Orientar(arcoRotoB0, new Quaternion(0f, -0.2004415f, 0f, 0.9797057f), new Vector3(0f, -23.126f, 0f));
            arcoRotoB0.localScale = new Vector3(1.4784582f, 1.3152694f, 1f);
            var casaDeTeja0 = Mover(edificios, "Casa_De_Teja", 0, new Vector3(-11.63545f, 1.367f, 10.509605f));
            casaDeTeja0.localScale = new Vector3(1f, 0.67247f, 1f);
            var casaDeLaFotografia0 = Mover(edificios, "Casa_De_La_Fotografia", 0, new Vector3(-14.472078f, 1.415f, 6.061096f));
            casaDeLaFotografia0.localScale = new Vector3(1f, 0.76682f, 1f);
            var casaEcoA0 = Mover(edificios, "Casa_Eco_A", 0, new Vector3(-10.554195f, 0.41f, -0.6361294f));
            casaEcoA0.localScale = new Vector3(1f, 0.71032f, 1f);
            var casaEcoB0 = Mover(edificios, "Casa_Eco_B", 0, new Vector3(-6.09f, 2.37f, 18.54f));
            Orientar(casaEcoB0, new Quaternion(0f, -0.8300643f, 0f, -0.55766773f), new Vector3(0f, -247.789f, 0f));
            Mover(edificios, "Mesa_De_La_Emulsion", 0, new Vector3(-12.491f, 1.4f, 5.355282f));
            var estandarteDelArbol0 = Mover(edificios, "Estandarte_Del_Arbol", 0, new Vector3(2.1101935f, 5.0131183f, -6.645259f));
            Orientar(estandarteDelArbol0, new Quaternion(0.012363646f, 0.45895714f, -0.004333192f, 0.8883618f), new Vector3(1.487f, 54.647f, 0.209f));
            var estandarteDelArbol1 = Mover(edificios, "Estandarte_Del_Arbol", 1, new Vector3(-8.611693f, 1.5605814f, 6.710363f));
            Orientar(estandarteDelArbol1, new Quaternion(0.14928356f, -0.34689248f, 0.041252866f, 0.9250288f), new Vector3(17.746f, -41.369f, -1.64f));
            var estandarteDelArbol2 = Mover(edificios, "Estandarte_Del_Arbol", 2, new Vector3(4.847f, 2.071f, -12.366f));
            Orientar(estandarteDelArbol2, new Quaternion(0.04206939f, 0.33516413f, -0.027983485f, 0.940804f), new Vector3(5.619f, 39.148f, -1.408f));
            var estandarteDelArbol3 = Mover(edificios, "Estandarte_Del_Arbol", 3, new Vector3(-2.178f, 1.645f, -3.968f));
            Orientar(estandarteDelArbol3, new Quaternion(0.10940177f, -0.08658771f, -0.0038915572f, 0.9902114f), new Vector3(12.473f, -10.166f, -1.564f));
            var casaEcoA1 = Mover(edificios, "Casa_Eco_A", 1, new Vector3(-17.52f, 0.43f, 6.2f));
            Orientar(casaEcoA1, new Quaternion(0f, -0.15079996f, 0f, 0.9885643f), new Vector3(0f, -17.347f, 0f));
            casaEcoA1.localScale = new Vector3(1f, 0.61651f, 1f);
            Mover(edificios, "Lumbre del archivo", 1, new Vector3(-13.824f, 1.646f, -15.768f));
            Mover(edificios, "Lumbre del archivo", 2, new Vector3(-9.801f, 1.26f, -12.181f));
            Mover(edificios, "Lumbre del archivo", 4, new Vector3(3.727f, 4.196f, -6.944f));
            Mover(edificios, "Lumbre del archivo", 5, new Vector3(8.819f, 5.483f, -6.6363215f));

            // Hiedra en las juntas y flor del subsuelo.
            Mover(jardines, "Mata_De_Estrellas", 0, new Vector3(-13.11f, -0.026f, -21.36f));
            Mover(jardines, "Mata_De_Estrellas", 1, new Vector3(-12.706f, -0.019f, -21.884f));
            Mover(jardines, "Mata_De_Estrellas", 8, new Vector3(-6.848f, -0.0135f, -4.458f));
            Mover(jardines, "Mata_De_Estrellas", 12, new Vector3(-1.992f, 1.4078f, 3.975f));
            Mover(jardines, "Mata_De_Estrellas", 14, new Vector3(11.4f, 3.592f, 11.015f));
            Mover(jardines, "Mata_De_Estrellas", 15, new Vector3(11.957f, 3.567f, 11.097f));
            Mover(jardines, "Mata_De_Estrellas", 23, new Vector3(-9.625f, 0.5347f, 1.354f));
            Mover(jardines, "Mata_De_Estrellas", 24, new Vector3(-17.287f, 0.513f, -0.041f));

            // Lámparas de la ciudad archivada.
            Mover(lamparas, "FarolPiedra_A", 1, new Vector3(-9.648f, 0f, -17.19f));
            Mover(lamparas, "Luz sobre el pretil", 1, new Vector3(-9.648f, 1.25f, -17.19f));
            Mover(lamparas, "FarolPiedra_A", 4, new Vector3(2.3391387f, 0.01f, -10.775809f));
            Mover(lamparas, "Luz sobre el pretil", 4, new Vector3(2.3391387f, 1.07f, -10.775809f));

            // Raíces, peñas y luz del subsuelo.
            Mover(setas, "SetaBioluminiscente_A", 0, new Vector3(-12.965f, 0f, -20.794f));
            Mover(setas, "SetaBioluminiscente_A", 1, new Vector3(-17.849731f, 0.522f, -0.3118108f));
            Mover(setas, "SetaBioluminiscente_B", 1, new Vector3(-16.936f, 0.522f, -0.425f));
            Mover(setas, "SetaBioluminiscente_B", 2, new Vector3(-17.100914f, 0.522f, -0.9320925f));
            Mover(setas, "SetaBioluminiscente_A", 2, new Vector3(-16.885906f, 0.522f, -1.1003087f));
            Mover(setas, "SetaBioluminiscente_A", 3, new Vector3(-14.221f, 0f, -20.281f));
            Mover(setas, "SetaBioluminiscente_B", 3, new Vector3(-14.1284f, 0f, -19.8351f));
            Mover(setas, "SetaBioluminiscente_B", 4, new Vector3(-12.843f, 0f, -21.505f));
            Mover(setas, "SetaBioluminiscente_A", 4, new Vector3(-13.488f, -0.045f, -21.032f));
            Mover(setas, "SetaBioluminiscente_A", 5, new Vector3(-16.404f, -0.187f, -4.581f));
            Mover(setas, "SetaBioluminiscente_B", 5, new Vector3(-15.826057f, -0.187f, -5.108465f));
            Mover(setas, "SetaBioluminiscente_B", 6, new Vector3(-15.847343f, -0.187f, -5.108465f));
            Mover(setas, "SetaBioluminiscente_A", 6, new Vector3(-16.171148f, -0.187f, -5.055906f));
            Mover(setas, "SetaBioluminiscente_A", 7, new Vector3(-1.486f, 0f, -10.942f));
            Mover(setas, "SetaBioluminiscente_A", 11, new Vector3(2.9f, 1.392f, 1.162f));
            Mover(setas, "SetaBioluminiscente_B", 11, new Vector3(2.728736f, 1.392f, 0.5385115f));
            Mover(setas, "SetaBioluminiscente_B", 12, new Vector3(2.23018f, 1.392f, 0.16694808f));
            Mover(setas, "SetaBioluminiscente_A", 12, new Vector3(2.2189515f, 1.392f, 0.84958816f));
            Mover(setas, "SetaBioluminiscente_A", 13, new Vector3(-2.0091205f, 1.4f, 4.2074285f));
            Mover(setas, "SetaBioluminiscente_B", 13, new Vector3(-2.047f, 1.4f, 4.778f));
            Mover(setas, "SetaBioluminiscente_B", 14, new Vector3(-1.9352024f, 1.4f, 4.5238695f));
            Mover(setas, "SetaBioluminiscente_A", 14, new Vector3(-1.8458408f, 1.4f, 4.333838f));
            Mover(setas, "SetaBioluminiscente_A", 15, new Vector3(-8.7343f, 0.55f, 1.4533f));
            Mover(setas, "SetaBioluminiscente_B", 15, new Vector3(-9.132031f, 0.55f, 1.215394f));
            Mover(setas, "SetaBioluminiscente_B", 16, new Vector3(-8.982401f, 0.55f, 1.4533f));
            Mover(setas, "SetaBioluminiscente_A", 16, new Vector3(-8.6761f, 0.55f, 1.7027f));
            Mover(setas, "SetaBioluminiscente_A", 17, new Vector3(12.573f, 3.586f, 11.27f));
            Mover(setas, "SetaBioluminiscente_B", 17, new Vector3(12.438917f, 3.586f, 11.620177f));
            Mover(setas, "SetaBioluminiscente_B", 18, new Vector3(12.100885f, 3.586f, 11.831059f));
            Mover(setas, "SetaBioluminiscente_A", 18, new Vector3(12.345505f, 3.586f, 11.901476f));
            Mover(setas, "SetaBioluminiscente_A", 23, new Vector3(-7.664f, 0.004f, -4.695f));
            Mover(setas, "SetaBioluminiscente_B", 23, new Vector3(-7.3086953f, 0.004000008f, -4.364266f));
            Mover(setas, "SetaBioluminiscente_B", 24, new Vector3(-7.774313f, 0.004000008f, -4.142906f));
            Mover(setas, "SetaBioluminiscente_A", 24, new Vector3(-7.21512f, 0.004000008f, -3.9764304f));

            // Dos lámparas adicionales junto al archivo y dos duplicados de la decoración.
            var estandarte = Duplicar(Pieza(edificios, "Estandarte_Del_Arbol", 0), "Estandarte_Del_Arbol (1)", 1, new Vector3(-7.161f, 6.587f, 11.859f));
            Orientar(estandarte, new Quaternion(0.09159391f, -0.16475034f, -0.0078262575f, 0.9820421f), new Vector3(10.214f, -19.284f, -2.653f));
            var hiedra = Duplicar(Pieza(jardines, "Hiedra_De_Cornisa", 3), "Hiedra_De_Cornisa (1)", 1, new Vector3(-9.256f, 0.166f, -5.426f));
            Orientar(hiedra, new Quaternion(0f, 0.9162267f, 0f, 0.40066028f), new Vector3(0f, 132.761f, 0f));
            Duplicar(Pieza(edificios, "Lumbre del archivo", 3), "Lumbre del archivo (1)", 1, new Vector3(4.078f, 2.924f, 9.221f));
            Duplicar(Pieza(edificios, "Lumbre del archivo", 3), "Lumbre del archivo (2)", 2, new Vector3(1.905f, 2.924f, 9.105f));
        }
    }
}
