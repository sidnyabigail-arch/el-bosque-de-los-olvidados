using System;
using ElBosque.Audio;
using UnityEngine;
using UnityEngine.SceneManagement;

namespace ElBosque.EditorTools
{
    public static partial class SandboxBuilder
    {
        // Los prismas de tránsito no comparten material con las tablas y los sillares visibles.
        // Se identifica la pieza al montar el nivel, tanto al regenerarlo como al actualizar una escena anterior.
        static void ConfiguraSuperficiesDePaso(Scene escena, string region)
        {
            if (region != "CumbresEco" && region != "PantanoOlvido") return;
            foreach (var raiz in escena.GetRootGameObjects())
            foreach (var colision in raiz.GetComponentsInChildren<MeshCollider>(true))
            {
                string id = colision.name;
                Surface baseSuelo;
                if (region == "CumbresEco" && id.StartsWith("Cumbres_Rampa_", StringComparison.Ordinal))
                    baseSuelo = id is "Cumbres_Rampa_r01" or "Cumbres_Rampa_r14" ? Surface.Tierra : Surface.Piedra;
                else if (region == "PantanoOlvido" && (id.StartsWith("Cinta-", StringComparison.Ordinal) || id == "Terrasse-coro"))
                    baseSuelo = id is "Terrasse-coro" or "Cinta-coro-centro" or "Cinta-rellano-oeste-laboratorio" ? Surface.Piedra : Surface.Madera;
                else continue;
                if (!colision.TryGetComponent(out FootstepSurface marca)) marca = colision.gameObject.AddComponent<FootstepSurface>();
                marca.Configure(baseSuelo);
                if (id == "Cinta-escalera-laboratorio") marca.ConfigurarTramoSuperior(Surface.Piedra, .42f);
                UnityEditor.EditorUtility.SetDirty(marca);
            }
        }
    }
}
