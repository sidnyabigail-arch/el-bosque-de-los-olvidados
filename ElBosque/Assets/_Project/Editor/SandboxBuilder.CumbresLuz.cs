using System;
using System.Linq;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

namespace ElBosque.EditorTools
{
    public static partial class SandboxBuilder
    {
        static void CuContrasteAlpino(Transform mundo)
        {
            string ruta=CumbresMateriales+"/Contraste del aire de sierra.asset";
            var perfil=AssetDatabase.LoadAssetAtPath<VolumeProfile>(ruta);
            if(!perfil)
            {
                perfil=ScriptableObject.CreateInstance<VolumeProfile>();
                AssetDatabase.CreateAsset(perfil,ruta);
            }
            if(!perfil.TryGet<ColorAdjustments>(out var color))
            {
                color=perfil.Add<ColorAdjustments>();
                AssetDatabase.AddObjectToAsset(color,perfil);
            }
            // La luz de mediodía separa la pizarra en sombra y el borde soleado de cada cornisa.
            color.contrast.Override(37f);
            color.postExposure.Override(.12f);
            color.saturation.Override(3f);
            EditorUtility.SetDirty(perfil);EditorUtility.SetDirty(color);
            var volumen=Group("Luz en el aire de Cumbres",mundo).gameObject.AddComponent<Volume>();
            volumen.isGlobal=true;volumen.priority=4;volumen.sharedProfile=perfil;
        }

        // Las dos cámaras de Cumbres comparten el índice en los niveles de calidad del
        // proyecto. Cada uno conserva su renderer predeterminado para las demás regiones.
        static int CuPerfilDeCamara()
        {
            int indiceComun=-1;
            foreach(string plataforma in new[]{"PC","Mobile"})
            {
                string nombre="Luz de las Cumbres "+plataforma;
                string ruta=CumbresMateriales+"/"+nombre+".asset";
                var datos=AssetDatabase.LoadAssetAtPath<ScriptableRendererData>(ruta);
                if(!datos)
                {
                    if(!AssetDatabase.CopyAsset("Assets/Settings/"+plataforma+"_Renderer.asset",ruta))
                        throw new InvalidOperationException("No se pudo crear el renderer de montaña "+plataforma);
                    datos=AssetDatabase.LoadAssetAtPath<ScriptableRendererData>(ruta);
                }
                foreach(var efecto in datos.rendererFeatures.Where(f=>f && f.name=="ScreenSpaceAmbientOcclusion"))
                {
                    var objeto=new SerializedObject(efecto);
                    var ajustes=objeto.FindProperty("m_Settings");
                    // Contacto bajo los cantos, conservando luz ambiente en las caras de esquisto.
                    ajustes.FindPropertyRelative("Intensity").floatValue=.40f;
                    ajustes.FindPropertyRelative("Radius").floatValue=.19f;
                    ajustes.FindPropertyRelative("Samples").intValue=0;
                    ajustes.FindPropertyRelative("DirectLightingStrength").floatValue=.10f;
                    objeto.ApplyModifiedPropertiesWithoutUndo();
                }
                foreach(var efecto in datos.rendererFeatures.OfType<FullScreenPassRendererFeature>())
                {
                    if(efecto.name!="Bordes")continue;
                    string rutaTinta=CumbresMateriales+"/Tinta de las Cumbres.mat";
                    var tinta=AssetDatabase.LoadAssetAtPath<Material>(rutaTinta);
                    if(!tinta){tinta=new Material(efecto.passMaterial);AssetDatabase.CreateAsset(tinta,rutaTinta);}
                    tinta.SetColor("_OutlineColor",new Color(.20f,.19f,.25f,.40f));
                    tinta.SetFloat("_NormalThreshold",.48f);
                    tinta.SetFloat("_DepthThreshold",.15f);
                    efecto.passMaterial=tinta;
                    EditorUtility.SetDirty(efecto);EditorUtility.SetDirty(tinta);
                }
                var asset=AssetDatabase.LoadAssetAtPath<UniversalRenderPipelineAsset>("Assets/Settings/"+plataforma+"_RPAsset.asset");
                var perfil=new SerializedObject(asset);
                var lista=perfil.FindProperty("m_RendererDataList");
                int indice=0;
                while(indice<lista.arraySize && lista.GetArrayElementAtIndex(indice).objectReferenceValue!=datos)indice++;
                if(indice==lista.arraySize)
                {
                    lista.InsertArrayElementAtIndex(indice);
                    lista.GetArrayElementAtIndex(indice).objectReferenceValue=datos;
                    perfil.ApplyModifiedPropertiesWithoutUndo();
                }
                if(indiceComun>=0 && indiceComun!=indice)throw new InvalidOperationException("Índice de cámara incompatible entre PC y móvil.");
                indiceComun=indice;
            }
            return indiceComun;
        }
    }
}
