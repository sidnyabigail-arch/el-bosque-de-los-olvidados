using System;
using System.Collections.Generic;
using System.Linq;
using ElBosque.Cameras;
using ElBosque.Interaction;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.SceneManagement;
using Object = UnityEngine.Object;

namespace ElBosque.EditorTools
{
    /// <summary>
    /// Interior del molino de Valdara (H8, C03.02–C03.05, guion §9.7). Dos FBX: el kit v1
    /// (Art/Valdara/molino-interior/molino_interior.py → Art/Models/MolinoInterior.fbx) y el v2
    /// (Art/Valdara/molino-interior/v2/ → Art/Models/MolinoInterior_v2.fbx): esquina de la palanca, compuerta, muros de
    /// sillares, viga, postes bajo la viga y farol, con texturas pintadas propias (Art/Textures/MolinoInterior).
    /// Menú incremental e idempotente: quita lo que él mismo puso (todo lo que se llama «Molino · …», el grupo «Interior del
    /// molino» y la «Viga del golpe») y lo vuelve a poner; los objetos de juego que ya existían (compuerta, caja, palanca,
    /// mesa, soporte, ruedas de símbolo…) conservan nombre, colisión, escala e interacción: solo cambia su dibujo.
    /// Origen: el del molino (umbral de la puerta, +z hacia dentro). Nada de lo que busca el código se renombra.
    /// </summary>
    public static partial class SandboxBuilder
    {
        const string MolinoInteriorFbx = Root + "/Art/Models/MolinoInterior.fbx";
        const string MolinoInteriorV2Fbx = Root + "/Art/Models/MolinoInterior_v2.fbx";
        const string MolinoTexturas = Root + "/Art/Textures/MolinoInterior";
        const string MolinoMaterialesCarpeta = Root + "/Materials/MolinoInterior";
        const string MolinoPrefijo = "Molino · ";
        const string MolinoGrupoInterior = "Interior del molino";
        const string MolinoGrupoViga = "Viga del golpe";

        // La vara gira en el plano del muro: apagada con el pomo a la derecha, accionada hacia la compuerta (el pomo no
        // alcanza la cadena, que cae por x ≈ 0,90).
        static readonly Vector3 PalancaApagada = new Vector3(0f, 0f, -38f);
        static readonly Vector3 PalancaAccionada = new Vector3(0f, 0f, 12f);

        // Claves nuevas del kit v1 (el resto las traduce KitMaterials).
        static readonly Dictionary<string, (string name, Color color, bool emissive)> MolinoMateriales = new Dictionary<string, (string, Color, bool)>
        {
            ["MolinoPomo"] = ("Pomo de la palanca", new Color(.62f, .50f, .24f), false),
            ["SimboloGota"] = ("Símbolo gota", new Color(.3f, .55f, .85f), true),
            ["SimboloRueda"] = ("Símbolo rueda", new Color(.85f, .6f, .3f), true),
            ["SimboloCasa"] = ("Símbolo casa", new Color(.9f, .9f, .85f), true),
        };

        // Clave de Blender del kit v2 → material pintado (textura, metros que cubre, tinte).
        static readonly Dictionary<string, (string nombre, string textura, float metros, Color tinte)> MolinoPintados =
            new Dictionary<string, (string, string, float, Color)>
        {
            ["MolPiedra"] = ("Molino Piedra", "Piedra", 1f, new Color(.90f, .87f, .82f)),
            ["MolMortero"] = ("Molino Mortero", "Mortero", .6f, new Color(.95f, .92f, .9f)),
            ["MolViga"] = ("Molino Viga", "MaderaViga", 1f, Color.white),
            ["MolVigaV"] = ("Molino Viga vertical", "MaderaViga_V", 1f, Color.white),
            ["MolTabla"] = ("Molino Tabla", "MaderaTabla", 1f, Color.white),
            ["MolTablaV"] = ("Molino Tabla vertical", "MaderaTabla_V", 1f, Color.white),
            ["MolMiel"] = ("Molino Miel", "MaderaMiel", .8f, Color.white),
            ["MolMielV"] = ("Molino Miel vertical", "MaderaMiel_V", .8f, Color.white),
            ["MolHierro"] = ("Molino Hierro", "Hierro", .5f, Color.white),
            ["MolLaton"] = ("Molino Latón", "Laton", .4f, Color.white),
            ["MolCuerda"] = ("Molino Cuerda", "Cuerda", .25f, Color.white),
        };

