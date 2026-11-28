using System.Linq;
using ElBosque.Audio;
using ElBosque.Dialogue;
using ElBosque.Mission;
using UnityEditor;
using UnityEngine;

namespace ElBosque.EditorTools
{
    /// <summary>
    /// C01.02 «El puente y la cartógrafa»: al reparar el puente A (la acción del jugador, que se conserva), un corto de unos
    /// 10 s en encuadres sobre el tablero. Mora, que lo estaba intentando, se queda junto al puente: se aparta un paso y
    /// señala el hueco. El gato pone las tablas él solo, una a una: entra con la tabla en las patas, se agacha junto al
    /// hueco, la encaja; la tabla cae en su sitio con peso (rebota un poco, levanta polvo, suena) y él la asienta con un
    /// golpe de pata. La segunda, igual, más breve y desde el otro lado. Después la prueba de un saltito y Mora dice su
    /// frase. «Una reparación contextual con posición definida, no construcción libre.» En la zona TER del sendero: empieza
    /// y vuelve en TER.
    /// </summary>
    public static partial class SandboxBuilder
    {
        const string BridgeCutsceneName = "Corto: Las tablas del puente";
        const string BridgePropsName = "Tablas del corto";

        // Los huecos del puente A (se cruza en Z) están a ±0,4 m del centro, con el tablero a 0,06 m (arriba, 0,08).
        static Vector3 BridgeSlot(float z) => BridgeA + new Vector3(0f, 0.06f, z);
        const float DeckTop = 0.08f;
        // La tabla, en las patas del gato: delante de él y a la altura del pecho.
        const float HoldAhead = 0.3f, HoldHeight = 0.36f;
        // Dónde está el gato: entra por el sur, se para antes del primer hueco; la segunda la pone desde el tablón del medio.
        const float CatFromZ = -2.5f, CatFirstZ = -0.9f, CatSecondFromZ = -0.45f, CatSecondZ = -0.1f, CatHopZ = 0.35f;
        // Mora se aparta un paso hacia el puente desde su sitio.
        static readonly Vector3 MoraAside = new Vector3(-2.9f, 0f, -34.45f);

