using System.Collections.Generic;
using ElBosque.Mission;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;

namespace ElBosque.EditorTools
{
    /// <summary>
    /// Gallinas de Valdara: seis, en dos grupitos, como vida de fondo (ni personajes ni misión). Las piezas salen de
    /// Art/Fauna/gallinas (Art/scripts/fauna_gallinas.py) y se animan por código en <see cref="Gallina"/>; no llevan
    /// colisionador. Los dos sitios son hierba libre junto a una valla, fuera de los caminos, de la plaza y del cruce de
    /// Pip, y sin copa de árbol ni muro entre ellos y la cámara ISO (medido sobre la escena con 2,3 m de radio).
    /// </summary>
    public static partial class SandboxBuilder
    {
        const string GallinasModelPath = Root + "/Art/Models/Fauna/Gallinas.fbx";
        const string GallinasMaterialFolder = Root + "/Materials/Fauna";

        // Articulaciones: las mismas cifras que PIVOTES en Art/scripts/fauna_gallinas.py.
        static readonly Vector3 GallinaHip = new Vector3(0f, 0.085f, 0f);
        static readonly Vector3 GallinaNeck = new Vector3(0f, 0.225f, 0.07f);
        static readonly Vector3 GallinaShoulder = new Vector3(0.1f, 0.205f, 0.04f);
        static readonly Vector3 GallinaLeg = new Vector3(0.052f, 0.085f, 0f);

        static readonly (string name, Vector3 center, float radius, (string variant, float x, float z, float yaw)[] hens)[] GallinaFlocks =
        {
            // Junto a la valla este del huerto de Brumo, al sur del camino de la cabaña.
            ("Gallinas del huerto de Brumo", new Vector3(-24.2f, 0f, -4.4f), 2.3f, new[]
            {
                ("Blanca", -0.9f, 0.5f, 140f), ("Parda", 0.7f, -0.6f, 300f), ("Pinta", -0.2f, -1.2f, 60f),
            }),
            // Entre la valla sur del huerto del noreste y la valla norte del patio de Pip.
            ("Gallinas del huerto del noreste", new Vector3(27.6f, 0f, 12.3f), 2.2f, new[]
            {
                ("Parda", -0.8f, 0.4f, 200f), ("Blanca", 0.9f, 0.7f, 20f), ("Pinta", 0.2f, -0.9f, 250f),
            }),
        };

        // Clave de Blender → color de juego, sRGB (los mismos que COLORES en fauna_gallinas.py).
        static readonly Dictionary<string, Color32> GallinaColors = new Dictionary<string, Color32>
        {
            ["GallinaBlanca"] = new Color32(240, 234, 218, 255), ["GallinaBlancaSombra"] = new Color32(212, 200, 178, 255),
            ["GallinaParda"] = new Color32(176, 112, 62, 255), ["GallinaPardaOscura"] = new Color32(120, 74, 44, 255),
            ["GallinaPardaClara"] = new Color32(208, 152, 94, 255), ["GallinaPinta"] = new Color32(84, 80, 86, 255),
            ["GallinaPintaOscura"] = new Color32(54, 52, 60, 255), ["GallinaMota"] = new Color32(230, 224, 210, 255),
            ["GallinaCresta"] = new Color32(212, 54, 46, 255), ["GallinaBarbilla"] = new Color32(188, 42, 40, 255),
            ["GallinaPico"] = new Color32(240, 172, 60, 255), ["GallinaPata"] = new Color32(232, 160, 58, 255),
            ["GallinaOjo"] = new Color32(20, 16, 18, 255), ["GallinaBrillo"] = new Color32(252, 250, 244, 255),
        };

        /// <summary>Coloca las gallinas bajo <paramref name="parent"/>. Sin el FBX avisa y no hace nada.</summary>
        static void BuildGallinas(Transform parent)
        {
            var model = AssetDatabase.LoadAssetAtPath<GameObject>(GallinasModelPath);
            if (model == null)
            {
                Debug.LogWarning($"[El Bosque] Gallinas: falta {GallinasModelPath}; no se colocan");
                return;
            }
            var pieces = new Dictionary<string, MeshFilter>();
            foreach (MeshFilter filter in model.GetComponentsInChildren<MeshFilter>(true))
                if (filter.sharedMesh != null) pieces[filter.name] = filter;

            var materials = new Dictionary<string, Material>();
            Transform holder = Group("Gallinas", parent);
            for (int f = 0; f < GallinaFlocks.Length; f++)
            {
                var flock = GallinaFlocks[f];
                Transform group = Group(flock.name, holder);
                foreach (var (variant, x, z, yaw) in flock.hens)
                {
                    Vector3 at = OnGround(flock.center + new Vector3(x, 0f, z));
                    BuildGallina(group, pieces, materials, variant, at, yaw, OnGround(flock.center), flock.radius, f);
                }
            }
        }