        [MenuItem("El Bosque/Valdara/Molino: vestir el interior")]
        public static void ApplyMolinoInterior()
        {
            var escena = SceneManager.GetActiveScene();
            if (escena.path != ValdaraPath || EditorApplication.isPlayingOrWillChangePlaymode)
                throw new InvalidOperationException("Abre Valdara en edición para vestir el interior del molino.");
            var mundo = Array.Find(escena.GetRootGameObjects(), o => o.name == "Mundo");
            if (!mundo || !mundo.transform.Find("Molino")) throw new InvalidOperationException("Falta «Molino» en el mundo de Valdara.");
            VestirInteriorDelMolino(mundo.transform.Find("Molino"));
            EditorSceneManager.MarkSceneDirty(escena);
        }

        /// <summary>
        /// Zona TER propia del cuarto de mantenimiento, con el pulso de resonancia permitido (decisiones 03). El vestíbulo
        /// conserva su zona (id valdara.molino.vestibulo) sin el permiso. Plan B: borrar «Zona TER del cuarto» y el cuarto
        /// vuelve a ISO.
        /// </summary>
        [MenuItem("El Bosque/Valdara/Molino: zona TER del cuarto")]
        public static void ApplyMolinoZonaTerDelCuarto()
        {
            var escena = SceneManager.GetActiveScene();
            if (escena.path != ValdaraPath || EditorApplication.isPlayingOrWillChangePlaymode)
                throw new InvalidOperationException("Abre Valdara en edición.");
            var mundo = Array.Find(escena.GetRootGameObjects(), o => o.name == "Mundo");
            MontarZonaTerDelCuarto(mundo.transform.Find("Molino"));
            EditorSceneManager.MarkSceneDirty(escena);
        }

        static void MontarZonaTerDelCuarto(Transform mill)
        {
            const string nombre = "Zona TER del cuarto";
            Remove(mill, nombre);
            Transform zone = Group(nombre, mill);
            var volume = zone.gameObject.AddComponent<BoxCollider>();
            volume.isTrigger = true;
            // Entre el muro divisorio (z = 7,6) y el muro del fondo; el vestíbulo llega hasta z = 7,4.
            volume.center = new Vector3(0f, 1.9f, 10.7f);
            volume.size = new Vector3(7.3f, 3.8f, 6.3f);
            var camara = zone.gameObject.AddComponent<CameraZone>();
            SetString(camara, "zoneId", "valdara.molino.cuarto");
            Set(camara, "encuadrarSegunUmbral", p => p.boolValue = true);
            Set(camara, "allowTerResonance", p => p.boolValue = true);
        }

        // ---------- Montaje ----------