        static void BuildBridgeCutscene(Transform world, DialogueRunner runner, Transform player)
        {
            Transform entrance = world.Find("Entrada");
            Transform bridge = entrance.Find("Puente");
            // «Mora (entrada)» es el grupo con su fase (en el origen); Mora, la de dentro.
            Transform mora = entrance.Find("Mora (entrada)/Mora");
            if (bridge == null || mora == null) return;
            Remove(entrance, BridgeCutsceneName);
            Remove(bridge, BridgePropsName);
            // Los dos tablones que pone RepairSpot, del sur al norte (−0,4 y +0,4).
            Transform[] slots = bridge.Find("Tablones nuevos").Cast<Transform>().OrderBy(t => t.localPosition.z).ToArray();
            if (slots.Length < 2) return;

            Transform props = Group(BridgePropsName, bridge);
            Transform first = PlankProp(props, "Tabla primera"), second = PlankProp(props, "Tabla segunda");
            Transform dustFirst = Dust(props, "Polvo de la primera", BridgeSlot(-0.4f)), dustSecond = Dust(props, "Polvo de la segunda", BridgeSlot(0.4f));

            var s = new CutsceneScript();
            Vector3 Deck(float z) => BridgeA + new Vector3(0f, DeckTop, z);
            Vector3 Held(Vector3 cat) => cat + new Vector3(0f, HoldHeight, HoldAhead);
            Vector3 catFrom = OnGround(BridgeA + new Vector3(0f, 0f, CatFromZ)) + Vector3.up * 0.02f;
            Vector3 catFirst = Deck(CatFirstZ), catSecondFrom = Deck(CatSecondFromZ), catSecond = Deck(CatSecondZ), catHop = Deck(CatHopZ);

            // Lo que puso la reparación vuelve a faltar: el corto lo pone pieza a pieza.
            s.Piece(0f, "El hueco, abierto", slots[0], CutscenePieceAction.Hide);
            s.Piece(0f, "El hueco, abierto", slots[1], CutscenePieceAction.Hide);
            CutsceneStep catStart = s.Move(0f, "El gato, en la orilla con la tabla", player, 1f, -1f, catFrom);
            catStart.faceMovement = false;
            catStart.setYaw = true;
            catStart.yaw = 0f;
            PlankAt(s, 0f, first, Held(catFrom));
            s.Piece(0f, "La tabla, en sus patas", first, CutscenePieceAction.Show);
            s.Animate(0f, "Lleva la tabla", player, "Sosteniendo").seconds = 2.75f;

            // S0. Por detrás de Mora: se aparta un paso y señala el primer hueco; al fondo, el gato con la tabla en la orilla.
            s.Shot(0f, "S0. Mora señala", CutsceneFrame.World, new Vector3(-2.1f, 0.85f, -36.1f), new Vector3(-4.3f, 0.4f, -33f), 38f);
            CutsceneStep aside = s.Move(0f, "Mora se aparta", mora, 1f, 0.4f, OnGround(MoraAside));
            aside.fromCurrent = true;
            aside.faceMovement = false;
            s.Turn(0.45f, "Mira el puente", mora, slots[0], 0.3f);
            s.Animate(0.7f, "Señala el hueco", mora, "Senalar");
            s.Line(0.3f, mora, "Mora", "¡Ahí, donde falta!", 1.4f);

            // S1. Desde la orilla sur, en alto y a lo largo del puente: el gato entra con la tabla (le sobresale por los lados)
            //     hacia los huecos, que se ven abiertos; los postes quedan a los lados del cuadro.
            const float s1 = 1.2f, walkPace = 1.1f;
            s.Shot(s1, "S1. La primera", CutsceneFrame.World, new Vector3(-5f, 1.55f, -34.2f), new Vector3(-5f, 0.15f, -31.2f), 40f);
            float walkIn = CutsceneScript.Seconds(walkPace, -1f, catFrom, catFirst);
            Walk(s, s1, walkPace, player, catFrom, catFirst, true);
            Walk(s, s1, walkPace, first, Held(catFrom), Held(catFirst), false);
            float firstAt = s1 + walkIn + 0.05f;
            Fit(s, firstAt, player, first, slots[0], BridgeSlot(-0.4f), dustFirst);

            // S2. Desde el noroeste, más breve: ya con la segunda en las patas, sobre el tablón del medio, de cara.
            const float s2 = 3.75f;
            s.Shot(s2, "S2. La segunda", CutsceneFrame.World, new Vector3(-6.7f, 1.2f, -28.8f), new Vector3(-5f, 0.35f, -30.45f), 44f);
            CutsceneStep catBack = s.Move(s2 - 0.02f, "Con la segunda", player, 1f, -1f, catSecondFrom);
            catBack.faceMovement = false;
            catBack.setYaw = true;
            catBack.yaw = 0f;
            PlankAt(s, s2 - 0.02f, second, Held(catSecondFrom));
            s.Piece(s2 - 0.02f, "La segunda, en sus patas", second, CutscenePieceAction.Show);
            s.Animate(s2 - 0.02f, "Lleva la segunda", player, "Sosteniendo").seconds = 0.5f;
            Walk(s, s2, walkPace, player, catSecondFrom, catSecond, true);
            Walk(s, s2, walkPace, second, Held(catSecondFrom), Held(catSecond), false);
            float secondAt = s2 + CutsceneScript.Seconds(walkPace, -1f, catSecondFrom, catSecond) + 0.05f;
            Fit(s, secondAt, player, second, slots[1], BridgeSlot(0.4f), dustSecond);

            // La prueba: un saltito encima de la segunda.
            float hop = secondAt + 1.25f;
            s.Animate(hop, "Salta", player, "Subir");
            CutsceneStep jump = s.Toss(hop, "Se sube a la tabla", player, catHop, 0.35f, 0.12f);
            jump.faceMovement = false;
            s.Sound(hop + 0.35f, SoundKeys.StepWood, slots[1], 0.8f);
            PlankBounce(s, hop + 0.35f, slots[1], BridgeSlot(0.4f), 0.012f);

            // S3. Mora, de cerca: se vuelve hacia el gato y dice cómo queda.
            float said = hop + 0.6f;
            const string done = "Ya está. Hoy el puente vuelve a ser tan largo como ayer.";
            s.Shot(said, "S3. Mora", CutsceneFrame.World, new Vector3(-4.5f, 0.9f, -33.4f), new Vector3(-2.85f, 0.62f, -34.5f), 40f);
            s.Turn(said, "Mora mira al gato", mora, player, 0.4f);
            s.Line(said + 0.15f, mora, "Mora", done);
            s.Return(said + 0.15f + CutsceneScript.ReadingSeconds(done) - 0.4f, 1.2f);

            AddCutscene(entrance, BridgeCutsceneName, Id("corto_puente"), s, runner, player, Id("puente_arroyo"), new[] { "llegada_plaza" },
                bridge, 5f, 0f);
        }

        /// <summary>Una tabla del corto: la misma madera y medida que los tablones nuevos del puente, oculta hasta el corto.</summary>
        static Transform PlankProp(Transform parent, string name)
        {
            Transform plank = Group(name, parent);
            Part(PrimitiveType.Cube, "Tabla", plank, Vector3.zero, new Vector3(1f, 0.04f, 0.3f), Mat("Madera nueva", new Color(0.72f, 0.52f, 0.32f)));
            plank.gameObject.SetActive(false);
            return plank;
        }

