using ElBosque.Cameras;
using ElBosque.Combat;
using ElBosque.Core;
using ElBosque.Interaction;
using ElBosque.Player;
using ElBosque.UI;
using UnityEditor;
using UnityEngine;

namespace ElBosque.EditorTools
{
    /// <summary>
    /// Parte de P04 del sandbox (§13.1, C01.03): combate del gato y una arena al noreste con la raíz
    /// de práctica, una Corteza que sale de un mojón roto, su encuentro con punto de control y un
    /// muro para comprobar que la esquiva se detiene.
    /// </summary>
    public static partial class SandboxBuilder
    {
        static readonly Vector3 ArenaCenter = new Vector3(15f, 0f, 14.5f);

        static void AddCatCombat(GameObject cat, CameraDirector director)
        {
            var health = cat.AddComponent<Health>();
            var flash = cat.AddComponent<HitFlash>();
            SetRef(flash, "shakeCamera", director);

            // Destello del golpe: un arco plano delante del gato, solo visible en la ventana activa.
            GameObject slash = Part(PrimitiveType.Cube, "Golpe (destello)", cat.transform, new Vector3(0f, 0.45f, 0.55f),
                new Vector3(0.75f, 0.02f, 0.14f), Mat("Golpe", new Color(1f, 0.85f, 0.55f), emissive: true), Quaternion.Euler(0f, 0f, 12f));
            slash.SetActive(false);

            var combat = cat.AddComponent<CatCombat>();
            SetRef(combat, "input", cat.GetComponent<PlayerInputReader>());
            SetRef(combat, "motor", cat.GetComponent<CatMotor>());
            SetRef(combat, "health", health);
            SetRef(combat, "director", director);
            SetRef(combat, "slashVisual", slash);
        }

        /// <summary>
        /// Raíz de práctica, Corteza y encuentro alrededor de <paramref name="center"/>. Se llega desde −Z local
        /// (<paramref name="yaw"/> gira todo el conjunto): primero la raíz, después la Corteza que mira hacia el gato.
        /// Con <paramref name="fromMilestone"/> la Corteza sale de un mojón que ya está en la escena (una pieza
        /// modelada): no se pone el de primitivas y la Corteza espera dentro hasta que el encuentro empieza.
        /// <paramref name="rootAt"/> y <paramref name="retryAt"/> colocan la raíz y el punto de control en otro sitio.
        /// Devuelve el grupo del encuentro.
        /// </summary>
        static Transform BuildArena(Transform world, GameObject cat, CameraDirector director, Vector3 center,
            string name = "Arena P04 (Corteza)", float width = 7f, bool dodgeWall = true, float yaw = 0f, float depth = 6f,
            bool fromMilestone = false, Vector3? rootAt = null, Vector3? retryAt = null, float retryYaw = 0f)
        {
            Transform arena = Group(name, world);
            Material stone = Mat("Piedra", new Color(0.55f, 0.55f, 0.58f));
            Quaternion turn = Quaternion.Euler(0f, yaw, 0f);
            Vector3 At(float x, float z) => center + turn * new Vector3(x, 0f, z);

            Transform checkpoint = Group("Punto de control", arena);
            checkpoint.localPosition = retryAt ?? At(0f, -7.5f);
            checkpoint.localRotation = Quaternion.Euler(0f, retryAt.HasValue ? retryYaw : yaw, 0f);

            BuildTrainingRoot(arena, rootAt ?? At(-2.5f, -5f));
            // Muro para comprobar que la esquiva se detiene (P04).
            if (dodgeWall) Box("Muro este", arena, At(4.5f, -1f) + Vector3.up * 0.5f, new Vector3(0.4f, 1f, 9f), stone, yaw);
            if (!fromMilestone)
                Box("Mojón roto", arena, At(1.2f, 2.7f) + Vector3.up * 0.3f, new Vector3(0.4f, 0.6f, 0.4f), stone, 25f)
                    .transform.localRotation = Quaternion.Euler(12f, 25f + yaw, 8f);

            Corteza corteza = BuildCorteza(arena, director, At(0f, 2f), 180f + yaw, Id("fragmento_corteza"));
            if (fromMilestone) Set(corteza, "emerges", p => p.boolValue = true);

            var encounter = Group("Encuentro: Corteza", arena);
            encounter.SetLocalPositionAndRotation(center, turn);
            var volume = encounter.gameObject.AddComponent<BoxCollider>();
            volume.isTrigger = true;
            volume.center = new Vector3(0f, 0.6f, 0f);
            volume.size = new Vector3(width, 1.2f, depth);
            var controller = encounter.gameObject.AddComponent<EncounterController>();
            SetString(controller, "persistentId", Id("encuentro_corteza"));
            SetRefs(controller, "enemies", corteza);
            SetRef(controller, "director", director);
            SetRef(controller, "input", cat.GetComponent<PlayerInputReader>());
            SetRef(controller, "player", cat.GetComponent<CatMotor>());
            SetRef(controller, "playerHealth", cat.GetComponent<Health>());
            SetRef(controller, "playerCombat", cat.GetComponent<CatCombat>());
            SetRef(controller, "checkpoint", checkpoint);

            Hint(arena, "Ayuda: esquivar", TutorialHint.Action.Dodge, "Cuando el suelo se marque, esquiva",
                center + new Vector3(0f, 0.6f, 0f), new Vector3(width, 1.2f, depth)).localRotation = turn;
            return arena;
        }