        static void VestirInteriorDelMolino(Transform mill)
        {
            Remove(mill, "Fase: Ayuda: empujar");
            Remove(mill, "Ayuda: empujar");
            foreach (Transform t in mill.GetComponentsInChildren<Transform>(true)
                .Where(t => t != mill && (t.name.StartsWith(MolinoPrefijo, StringComparison.Ordinal) || t.name == MolinoGrupoInterior || t.name == MolinoGrupoViga))
                .ToArray())
                if (t) Object.DestroyImmediate(t.gameObject);

            Transform inner = Group(MolinoGrupoInterior, mill);
            Transform sur = Necesita(mill, "Fachada sur"), oeste = Necesita(mill, "Muro oeste"), este = Necesita(mill, "Muro este");
            Transform norte = Necesita(mill, "Muro norte"), divisorio = Necesita(mill, "Muro divisorio"), tejados = Necesita(mill, "Tejados");

            // Puerta de entrada: sin el zócalo de la fachada cruzando el vano; marco y sillar de umbral con colisión (5 cm
            // sobre el suelo interior; sin hueco entre las losas del patio y el suelo).
            AbrirZocaloDeLaPuerta(mill, sur);
            MolinoPieza("Marco_Puerta", "marco de la puerta", sur, Vector3.zero);
            GameObject sillar = MolinoPieza("Sillar_Umbral", "sillar del umbral", inner, Vector3.zero);
            var umbral = sillar.AddComponent<BoxCollider>();
            umbral.center = new Vector3(0f, .025f, 0f);
            umbral.size = new Vector3(1.3f, .05f, .7f);

            // Muro divisorio, cara del vestíbulo: sillares con grietas pintadas, zócalo de tablas y solera.
            MolinoPiezaV2("Muro_Sillares", "sillares", mill, divisorio);
            MolinoPiezaV2("Muro_Zocalo", "zócalo", mill, divisorio);
            // El muro del fondo del cuarto, igual (los sillares quedan detrás de las ruedas de símbolos).
            MolinoPiezaV2("Muro_Sillares_Fondo", "sillares del fondo", mill, norte);
            MolinoPiezaV2("Muro_Zocalo_Fondo", "zócalo del fondo", mill, norte);

            // Compuerta del cuarto: marco con guías, la hoja (que baja con la caja con colisión) y el umbral con ranura.
            MolinoPiezaV2("Marco_Compuerta", "marco de la compuerta", mill, divisorio);
            MolinoPiezaV2("Umbral_Compuerta", "umbral de la compuerta", mill, inner);
            Transform gate = Necesita(divisorio, "Compuerta del cuarto");
            SinDibujo(gate);
            GameObject hoja = MolinoPiezaV2("Hoja_Compuerta", "hoja de la compuerta", mill, gate, movil: true);
            // La caja de colisión está escalada (1,4 × 2 × 0,2) y centrada a 1 m: el hijo anula la escala y baja a la base.
            hoja.transform.localScale = Inversa(gate);
            hoja.transform.localPosition = new Vector3(0f, -1f / gate.localScale.y, 0f);

            // Carril con durmientes y tope; la caja reforzada con el mismo cuerpo de colisión.
            Transform carril = Necesita(mill, "Carril");
            SinDibujo(Necesita(carril, "Raíl norte")); SinDibujo(Necesita(carril, "Raíl sur")); SinDibujo(Necesita(carril, "Tope"));
            MolinoPieza("Carril_Durmientes", "carril", inner, new Vector3(0f, .04f, 7f));
            Transform caja = Necesita(mill, "Caja con asas");
            SinDibujo(Necesita(caja, "Cuerpo"));
            Transform asa = caja.Find("Asa");
            if (asa) Object.DestroyImmediate(asa.gameObject);
            MolinoPieza("Caja_Reforzada", "caja reforzada", caja, Vector3.zero);

            MontarPalanca(mill, divisorio, caja.GetComponent<RailPushable>());

            // Viga del golpe: de pared a pared, a 2,55–2,80 m; se desvanece en ISO como los muros.
            Transform viga = Occluder(MolinoGrupoViga, mill);
            viga.localPosition = new Vector3(0f, 0f, 6.9f);
            MolinoPiezaV2("Viga_del_golpe", "viga", mill, viga);

            // Armazón del tejado y faroles colgantes (con el tejado, en el grupo que se retira en ISO).
            foreach (float z in new[] { 1.9f, 5.5f }) MolinoPieza("Cercha_Anexo", "cercha del anexo", tejados, new Vector3(0f, 3.2f, z));
            foreach (float z in new[] { 9.4f, 12.6f }) MolinoPieza("Cercha_Casa", "cercha de la casa", tejados, new Vector3(0f, 4.8f, z));
            // Se llaman «Farol»: LucesLocales registra por nombre de malla y material «Luz miel».
            // Cuelgan de grupos «Molino · …» para que el menú los encuentre y los quite al repetirse.
            Transform colgantes = Group(MolinoPrefijo + "faroles colgantes", tejados);
            MolinoPieza("Farol_Colgante", "Farol", colgantes, new Vector3(0f, 3.2f, 3.6f));
            MolinoPieza("Farol_Colgante", "Farol", colgantes, new Vector3(0f, 4.8f, 11f));
            // Las dos «Luz interior» quedan dentro del cristal de esos faroles (la luz viva las reconoce como sus mechas).
            foreach (Light luz in mill.GetComponentsInChildren<Light>(true).Where(l => l.name == "Luz interior"))
                luz.transform.localPosition = luz.transform.localPosition.z < 7f ? new Vector3(0f, 2.535f, 3.6f) : new Vector3(0f, 4.135f, 11f);

            // Postes: bajo la viga (A, del kit v2) y en el cuarto (B), con su bloqueo.
            foreach (float x in new[] { -3f, 3f })
            {
                MolinoPiezaV2("Poste_Soporte_A", "poste", mill, inner, new Vector3(x, 0f, 6.9f));
                Blocker(MolinoPrefijo + "bloqueo del poste", inner, new Vector3(x, 1.25f, 6.9f), new Vector3(.3f, 2.5f, .3f));
            }
            foreach (float z in new[] { 8.3f, 13.2f })
            {
                MolinoPieza("Poste_Soporte_B", "poste alto", inner, new Vector3(3.2f, 0f, z));
                Blocker(MolinoPrefijo + "bloqueo del poste alto", inner, new Vector3(3.2f, 2.35f, z), new Vector3(.4f, 4.7f, .4f));
            }

            // Friso de pared (a 1,1 m); cada tramo cuelga del muro que lo lleva y se oculta con él. La cara del
            // vestíbulo del divisorio y el muro del fondo llevan su propio zócalo con sillares.
            int n = 0;
            void Friso(Transform muro, float x, float z, float yaw) =>
                MolinoPieza(++n % 2 == 0 ? "Rodapie_Friso_A" : "Rodapie_Friso_B", "friso", muro, new Vector3(x, 0f, z), yaw);
            foreach (float z in new[] { 1.3f, 3.0f, 4.7f, 6.4f }) { Friso(oeste, -3.8f, z, -90f); Friso(este, 3.8f, z, 90f); }
            Friso(sur, -2.25f, .125f, 180f); Friso(sur, 2.25f, .125f, 180f);
            foreach (float x in new[] { 0f, 2f }) Friso(divisorio, x, 7.725f, 180f);
            foreach (float z in new[] { 8.8f, 12.6f }) { Friso(oeste, -3.8f, z, -90f); Friso(este, 3.8f, z, 90f); }

            // Eje de la rueda con su cojinete, en el muro del río.
            MolinoPieza("Eje_Rueda", "eje de la rueda", este, new Vector3(3.8f, 1.6f, 10.6f));
            MolinoPieza("Cojinete", "cojinete", inner, new Vector3(2.3f, 0f, 10.6f));
            foreach (float z in new[] { 10.4f, 10.8f }) Blocker(MolinoPrefijo + "bloqueo del cojinete", inner, new Vector3(2.3f, .75f, z), new Vector3(.2f, 1.5f, .2f));

            // Cuarto de mantenimiento: mesa, estante, soporte con pedestal y atril, y las tres ruedas de símbolos en relieve.
            Transform cuarto = Necesita(mill, "Cuarto de mantenimiento");
            Transform mesa = Necesita(cuarto, "Mesa");
            SinDibujo(Necesita(mesa, "Tablero"));
            foreach (Transform hijo in mesa) if (hijo.name == "Pata") SinDibujo(hijo);
            MolinoPieza("Mesa_Gato", "mesa", mesa, Vector3.zero);
            SinDibujo(Necesita(cuarto, "Estante"));
            MolinoPieza("Estante_A", "estante", cuarto, new Vector3(-3.45f, 0f, 9.6f));
            MolinoPieza("Estante_B", "estantería", inner, new Vector3(-3.6f, 0f, 11f), -90f);
            Transform soporte = Necesita(cuarto, "Soporte del molino");
            SinDibujo(Necesita(soporte, "Poste")); SinDibujo(Necesita(soporte, "Atril"));
            MolinoPieza("Soporte_Pedestal", "pedestal", soporte, Vector3.zero);
            MolinoPieza("Atril", "atril", soporte, new Vector3(-.75f, 0f, 0f));
            foreach (Transform rueda in Necesita(cuarto, "Símbolos"))
            {
                if (!rueda.name.StartsWith("Rueda de símbolo", StringComparison.Ordinal)) continue;
                Transform disco = rueda.Find("Disco");
                if (disco) Object.DestroyImmediate(disco.gameObject);
                MolinoPieza("Rueda_Dial", "dial", rueda, new Vector3(0f, 0f, .03f));
                foreach ((string visual, string pieza) in new[] { ("gota", "Rueda_Simbolo_Gota"), ("rueda", "Rueda_Simbolo_Rueda"), ("casa", "Rueda_Simbolo_Casa") })
                {
                    Transform v = rueda.Find(visual);
                    if (!v) continue;
                    for (int i = v.childCount - 1; i >= 0; i--)
                        if (!v.GetChild(i).name.StartsWith(MolinoPrefijo, StringComparison.Ordinal)) Object.DestroyImmediate(v.GetChild(i).gameObject);
                    v.localPosition = new Vector3(0f, 0f, -.03f);
                    MolinoPieza(pieza, "símbolo", v, Vector3.zero);
                }
            }
            MolinoPieza("Banco", "banco", inner, new Vector3(1.2f, 0f, 13.55f));

            // Almacén del vestíbulo, en los rincones fuera del recorrido.
            MolinoPieza("Barril_A", "barril", inner, new Vector3(-3.35f, 0f, .75f));
            Blocker(MolinoPrefijo + "bloqueo del barril", inner, new Vector3(-3.35f, .35f, .75f), new Vector3(.6f, .7f, .6f));
            MolinoPieza("Saco_A", "saco", inner, new Vector3(-2.85f, 0f, .55f), 20f);
            MolinoPieza("Saco_B", "saco", inner, new Vector3(-3.4f, 0f, 1.45f), 35f);
            MolinoPieza("Barril_B", "barril", inner, new Vector3(3.3f, 0f, .8f));
            Blocker(MolinoPrefijo + "bloqueo del barril", inner, new Vector3(3.3f, .25f, .8f), new Vector3(.5f, .5f, .5f));
            MolinoPieza("Herramientas_A", "herramientas", este, new Vector3(3.7f, 0f, 2.8f), 90f);
            MolinoPieza("Herramientas_B", "tabla de herramientas", oeste, new Vector3(-3.77f, 1.15f, 4.2f), -90f);
        }

