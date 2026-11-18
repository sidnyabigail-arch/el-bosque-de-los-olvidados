using ElBosque.Cameras;
using UnityEngine;

namespace ElBosque.EditorTools
{
    /// <summary>
    /// Plano de la Aldea Sumergida: lo pisable y, mientras llegan los kits, los bultos de los edificios. Todo va
    /// en píxeles de la pintura (px, py) con su altura sobre el agua; ver Art/AldeaSumergida/PLANO-SUMERGIDA.md.
    /// Alturas: pasarela del oeste 0,6; muelle 0,78; pasarelas bajas 0,7–0,75; pasarela alta 1,35; terraza del
    /// relojero 2,0; plataforma de la compuerta 1,05; techo de la compuerta 4,3; huerto 1,75; terraza del
    /// refugio 2,3.
    ///
    /// Dos superficies que se tocan a alturas distintas no caen sobre la misma línea de la pintura: el borde de
    /// arriba de un muro y su pie están en la misma vertical del mundo, pero en la pintura los separa el alto del
    /// muro. Por eso los bordes compartidos se calculan en el mundo y se pasan a píxeles a la altura de cada
    /// superficie (de ahí los decimales). Si se trazan los dos sobre la misma línea pintada, se pisan en planta.
    /// </summary>
    public static partial class SandboxBuilder
    {
        static void DefineSumergidaWalks()
        {
            // Llegada: pasarela del oeste, muelle de adoquines y embarcadero.
            // Toda pasarela empieza y acaba con un trecho llano dentro de la superficie con la que empalma, a su misma altura:
            // así las barandas se abren solas en el empalme. La pendiente va solo entre una superficie y otra.
            SWalk("Pasarela del oeste", "madera", 2f, -70, 605, 0.6f, 50, 660, 0.6f, 150, 712, 0.6f, 250, 768, 0.6f, 318, 806,
                0.66f, 352, 824, 0.78f, 388, 844, 0.78f);

            // La esquina sureste va en chaflán: ahí bajan al agua los escalones del muelle.
            SArea("Muelle", "piedra", 0.78f, 345, 822, 590, 800, 760, 800, 790, 880, 745, 940, 589, 969, 540, 955, 360, 900, 290,
                862);
            SWalk("Embarcadero", "madera", 2.2f, 690, 905, 0.78f, 785, 882, 0.78f, 823, 886, 0.6f, 880, 874, 0.6f, 925, 869,
                0.6f);

            // Del muelle a las casas: pasarela del mercader, muelle de la casa del este y enlace con la pasarela baja.
            SWalk("Pasarela del mercader", "madera", 1.6f, 752, 836, 0.78f, 758, 806, 0.78f, 750, 770, 0.7f, 740, 720, 0.7f, 730,
                690, 0.7f);
            SWalk("Muelle de la casa del este", "madera", 1.6f, 706, 672, 0.7f, 786, 705, 0.7f);
            SWalk("Enlace con la pasarela baja", "madera", 1.4f, 715, 676, 0.7f, 728, 640, 0.72f, 765, 608, 0.75f, 800, 592,
                0.75f);
            SWalk("Pasarela baja", "madera", 1.8f, 838, 584, 0.75f, 740, 558, 0.75f, 645, 532, 0.75f);

            // Arriba: escalera central, pasarela alta hasta la casa del relojero y su terraza.
            SWalk("Escalera central", "madera", 1.5f, 690, 531, 0.75f, 748, 460, 1.35f, 763.2f, 452.7f, 1.35f);
            SWalk("Pasarela alta", "madera", 1.8f, 748, 460, 1.35f, 790, 440, 1.35f, 880, 415, 1.35f, 965, 400, 1.35f, 1040, 408,
                1.35f, 1100, 398, 1.35f, 1180, 392, 1.35f, 1218, 395, 1.35f);

            // Escalera del relojero: del borde norte de la pasarela alta al borde del frente de la terraza, donde la pinta el concepto.
            SWalk("Escalera del relojero", "madera", 1.6f, 1134.5f, 388.1f, 1.35f, 1141, 380, 1.35f, 1164.7f, 317.4f, 2f, 1170.2f,
                310.6f, 2f);

            // Terraza de la casa del relojero, en las coordenadas de la pieza (origen en el píxel (1090, 290) a 2,0 m, giro -8°):
            // franja del frente x 0…3, z -1,7…-0,7 y costado derecho x 2…3, z -0,7…2,1.
            SArea("Terraza del relojero", "madera", 2f, 1107.4f, 320.4f, 1255.2f, 312.8f, 1243.4f, 294.9f, 1097.1f, 302.4f);
            SArea("Costado del relojero", "madera", 2f, 1194.8f, 297.4f, 1243.4f, 294.9f, 1211.8f, 246.7f, 1164.4f, 249.1f);

            // Salida hacia las Cumbres del Eco. La subida sale por el hueco del costado de la terraza del relojero y baja por el
            // risco hasta el rincón de atrás del techo de la compuerta; pasa al oeste de la escalera del risco, sin cruzarse.
            SWalk("Subida al risco", "piedra", 1.3f, 1217, 289, 2f, 1282.3f, 285.6f, 2f, 1301.3f, 292.7f, 2.47f, 1257.5f, 311.6f,
                3.87f, 1273.8f, 318.7f, 4.3f, 1286.8f, 332.5f, 4.3f);

            // Techo de la compuerta, en las coordenadas de la pieza (origen en el píxel (1395, 600) al nivel del agua, giro +30°):
            // x -2,83…3,25, z -2,08…0,9. El pretil va por el frente y por la izquierda; el borde de atrás queda abierto.
            SArea("Rellano de la compuerta", "piedra", 4.3f, 1204.4f, 371, 1521.3f, 436.1f, 1582.5f, 380.5f, 1272.5f, 319);

            // La escalera del risco nace en el borde de atrás del techo, como en la pintura, y sube 0,40 por metro.
            SWalk("Escalera del risco", "piedra", 1.5f, 1399.1f, 355, 4.3f, 1392, 345, 4.3f, 1377, 300, 4.74f, 1348, 260, 5.15f,
                1387, 215, 5.66f, 1422, 170, 6.17f, 1442, 135, 6.57f, 1472, 95, 7.04f, 1502, 50, 7.57f, 1532, 10, 8.06f, 1562, -30,
                8.57f);

            // Compuerta. La bajada desde la pasarela alta no está en la pintura (hace falta para llegar andando): baja entre la
            // esquina del porche de la casa de piedra y la subida al risco. La pasarela de la compuerta sale del porche de la casa
            // y acaba en el desembarco de piedra que rodea el contrafuerte; de ahí se pasa a la plataforma del torno.
            SWalk("Bajada a la compuerta", "madera", 1.1f, 1164.6f, 392.9f, 1.35f, 1170, 418.5f, 1.35f, 1174.5f, 481.8f, 1.05f,
                1164, 509.7f, 1.05f);
            SWalk("Pasarela de la compuerta", "madera", 1.6f, 1103.8f, 506.7f, 1.05f, 1160.5f, 519.6f, 1.05f, 1171.4f, 547.5f,
                1.05f, 1158.7f, 568.1f, 1.05f);

            // Desembarco y plataforma comparten el borde que va de la esquina del contrafuerte (B) al murete del frente.
            SArea("Desembarco de la compuerta", "piedra", 1.05f, 1135, 558, 1173.4f, 554.4f, 1214.2f, 587.9f, 1165, 640, 1135,
                600);
            SArea("Plataforma de la compuerta", "piedra", 1.05f, 1214.2f, 587.9f, 1277.6f, 578, 1340, 615, 1225, 655, 1165, 640);

            // Refugio. La senda sale del costado norte de la pasarela del oeste, sube por la orilla y llega al rellano con musgo
            // que hay al pie de la escalera; el huerto y la terraza comparten el muro que los separa (mismo borde en el mundo).
            SWalk("Senda de la orilla", "tierra", 1.6f, -34.8f, 621.1f, 0.6f, -92, 545, 0.75f, -45, 480, 0.95f, 35, 415, 1.2f, 100,
                372, 1.5f, 128, 340, 1.75f, 150.8f, 338.1f, 1.75f);
            SWalk("Rellano del refugio", "piedra", 1.6f, 128, 340, 1.75f, 200, 334, 1.75f, 280.7f, 326.2f, 1.75f);
            SWalk("Escalera de la terraza", "piedra", 1.5f, 229.5f, 324.3f, 1.75f, 231.6f, 317, 1.75f, 243.2f, 251, 2.3f, 245.5f,
                243.3f, 2.3f);
            SArea("Huerto del refugio", "piedra", 1.75f, 255.3f, 327.1f, 280.5f, 275.5f, 345, 269.8f, 455, 251.5f, 455, 300);
            SArea("Terraza del refugio", "piedra", 2.3f, 125, 240, 105, 212, 150, 170, 420, 150, 455, 225, 345, 243, 265, 250, 220,
                252);
        }

