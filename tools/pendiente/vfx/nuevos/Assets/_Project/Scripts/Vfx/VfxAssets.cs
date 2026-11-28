using UnityEngine;

namespace ElBosque.Vfx
{
    /// <summary>
    /// Material, atlas y mallas compartidos por todos los efectos. Se generan una vez (al arrancar el juego o al montar la galería
    /// en el Editor) y no se guardan en ninguna escena. Si Unity los destruye (salir de Play con la recarga de dominio apagada),
    /// se vuelven a generar al pedirlos.
    /// </summary>
    public sealed class VfxAssets
    {
        static VfxAssets shared;

        public readonly Material Material;
        public readonly Texture2D Atlas;
        /// <summary>Arco del zarpazo (cinta curva en el plano XZ, delante del origen), de izquierda a derecha y al revés.</summary>
        public readonly Mesh ArcRight, ArcLeft;

        public static VfxAssets Shared
        {
            get
            {
                if (shared == null || !shared.Valid) shared = new VfxAssets();
                return shared;
            }
        }

        bool Valid => Material != null && Atlas != null && ArcRight != null && ArcLeft != null;

        VfxAssets()
        {
            Atlas = VfxAtlas.Build();
            Material = new Material(LoadShader()) { name = "Vfx Dibujo", hideFlags = HideFlags.DontSave };
            if (Material.HasProperty("_MainTex")) Material.SetTexture("_MainTex", Atlas);
            if (Material.HasProperty("_BaseMap")) Material.SetTexture("_BaseMap", Atlas);
            ArcRight = VfxMeshes.Arc("Vfx Arco D", false);
            ArcLeft = VfxMeshes.Arc("Vfx Arco I", true);
        }

        static Shader LoadShader()
        {
            var recursos = Resources.Load<VfxRecursos>("VfxRecursos");
            if (recursos != null && recursos.dibujo != null && recursos.dibujo.isSupported) return recursos.dibujo;
            Shader s = Shader.Find("ElBosque/Vfx/Dibujo");
            if (s != null && s.isSupported) return s;
            Debug.LogWarning("Vfx: no encuentro ElBosque/Vfx/Dibujo; uso las partículas de URP (las formas saldrán difuminadas).");
            return Shader.Find("Universal Render Pipeline/Particles/Unlit");
        }
    }
}