        /// <summary>
        /// Esquina de la palanca: tablero y cuadrante fijos al muro, vara con piñón y pomo (malla propia) que giran con la
        /// palanca, engranaje con tambor que sigue a la vara, cadena y poleas hasta la compuerta, y farol colgado de la
        /// viga con su luz. La pista por atasco (<see cref="PalancaPista"/>) vive en el mismo objeto que la palanca.
        /// </summary>
        static void MontarPalanca(Transform mill, Transform divisorio, RailPushable caja)
        {
            Transform palanca = Necesita(mill, "Palanca alta");
            SinDibujo(Necesita(palanca, "Base"));
            Transform eje = Necesita(palanca, "Eje");
            SinDibujo(Necesita(eje, "Vara")); SinDibujo(Necesita(eje, "Pomo"));
            eje.localRotation = Quaternion.identity;   // las piezas se colocan con la vara vertical
            MolinoPiezaV2("Palanca_Vara", "vara", mill, eje, movil: true);
            GameObject pomo = MolinoPiezaV2("Palanca_Pomo", "pomo", mill, eje, movil: true);
            if (!palanca.TryGetComponent<PalancaResalte>(out var resalte))
                resalte = palanca.gameObject.AddComponent<PalancaResalte>();
            SetRef(resalte, "pomo", pomo.GetComponent<MeshRenderer>());
            if (!palanca.TryGetComponent<PalancaPista>(out var pista))
                pista = palanca.gameObject.AddComponent<PalancaPista>();
            SetRef(pista, "caja", caja);

            var palancaDeJuego = palanca.GetComponent<Lever>();
            Set(palancaDeJuego, "offEuler", p => p.vector3Value = PalancaApagada);
            Set(palancaDeJuego, "onEuler", p => p.vector3Value = PalancaAccionada);

            MolinoPiezaV2("Palanca_Tablero", "tablero de la palanca", mill, divisorio);
            MolinoPiezaV2("Palanca_Cuadrante", "cuadrante", mill, divisorio);
            foreach (string pieza in new[] { "Mecanismo_Cadena", "Cadena_Compuerta", "Polea_Palanca", "Polea_Compuerta" })
                MolinoPiezaV2(pieza, pieza.Replace('_', ' ').ToLowerInvariant(), mill, divisorio);

            GameObject engranaje = MolinoPiezaV2("Mecanismo_Engranaje", "engranaje", mill, divisorio, movil: true);
            var seguidora = engranaje.AddComponent<RuedaSeguidora>();
            SetRef(seguidora, "referencia", eje);
            SetFloat(seguidora, "proporcion", -.5f);
            engranaje.transform.localRotation = Quaternion.Euler(0f, 0f, PalancaApagada.z * -.5f);
            eje.localRotation = Quaternion.Euler(PalancaApagada);

            // El candil provisional de primitivas que iluminaba la palanca competía con el pomo: lo sustituye el farol.
            Transform marcas = mill.Find("Luz del torno y huellas");
            Transform candil = marcas ? marcas.Find("Candil que ilumina la palanca") : null;
            if (candil) Object.DestroyImmediate(candil.gameObject);

            // Farol del rincón, colgado de la viga por detrás: su luz sostiene la esquina y dibuja las sombras de la cadena
            // y las piezas sobre la piedra.
            // No se llama «Farol» a secas a propósito: la luz viva solo enciende de noche los faroles que registra, y el
            // molino se visita al amanecer. Este se queda siempre encendido (las «Luz interior» sí siguen la luz viva).
            Transform grupo = Group(MolinoPrefijo + "farol de la palanca", divisorio);
            GameObject farol = MolinoPiezaV2("Farol_Colgante", "farol del rincón", mill, grupo);
            farol.GetComponent<MeshRenderer>().shadowCastingMode = ShadowCastingMode.Off;
            var luz = new GameObject(MolinoPrefijo + "mecha del farol").AddComponent<Light>();
            luz.transform.SetParent(farol.transform, false);
            luz.type = LightType.Point;
            luz.color = new Color(1f, .74f, .42f);
            luz.range = 4.2f;
            luz.intensity = 1.7f;
            luz.shadows = LightShadows.Soft;
            luz.shadowStrength = .85f;
        }