        /// <summary>
        /// Coloca un edificio con el centro de su planta en el píxel dado, a la altura dada: la pieza del kit si
        /// ya existe (con las que la acompañan en el mismo origen) o, mientras no, un bulto del tamaño aproximado.
        /// </summary>
        static void SBlock(Transform parent, string name, float px, float py, float h, Vector3 size, float yaw, Material material, params string[] pieces)
            => SBlock(parent, name, px, py, h, false, size, yaw, material, pieces);

        /// <summary>
        /// Con <paramref name="onStilts"/>, el píxel se da a la altura del suelo del edificio (h) pero la pieza
        /// nace en el agua, con sus pilotes: se coloca en esa vertical, a y = 0.
        /// </summary>
        static void SBlock(Transform parent, string name, float px, float py, float h, bool onStilts, Vector3 size, float yaw, Material material, params string[] pieces)
        {
            Vector3 foot = SPx(px, py, h);
            if (pieces.Length > 0 && HasSumergidaPiece(pieces[0]))
            {
                Transform group = Group(name, parent);
                if (onStilts) foot.y = 0f;
                group.SetLocalPositionAndRotation(foot, Quaternion.Euler(0f, yaw, 0f));
                foreach (string piece in pieces) SKit(piece, group, Vector3.zero);
                sumergidaBuildings[name] = group;
                SOccluder(group, pieces, foot.y);
                return;
            }
            // El bulto solo se ve: como las piezas, no lleva colisión (las barandas ya cierran las pasarelas).
            Object.DestroyImmediate(Box(name + " (bulto)", parent, foot + Vector3.up * (size.y / 2f), size, material, yaw).GetComponent<Collider>());
        }