        /// <summary>
        /// Una nube de polvo pequeña a lo largo de la tabla, de una vez: sale al mostrarse el objeto (el corto lo muestra al
        /// caer la tabla). Con el material de la niebla del sendero, teñido de tierra.
        /// </summary>
        static Transform Dust(Transform parent, string name, Vector3 at)
        {
            var dust = new GameObject(name);
            dust.transform.SetParent(parent, false);
            dust.transform.position = at + Vector3.up * 0.02f;
            var ps = dust.AddComponent<ParticleSystem>();
            ps.Stop(true, ParticleSystemStopBehavior.StopEmittingAndClear);
            var main = ps.main;
            main.playOnAwake = true;
            main.loop = false;
            main.duration = 0.6f;
            main.startLifetime = new ParticleSystem.MinMaxCurve(0.45f, 0.8f);
            main.startSpeed = new ParticleSystem.MinMaxCurve(0.25f, 0.7f);
            main.startSize = new ParticleSystem.MinMaxCurve(0.07f, 0.16f);
            main.startColor = new Color(0.72f, 0.62f, 0.5f, 0.55f);
            main.gravityModifier = 0.15f;
            main.maxParticles = 30;
            main.simulationSpace = ParticleSystemSimulationSpace.World;
            var emission = ps.emission;
            emission.rateOverTime = 0f;
            emission.SetBursts(new[] { new ParticleSystem.Burst(0f, 16) });
            var shape = ps.shape;
            shape.shapeType = ParticleSystemShapeType.Box;
            shape.scale = new Vector3(0.95f, 0.02f, 0.3f);
            shape.randomDirectionAmount = 0.6f;
            var fade = ps.colorOverLifetime;
            fade.enabled = true;
            var gradient = new Gradient();
            gradient.SetKeys(new[] { new GradientColorKey(Color.white, 0f), new GradientColorKey(Color.white, 1f) },
                new[] { new GradientAlphaKey(1f, 0f), new GradientAlphaKey(0f, 1f) });
            fade.color = gradient;
            var look = dust.GetComponent<ParticleSystemRenderer>();
            look.sharedMaterial = AssetDatabase.LoadAssetAtPath<Material>(SenderoMaterialFolder + "/Sendero niebla.mat");
            look.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
            dust.SetActive(false);
            return dust.transform;
        }

        /// <summary>Aparece en su sitio, atravesada en el puente (su largo, en X).</summary>
        static void PlankAt(CutsceneScript s, float start, Transform target, Vector3 at)
        {
            CutsceneStep step = s.Move(start, "En su sitio", target, 1f, -1f, at);
            step.faceMovement = false;
            step.setYaw = true;
            step.yaw = 0f;
        }

        /// <summary>Un tramo hacia el norte: el gato y su tabla a la misma velocidad, así la tabla va en sus patas.</summary>
        static void Walk(CutsceneScript s, float start, float pace, Transform target, Vector3 from, Vector3 to, bool steps)
        {
            CutsceneStep step = s.Move(start, "Con la tabla", target, pace, -1f, from, to);
            step.faceMovement = false;
            step.setYaw = true;
            step.yaw = 0f;
            if (!steps) return;
            step.sound = SoundKeys.StepWood;
            step.soundInterval = 0.3f;
            step.volume = 0.35f;
        }

        /// <summary>
        /// Una tabla a su hueco: el gato se agacha y la encaja; la del corto se cambia por el tablón del puente, que asienta
        /// con peso (baja y rebota) y levanta polvo con el golpe de la madera; después, un golpe de pata y otro rebotito.
        /// </summary>
        static void Fit(CutsceneScript s, float start, Transform player, Transform prop, Transform slot, Vector3 at, Transform dust)
        {
            s.Animate(start, "Se agacha y la encaja", player, "Usar");
            CutsceneStep down = s.Toss(start + 0.1f, "Baja al hueco", prop, at + Vector3.up * 0.03f, 0.3f, 0.03f);
            down.faceMovement = false;
            float land = start + 0.42f;
            s.Piece(land, "Ya es del puente", prop, CutscenePieceAction.Hide);
            s.Piece(land, "Ya es del puente", slot, CutscenePieceAction.Show);
            s.Piece(land, "Polvo", dust, CutscenePieceAction.Show);
            PlankBounce(s, land, slot, at, 0.03f);
            s.Sound(land, SoundKeys.Place, slot, 0.95f);
            s.Sound(land + 0.12f, SoundKeys.Repair, slot, 0.6f);
            // La asienta con la pata.
            s.Animate(land + 0.35f, "La asienta con la pata", player, "Ataque");
            s.Sound(land + 0.5f, SoundKeys.Knock, slot, 0.45f);
            PlankBounce(s, land + 0.5f, slot, at, 0.012f);
        }

        /// <summary>El tablón baja <paramref name="depth"/> m y vuelve: peso.</summary>
        static void PlankBounce(CutsceneScript s, float start, Transform slot, Vector3 at, float depth)
        {
            CutsceneStep sink = s.Toss(start, "Asienta", slot, at - Vector3.up * depth, 0.06f, 0f);
            sink.faceMovement = false;
            CutsceneStep rise = s.Toss(start + 0.06f, "Rebota", slot, at, 0.14f, 0f);
            rise.faceMovement = false;
        }
    }
}