        // ---------- Ayudas ----------

        static Transform Necesita(Transform raiz, string ruta)
        {
            Transform t = raiz.Find(ruta);
            if (!t) throw new InvalidOperationException("Falta «" + ruta + "» bajo «" + raiz.name + "»: ¿está construido el molino?");
            return t;
        }

        const string MolinoFachadaAbierta = Root + "/Art/Models/MolinoInterior_Fachada.asset";

        /// <summary>
        /// El zócalo de piedra de la fachada (35 cm de alto y sin colisión) cruzaba el vano de la puerta y el gato lo
        /// atravesaba al entrar y salir. Se parte en dos tramos que topan con el marco. La malla derivada se rehace cada vez
        /// desde el kit de Valdara (que no se toca), así que repetir el menú no acumula cortes.
        /// </summary>
        static void AbrirZocaloDeLaPuerta(Transform mill, Transform sur)
        {
            const float medioHueco = .70f;
            Transform fachada = Necesita(sur, "Molino_Fachada");
            Mesh origen = MolinoOrigen(KitPath, "Molino_Fachada").GetComponent<MeshFilter>().sharedMesh;
            var vertices = new List<Vector3>(origen.vertices);
            var normales = new List<Vector3>(origen.normals);
            var uv = new List<Vector2>(origen.uv);
            var colores = new List<Color32>(origen.colors32);
            Vector3[] enMolino = vertices.Select(p => mill.InverseTransformPoint(fachada.TransformPoint(p))).ToArray();

            // Piezas sueltas de la malla: los vértices que coinciden pertenecen a la misma.
            var raiz = new Dictionary<Vector3Int, Vector3Int>();
            Vector3Int Pieza(int v)
            {
                Vector3Int k = Vector3Int.RoundToInt(enMolino[v] * 1000f);
                if (!raiz.ContainsKey(k)) raiz[k] = k;
                while (raiz[k] != k) { raiz[k] = raiz[raiz[k]]; k = raiz[k]; }
                return k;
            }
            int[] todos = origen.triangles;
            for (int i = 0; i < todos.Length; i += 3)
            {
                Vector3Int a = Pieza(todos[i]);
                Vector3Int b = Pieza(todos[i + 1]); raiz[b] = a;
                Vector3Int c = Pieza(todos[i + 2]); raiz[c] = a;
            }
            var cajas = new Dictionary<Vector3Int, Bounds>();
            foreach (int v in todos)
            {
                Vector3Int k = Pieza(v);
                if (!cajas.TryGetValue(k, out Bounds caja)) caja = new Bounds(enMolino[v], Vector3.zero);
                caja.Encapsulate(enMolino[v]);
                cajas[k] = caja;
            }
            // El zócalo: bajo, por delante del muro y de lado a lado.
            var zocalo = new HashSet<Vector3Int>(cajas
                .Where(x => x.Value.max.y < .45f && x.Value.max.z < -.1f && x.Value.min.x < -2f && x.Value.max.x > 2f)
                .Select(x => x.Key));
            if (zocalo.Count == 0) throw new InvalidOperationException("No encuentro el zócalo en «Molino_Fachada»: revisa el kit.");

            var sub = new List<int>[origen.subMeshCount];
            for (int s = 0; s < sub.Length; s++)
            {
                sub[s] = new List<int>();
                int[] t = origen.GetTriangles(s);
                for (int i = 0; i < t.Length; i += 3)
                {
                    if (!zocalo.Contains(Pieza(t[i]))) { sub[s].AddRange(new[] { t[i], t[i + 1], t[i + 2] }); continue; }
                    // Dos copias: la de la izquierda recortada por su derecha y la de la derecha por su izquierda.
                    for (int lado = -1; lado <= 1; lado += 2)
                        for (int j = 0; j < 3; j++)
                        {
                            int v = t[i + j];
                            Vector3 p = enMolino[v];
                            p.x = lado < 0 ? Mathf.Min(p.x, -medioHueco) : Mathf.Max(p.x, medioHueco);
                            sub[s].Add(vertices.Count);
                            vertices.Add(fachada.InverseTransformPoint(mill.TransformPoint(p)));
                            if (normales.Count > 0) normales.Add(normales[v]);
                            if (uv.Count > 0) uv.Add(uv[v]);
                            if (colores.Count > 0) colores.Add(colores[v]);
                        }
                }
            }

            var malla = new Mesh { name = "MolinoInterior_Fachada" };
            malla.SetVertices(vertices);
            if (normales.Count > 0) malla.SetNormals(normales);
            if (uv.Count > 0) malla.SetUVs(0, uv);
            if (colores.Count > 0) malla.SetColors(colores);
            malla.subMeshCount = sub.Length;
            for (int s = 0; s < sub.Length; s++) malla.SetTriangles(sub[s], s);
            malla.RecalculateBounds();

            var guardada = AssetDatabase.LoadAssetAtPath<Mesh>(MolinoFachadaAbierta);
            if (guardada)
            {
                EditorUtility.CopySerialized(malla, guardada);
                Object.DestroyImmediate(malla);
            }
            else
            {
                AssetDatabase.CreateAsset(malla, MolinoFachadaAbierta);
                guardada = malla;
            }
            AssetDatabase.SaveAssetIfDirty(guardada);
            fachada.GetComponent<MeshFilter>().sharedMesh = guardada;
        }