        /// <summary>
        /// Hace que un edificio se desvanezca cuando tapa al gato: IsoOccluder y una caja a la altura del tejado,
        /// metida hacia dentro de la planta y siempre por encima de la cabeza de quien pase por debajo o al lado,
        /// que es lo que detecta la cámara. Una caja más baja corta el paso: la comprobación del plano lo delata.
        /// </summary>
        static void SOccluder(Transform group, string[] pieces, float baseHeight)
        {
            var bounds = new Bounds();
            bool any = false;
            foreach (string piece in pieces)
            {
                if (!HasSumergidaPiece(piece)) continue;
                if (any) bounds.Encapsulate(SumergidaBounds(piece));
                else bounds = SumergidaBounds(piece);
                any = true;
            }
            if (!any) return;
            // Lo pisable que caiga dentro de la planta del edificio (su terraza, su techo, la pasarela que lo roza) manda:
            // la caja empieza 1,15 m por encima, sobre la cabeza del gato. Si no cabe caja, el edificio no se desvanece.
            float walk = float.MinValue;
            for (int i = 0; i <= 6; i++)
                for (int j = 0; j <= 6; j++)
                {
                    var local = new Vector3(Mathf.Lerp(bounds.min.x, bounds.max.x, i / 6f), 0f, Mathf.Lerp(bounds.min.z, bounds.max.z, j / 6f));
                    float? height = SWalkHeight(group.TransformPoint(local));
                    if (height != null) walk = Mathf.Max(walk, height.Value);
                }
            float top = bounds.max.y, bottom = Mathf.Max(bounds.center.y, 2.5f - baseHeight, walk + 1.15f - baseHeight);
            if (top - bottom < 0.3f) return;
            group.gameObject.AddComponent<IsoOccluder>();
            var box = new GameObject("Ocultación").AddComponent<BoxCollider>();
            box.transform.SetParent(group, false);
            box.center = new Vector3(bounds.center.x, (top + bottom) / 2f, bounds.center.z);
            box.size = new Vector3(bounds.size.x * 0.75f, top - bottom, bounds.size.z * 0.75f);
        }