        static void BuildTrainingRoot(Transform arena, Vector3 position)
        {
            // La «raíz inmóvil» de C01.03: practicar el golpe sin que nada ataque.
            Transform root = Group("Raíz de práctica", arena);
            root.localPosition = position;
            GameObject trunk = Primitive(PrimitiveType.Cylinder, "Raíz", root, new Vector3(0f, 0.35f, 0f), new Vector3(0.3f, 0.35f, 0.3f), Mat("Corteza árbol", new Color(0.35f, 0.25f, 0.18f)));
            // Protección corta: practicar golpes seguidos debe contar cada uno.
            var health = root.gameObject.AddComponent<Health>();
            Set(health, "hitProtection", p => p.floatValue = 0.15f);
            root.gameObject.AddComponent<HitFlash>();
            var breakable = root.gameObject.AddComponent<Breakable>();
            SetRef(breakable, "visual", trunk.transform);

            Hint(arena, "Ayuda: golpear", TutorialHint.Action.Attack, "Golpea la raíz", root.localPosition + new Vector3(0f, 0.6f, 0f), new Vector3(3f, 1.2f, 3f));
        }

        /// <summary>
        /// Una Corteza con su colisión, vida, aviso en el suelo y fragmento. El cuerpo es el modelo de Art/Personajes/fbx/Corteza.fbx
        /// (SandboxBuilder.Personajes.cs, NpcImport) animado por CortezaAnimator; si el modelo no está en el proyecto, el de
        /// primitivas de antes. Corteza.cs mueve, inclina y oculta «Cuerpo» igual en los dos casos. Modelada, ataca con raíces
        /// (y barre, con <paramref name="sweep"/>) con las piezas de CortezaRaices.fbx (SandboxBuilder.Corteza.cs); sin ellas,
        /// la marca rectangular del golpe.
        /// </summary>
        static Corteza BuildCorteza(Transform arena, CameraDirector director, Vector3 position, float yaw, string dropId, bool sweep = false, bool dropsFragment = true)
        {
            Transform root = Group("Corteza", arena);
            root.localPosition = position;
            root.localRotation = Quaternion.Euler(0f, yaw, 0f);
            var controller = root.gameObject.AddComponent<CharacterController>();
            controller.height = 1f;
            controller.radius = 0.3f;
            controller.center = new Vector3(0f, 0.5f, 0f);
            controller.stepOffset = 0.1f;

            // El modelo (1,10 m, como el de primitivas) con el sello aparte, rígido, en el hueso Sello (§3.6).
            Transform body = Group("Cuerpo", root);
            Animator animator = NpcImport.HasModel("Corteza") ? NpcModel(body, "Corteza") : null;
            GameObject seal = animator != null ? NpcPart(body, "Corteza_Sello") : null;
            if (seal == null)
            {
                // Tronco con dos raíces a modo de brazos y el sello blanco al frente.
                Material bark = Mat("Corteza enemiga", new Color(0.42f, 0.3f, 0.2f));
                Material sealMaterial = Mat("Sello blanco", new Color(0.85f, 0.85f, 0.8f), emissive: true);
                Part(PrimitiveType.Cylinder, "Tronco", body, new Vector3(0f, 0.45f, 0f), new Vector3(0.55f, 0.45f, 0.55f), bark);
                Part(PrimitiveType.Sphere, "Nudo", body, new Vector3(0f, 0.95f, 0f), new Vector3(0.45f, 0.3f, 0.45f), bark);
                Part(PrimitiveType.Capsule, "Raíz izq.", body, new Vector3(-0.3f, 0.5f, 0.16f), new Vector3(0.13f, 0.32f, 0.13f), bark, Quaternion.Euler(50f, 0f, 15f));
                Part(PrimitiveType.Capsule, "Raíz der.", body, new Vector3(0.3f, 0.5f, 0.16f), new Vector3(0.13f, 0.32f, 0.13f), bark, Quaternion.Euler(50f, 0f, -15f));
                seal = Part(PrimitiveType.Cylinder, "Sello", body, new Vector3(0f, 0.62f, 0.27f), new Vector3(0.22f, 0.015f, 0.22f), sealMaterial, Quaternion.Euler(90f, 0f, 0f));
                animator = null;
            }

            GameObject fragment = null;
            if (dropsFragment)
            {
                fragment = Box("Fragmento de soporte", root, new Vector3(0.5f, 0.05f, 0.4f), new Vector3(0.25f, 0.08f, 0.18f), Mat("Luz miel", new Color(1f, 0.78f, 0.4f), emissive: true));
                fragment.GetComponent<BoxCollider>().isTrigger = true;
                var pickup = fragment.AddComponent<Pickup>();
                SetString(pickup, "persistentId", dropId);
                SetRef(pickup, "item", Item("Fragmento", "fragmento", "fragmento de soporte", "fragmentos de soporte"));
                fragment.SetActive(false);
            }

            var health = root.gameObject.AddComponent<Health>();
            Set(health, "hitProtection", p => p.floatValue = 0.15f);
            root.gameObject.AddComponent<HitFlash>();
            var corteza = root.gameObject.AddComponent<Corteza>();
            SetRef(corteza, "health", health);
            SetRef(corteza, "body", body);
            SetRef(corteza, "seal", seal.GetComponent<Renderer>());
            SetRef(corteza, "dropOnDisarm", fragment);
            if (animator != null) AnimateCorteza(corteza, animator, body);
            if (animator == null || !AddCortezaAttack(corteza, sweep))
            {
                Material warning = Mat("Aviso de golpe", new Color(0.9f, 0.35f, 0.15f), emissive: true);
                GameObject telegraph = Part(PrimitiveType.Cube, "Marca del golpe", root, new Vector3(0f, 0.015f, 0.8f), new Vector3(0.9f, 0.01f, 1.6f), warning);
                SetRef(corteza, "telegraph", telegraph);
            }
            return corteza;
        }