        /// <summary>Deja solo la colisión: el dibujo lo pone el kit.</summary>
        static void SinDibujo(Transform t)
        {
            var r = t.GetComponent<MeshRenderer>();
            if (r) Object.DestroyImmediate(r);
            var f = t.GetComponent<MeshFilter>();
            if (f) Object.DestroyImmediate(f);
        }

        /// <summary>Escala que anula la del padre, para que una malla del kit cuelgue de una caja de colisión escalada.</summary>
        static Vector3 Inversa(Transform padre) => new Vector3(1f / padre.localScale.x, 1f / padre.localScale.y, 1f / padre.localScale.z);

        static GameObject MolinoPieza(string pieza, string nombre, Transform padre, Vector3 posicion, float yaw = 0f)
        {
            Transform origen = MolinoOrigen(MolinoInteriorFbx, pieza);
            var go = new GameObject(nombre == "Farol" ? nombre : MolinoPrefijo + nombre);
            go.transform.SetParent(padre, false);
            go.transform.SetLocalPositionAndRotation(posicion, Quaternion.Euler(0f, yaw, 0f));
            go.AddComponent<MeshFilter>().sharedMesh = origen.GetComponent<MeshFilter>().sharedMesh;
            go.AddComponent<MeshRenderer>().sharedMaterials = origen.GetComponent<MeshRenderer>().sharedMaterials.Select(MolinoMaterial).ToArray();
            return go;
        }

