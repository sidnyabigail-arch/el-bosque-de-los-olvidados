using UnityEditor;

namespace ElBosque.EditorTools
{
    /// <summary>Los gestos del Conservador se reproducen sobre la raíz fija de la arena.</summary>
    sealed class ImportarConservadorSandbox : AssetPostprocessor
    {
        const string Modelo = "Assets/_Project/Art/Models/ConservadorSandbox.fbx";

        internal const string Deslizamiento = "Assets/_Project/Art/Animations/DeslizamientoConservador.fbx";

        void OnPreprocessModel()
        {
            if (assetPath != Modelo && assetPath != Deslizamiento) return;
            var modelo = (ModelImporter)assetImporter;
            modelo.animationType = ModelImporterAnimationType.Generic;
            modelo.avatarSetup = ModelImporterAvatarSetup.CreateFromThisModel;
            modelo.importAnimation = true;
            modelo.importCameras = false;
            modelo.importLights = false;
            modelo.optimizeGameObjects = false;
            if (assetPath == Deslizamiento) modelo.preserveHierarchy = true;
        }

        void OnPreprocessAnimation()
        {
            if (assetPath != Modelo && assetPath != Deslizamiento) return;
            var modelo = (ModelImporter)assetImporter;
            var tomas = modelo.defaultClipAnimations;
            foreach (var toma in tomas)
            {
                // Blender antepone el nombre del esqueleto al nombre de la acción.
                toma.name = toma.takeName.Substring(toma.takeName.LastIndexOf('|') + 1);
                toma.loopTime = toma.name == "Reposo";
                toma.loopPose = toma.loopTime;
                toma.lockRootRotation = true;
                toma.keepOriginalOrientation = true;
                toma.lockRootHeightY = true;
                toma.keepOriginalPositionY = true;
                toma.lockRootPositionXZ = true;
                toma.keepOriginalPositionXZ = true;
            }
            modelo.clipAnimations = tomas;
        }
    }
}