        static Transform Hint(Transform parent, string name, TutorialHint.Action action, string text, Vector3 center, Vector3 size)
        {
            Transform hint = Group(name, parent);
            hint.localPosition = center;
            var volume = hint.gameObject.AddComponent<BoxCollider>();
            volume.isTrigger = true;
            volume.size = size;
            var component = hint.gameObject.AddComponent<TutorialHint>();
            Set(component, "action", p => p.enumValueIndex = (int)action);
            SetString(component, "text", text);
            return hint;
        }

        static ItemDefinition Item(string asset, string id, string singular, string plural)
        {
            string path = $"{DataFolder}/Items/{asset}.asset";
            var item = AssetDatabase.LoadAssetAtPath<ItemDefinition>(path);
            if (item == null)
            {
                item = ScriptableObject.CreateInstance<ItemDefinition>();
                AssetDatabase.CreateAsset(item, path);
            }
            SetString(item, "id", id);
            SetString(item, "displayName", singular);
            SetString(item, "pluralName", plural);
            return item;
        }

        static void SetRefs(Object target, string field, params Object[] values)
        {
            Set(target, field, p =>
            {
                p.arraySize = values.Length;
                for (int i = 0; i < values.Length; i++) p.GetArrayElementAtIndex(i).objectReferenceValue = values[i];
            });
        }
    }
}