        /// <summary>
        /// Pieza del kit v2. Su origen es el pivote que le dio Blender en coordenadas del molino; <paramref name="posicion"/>
        /// lo sustituye (en coordenadas del molino) para las piezas que se repiten. <paramref name="movil"/>: la textura va
        /// pegada al objeto, no al mundo.
        /// </summary>
        static GameObject MolinoPiezaV2(string pieza, string nombre, Transform mill, Transform padre, Vector3? posicion = null, bool movil = false)
        {
            var fbx = AssetDatabase.LoadAssetAtPath<GameObject>(MolinoInteriorV2Fbx);
            Transform origen = MolinoOrigen(MolinoInteriorV2Fbx, pieza);
            var go = new GameObject(nombre == "Farol" ? nombre : MolinoPrefijo + nombre);
            go.transform.SetParent(padre, false);
            go.transform.position = mill.TransformPoint(posicion ?? fbx.transform.InverseTransformPoint(origen.position));
            go.transform.rotation = mill.rotation * origen.localRotation;
            go.AddComponent<MeshFilter>().sharedMesh = origen.GetComponent<MeshFilter>().sharedMesh;
            go.AddComponent<MeshRenderer>().sharedMaterials = origen.GetComponent<MeshRenderer>().sharedMaterials
                .Select(m => MolinoPintado(m.name, movil)).ToArray();
            return go;
        }