        /// <summary>
        /// Bultos de los edificios, para comprobar la cámara y la composición antes de tener los kits. Se
        /// sustituyen por las piezas reales zona a zona.
        /// </summary>
        static void BuildSumergidaBlockout(Transform world)
        {
            Transform guides = Group("Edificios", world);
            Material wall = Mat("Sumergida guia muro", new Color(0.78f, 0.74f, 0.66f));
            Material stone = Mat("Sumergida guia piedra", new Color(0.66f, 0.63f, 0.6f));
            Material roof = Mat("Sumergida guia teja", new Color(0.66f, 0.3f, 0.27f));

            // Las casas van donde el kit de casas las midió sobre la pintura (diccionario SITIO de
            // Art/scripts/sumergida_casas.py, 2026-11-18): el píxel es el de su origen a ras de agua (la cabaña, en su
            // suelo) y el giro, con la cumbrera a lo largo de x y un alero como frente.

            // Giro medido por el kit de hitos (SITIO de sumergida_hitos.py): la pintura enseña más costado izquierdo del que
            // da −8° (frente de 94 px y costado de 36).
            SBlock(guides, "Torre del reloj", 749, 303, 0f, new Vector3(2.4f, 7f, 2.4f), -20f, stone, "Torre_Reloj", "Torre_Reloj_Esfera", "Torre_Campana");
            SBlock(guides, "Casa central", 646, 497, 0f, new Vector3(5.6f, 3f, 4f), -43f, wall, "Casa_Central");
            SBlock(guides, "Casa de la chimenea", 547, 561, 0f, new Vector3(5f, 2.4f, 3.6f), -40f, wall, "Casa_Chimenea");
            SBlock(guides, "Casa del sur", 600, 734, 0f, new Vector3(5f, 2f, 3.4f), 40f, wall, "Casa_Sur");
            SBlock(guides, "Casa del este", 874, 707, 0f, new Vector3(4f, 2.6f, 3.2f), 44f, wall, "Casa_Este");
            SBlock(guides, "Casa de piedra", 1020, 545, 0f, new Vector3(5f, 2.8f, 3.6f), -45f, stone, "Casa_Piedra");
            SBlock(guides, "Casa bajo el relojero A", 851, 450, 0f, new Vector3(3.4f, 2.2f, 3f), -22f, wall, "Casa_Baja_A");
            SBlock(guides, "Casa bajo el relojero B", 1015, 430, 0f, new Vector3(3.8f, 2.2f, 3f), 49f, wall, "Casa_Baja_B");
            // La casa del relojero va sobre pilotes: su píxel es el del suelo de la casa, a 2,0 m.
            SBlock(guides, "Casa del relojero", 1090, 290, 2f, true, new Vector3(6f, 4f, 4f), -8f, wall, "Casa_Relojero");
            // El engranaje de la fachada es pieza aparte, con el origen en su eje (EJE_ENGRANAJE del kit de hitos), y gira.
            if (sumergidaBuildings.TryGetValue("Casa del relojero", out Transform clockmaker) && HasSumergidaPiece("Casa_Relojero_Engranaje"))
            {
                GameObject gear = SKit("Casa_Relojero_Engranaje", clockmaker, new Vector3(-0.16f, 2.8f, -0.85f));
                Set(gear.AddComponent<ElBosque.Mission.Spinner>(), "degreesPerSecond", p => p.vector3Value = new Vector3(0f, 0f, 14f));
            }
            SBlock(guides, "Casa del norte", 583, 286, 0f, new Vector3(4.4f, 2.2f, 3.2f), 44f, wall, "Casa_Norte");
            SBlock(guides, "Casa del oeste A", 166, 466, 0f, new Vector3(2.6f, 1.8f, 2.4f), 40f, wall, "Casa_Oeste_A");
            SBlock(guides, "Casa del oeste B", 262, 470, 0f, new Vector3(4f, 2f, 3f), 46f, wall, "Casa_Oeste_B");
            SBlock(guides, "Compuerta", 1395, 600, 0f, new Vector3(6f, 4.3f, 5f), 30f, stone, "Compuerta", "Compuerta_Porton", "Compuerta_Mecanismo");
            SBlock(guides, "Cabaña del refugio", 295, 204, 2.3f, new Vector3(3.6f, 2.6f, 2.8f), -18f, wall, "Cabana_Refugio");
            SBlock(guides, "Depósito de agua", 402, 195, 2.3f, new Vector3(1.4f, 2.4f, 1.4f), 0f, roof, "Deposito_Agua");
            // Las tres ruinas, donde el kit de piedra midió su línea de agua con la cámara de la pintura.
            SBlock(guides, "Arco del oeste", 184, 612, 0f, new Vector3(3.2f, 3f, 0.8f), 22f, stone, "Arco_Ruina_Oeste");
            SBlock(guides, "Acueducto A", 566, 207, 0f, new Vector3(5f, 3.2f, 0.9f), 10f, stone, "Acueducto_A");
            SBlock(guides, "Acueducto B", 862, 240, 0f, new Vector3(3.4f, 3f, 0.9f), -14f, stone, "Acueducto_B");
            // Girado −20° enseña el hastial izquierdo con su armadura, como en la pintura (kit de madera); 0,3 m al este de
            // lo medido para no pisar la pasarela del mercader.
            SBlock(guides, "Puesto del mercader", 893, 836, 0.6f, new Vector3(3.2f, 2.2f, 1.8f), -20f, roof, "Puesto_Mercader");
            SBlock(guides, "Barca", 1110, 858, 0f, new Vector3(3.2f, 0.8f, 1.3f), -8f, roof, "Barca");

            // Piezas modeladas en las coordenadas del plano: van en el origen, sin giro.
            foreach (string piece in new[] { "Muelle", "Refugio_Terrazas", "Refugio_Escaleras", "Plataforma_Compuerta", "Escalera_Risco" })
                if (HasSumergidaPiece(piece)) SKit(piece, guides, Vector3.zero);
        }
    }
}