        static void BuildGallina(Transform parent, Dictionary<string, MeshFilter> pieces, Dictionary<string, Material> materials, string variant,
            Vector3 position, float yaw, Vector3 home, float radius, int flock)
        {
            Transform hen = Group($"Gallina {variant}", parent);
            hen.SetPositionAndRotation(position, Quaternion.Euler(0f, yaw, 0f));

            Transform Piece(string piece, Transform under, Vector3 local, bool shadows = true)
            {
                var go = new GameObject(piece);
                go.transform.SetParent(under, false);
                go.transform.localPosition = local;
                if (!pieces.TryGetValue(piece, out MeshFilter source))
                {
                    Debug.LogWarning($"[El Bosque] Gallinas: falta la pieza «{piece}» en el FBX");
                    return go.transform;
                }
                go.AddComponent<MeshFilter>().sharedMesh = source.sharedMesh;
                var renderer = go.AddComponent<MeshRenderer>();
                Material[] shared = source.GetComponent<MeshRenderer>().sharedMaterials;
                var own = new Material[shared.Length];
                for (int i = 0; i < shared.Length; i++) own[i] = GallinaMaterial(shared[i] != null ? shared[i].name : "GallinaBlanca", materials);
                renderer.sharedMaterials = own;
                if (!shadows) renderer.shadowCastingMode = ShadowCastingMode.Off;
                return go.transform;
            }

            string prefix = $"Gallina_{variant}_";
            Transform body = Piece(prefix + "Cuerpo", hen, GallinaHip);
            Transform head = Piece(prefix + "Cabeza", body, GallinaNeck - GallinaHip);
            Transform eyelids = Piece(prefix + "Parpados", head, Vector3.zero, shadows: false);
            Transform wingRight = Piece(prefix + "Ala_D", body, GallinaShoulder - GallinaHip);
            Vector3 left = new Vector3(-GallinaShoulder.x, GallinaShoulder.y, GallinaShoulder.z);
            Transform wingLeft = Piece(prefix + "Ala_I", body, left - GallinaHip);
            Transform legRight = Piece("Gallina_Pata_D", hen, GallinaLeg);
            Transform legLeft = Piece("Gallina_Pata_I", hen, new Vector3(-GallinaLeg.x, GallinaLeg.y, GallinaLeg.z));
            eyelids.gameObject.SetActive(false);

            var gallina = hen.gameObject.AddComponent<Gallina>();
            Set(gallina, "home", p => p.vector3Value = home);
            SetFloat(gallina, "roamRadius", radius);
            SetInt(gallina, "flock", flock);
            SetRef(gallina, "body", body);
            SetRef(gallina, "head", head);
            SetRef(gallina, "wingLeft", wingLeft);
            SetRef(gallina, "wingRight", wingRight);
            SetRef(gallina, "legLeft", legLeft);
            SetRef(gallina, "legRight", legRight);
            SetRef(gallina, "eyelids", eyelids.gameObject);
        }

        /// <summary>Material de color liso con el sombreado de la fauna del sendero.</summary>
        static Material GallinaMaterial(string key, Dictionary<string, Material> cache)
        {
            if (cache.TryGetValue(key, out Material cached)) return cached;
            if (!GallinaColors.TryGetValue(key, out Color32 color))
            {
                Debug.LogWarning($"[El Bosque] Gallinas: material de Blender sin traducir: «{key}»");
                color = new Color32(255, 0, 255, 255);
            }
            if (!AssetDatabase.IsValidFolder(GallinasMaterialFolder)) AssetDatabase.CreateFolder(Root + "/Materials", "Fauna");
            string path = $"{GallinasMaterialFolder}/{key}.mat";
            Shader shader = Shader.Find("ElBosque/Dibujo");
            var material = AssetDatabase.LoadAssetAtPath<Material>(path);
            if (material == null)
            {
                material = new Material(shader);
                AssetDatabase.CreateAsset(material, path);
            }
            else if (material.shader != shader) material.shader = shader;

            material.SetTexture("_BaseMap", null);
            material.SetColor("_BaseColor", color);
            material.SetFloat("_MapScale", 0.5f);
            material.SetFloat("_MapObjectSpace", 1f);
            material.SetFloat("_TileShuffle", 0f);
            material.SetColor("_ShadeColor", SenderoShade);
            material.SetFloat("_HighlightBoost", 0.1f);
            material.SetFloat("_ShadeThreshold", 0.05f);
            material.SetFloat("_LightWrap", 0.45f);
            material.SetFloat("_PatchStrength", 0f);
            material.SetColor("_EmissionColor", Color.black);
            material.SetFloat("_Cull", (float)CullMode.Back);
            material.SetFloat("_WindStrength", 0f);
            EditorUtility.SetDirty(material);
            return cache[key] = material;
        }
    }
}