        static Transform MolinoOrigen(string ruta, string pieza)
        {
            var fbx = AssetDatabase.LoadAssetAtPath<GameObject>(ruta);
            if (!fbx) throw new InvalidOperationException("Falta " + ruta + ": copia el FBX del kit y deja que Unity lo importe.");
            Transform origen = fbx.transform.Find(pieza);
            if (!origen) throw new InvalidOperationException("Falta la pieza «" + pieza + "» en " + ruta);
            return origen;
        }

        static Material MolinoMaterial(Material origen)
        {
            if (MolinoMateriales.TryGetValue(origen.name, out var m)) return Mat(m.name, m.color, m.emissive);
            // El hierro y la piedra del kit v1 usan los pintados del v2.
            if (origen.name == "Hierro") return MolinoPintado("MolHierro", false);
            if (origen.name == "PiedraMolino") return MolinoPintado("MolPiedra", false);
            return KitMat(origen);
        }

        /// <summary>Material pintado del kit v2 para una clave de Blender; «Luz miel» para el cristal.</summary>
        static Material MolinoPintado(string clave, bool movil)
        {
            if (clave == "MolCristal") return Mat("Luz miel", new Color(1f, .78f, .4f), emissive: true);
            if (!MolinoPintados.TryGetValue(clave, out var spec))
                throw new InvalidOperationException("Material de Blender sin traducir: «" + clave + "»");
            if (!AssetDatabase.IsValidFolder(MolinoMaterialesCarpeta)) AssetDatabase.CreateFolder(Root + "/Materials", "MolinoInterior");
            string nombre = spec.nombre + (movil ? " (móvil)" : "");
            string ruta = $"{MolinoMaterialesCarpeta}/{nombre}.mat";
            Shader shader = Shader.Find("ElBosque/Dibujo");
            var material = AssetDatabase.LoadAssetAtPath<Material>(ruta);
            if (!material)
            {
                material = new Material(shader);
                AssetDatabase.CreateAsset(material, ruta);
            }
            else if (material.shader != shader) material.shader = shader;
            material.SetTexture("_BaseMap", MolinoTextura(spec.textura));
            material.SetColor("_BaseColor", spec.tinte);
            material.SetFloat("_MapScale", 1f / spec.metros);
            material.SetFloat("_MapObjectSpace", movil ? 1f : 0f);
            material.SetFloat("_TileShuffle", 0f);
            material.SetColor("_ShadeColor", new Color(.6f, .5f, .62f));
            material.SetFloat("_HighlightBoost", .1f);
            material.SetFloat("_PatchStrength", 0f);
            material.SetColor("_EmissionColor", Color.black);
            EditorUtility.SetDirty(material);
            return material;
        }

        /// <summary>Textura pintada del molino, trilineal, con mipmaps y repetición.</summary>
        static Texture2D MolinoTextura(string archivo)
        {
            string ruta = $"{MolinoTexturas}/{archivo}.png";
            if (!(AssetImporter.GetAtPath(ruta) is TextureImporter importador))
                throw new InvalidOperationException("Falta la textura " + ruta);
            if (!importador.mipmapEnabled || importador.filterMode != FilterMode.Trilinear || importador.anisoLevel != 4
                || importador.wrapMode != TextureWrapMode.Repeat || importador.maxTextureSize != 1024
                || importador.textureCompression != TextureImporterCompression.CompressedHQ)
            {
                importador.mipmapEnabled = true;
                importador.filterMode = FilterMode.Trilinear;
                importador.anisoLevel = 4;
                importador.wrapMode = TextureWrapMode.Repeat;
                importador.maxTextureSize = 1024;
                importador.textureCompression = TextureImporterCompression.CompressedHQ;
                importador.SaveAndReimport();
            }
            return AssetDatabase.LoadAssetAtPath<Texture2D>(ruta);
        }
    }
}
