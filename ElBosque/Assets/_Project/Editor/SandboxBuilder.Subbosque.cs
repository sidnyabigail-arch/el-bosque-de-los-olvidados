using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using ElBosque.Cameras;
using ElBosque.Interaction;
using ElBosque.Player;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;
using Object = UnityEngine.Object;

namespace ElBosque.EditorTools
{
    public static partial class SandboxBuilder
    {
        const string SubScene = Root + "/Scenes/Subbosque.unity";
        const string SubArt = Root + "/Art/Models/Subbosque";
        const string SubMeshes = SubArt + "/Relieve";
        const string SubTextures = Root + "/Art/Textures/Subbosque";
        const string SubMaterials = Root + "/Materials/Subbosque";
        public static readonly Vector3 SubCameraPosition = new Vector3(-3.483935f,55.2f,-142.930677f);
        public static Vector3 SubPixel(float x, float y, float level)
        {
            float scale = (SubCameraPosition.y-level) / (y + 1950f);
            return new Vector3(SubCameraPosition.x + (x-768)*scale,level,SubCameraPosition.z+6400*scale);
        }
        [Serializable] class SubPoint { public int x,y; public float h; public Vector3 World => SubPixel(x,y,h); }
        [Serializable] class SubTerrace { public string nombre; public float cota; public SubPoint[] puntos; }
        [Serializable] class SubWalk { public string nombre; public float ancho; public SubPoint[] puntos; }
        [Serializable] class SubPlan { public SubTerrace[] terrazas; public SubWalk[] pasos; }
        static readonly Dictionary<string,Material> subMaterials = new Dictionary<string,Material>();
        static readonly Dictionary<string,(Mesh mesh, Material[] mats)> subPieces = new Dictionary<string,(Mesh,Material[])>();

        [MenuItem("El Bosque/Subbosque/Construir región")]
        public static void BuildSubbosque() => MakeSubbosque(true);
        [MenuItem("El Bosque/Subbosque/Construir trazado medido")]
        public static void BuildSubbosqueBase() => MakeSubbosque(false);

        static void MakeSubbosque(bool finishedArt)
        {
            if (EditorApplication.isPlaying) throw new InvalidOperationException("Sal de Play para regenerar el Subbosque.");
            var previous = UnityEngine.SceneManagement.SceneManager.GetActiveScene();
            if(previous.isDirty) throw new InvalidOperationException("Hay una escena con cambios pendientes: " + previous.path);
            string json = Path.GetFullPath(Path.Combine(Application.dataPath,"../../Art/Subbosque/referencia/terrazas.json"));
            var plan = JsonUtility.FromJson<SubPlan>(File.ReadAllText(json));
            if (plan.terrazas.Length == 0 || plan.pasos.Length == 0) throw new InvalidDataException(json);
            foreach (string path in new[]{SubArt,SubMeshes,SubMaterials})
                if (!AssetDatabase.IsValidFolder(path)) AssetDatabase.CreateFolder(Path.GetDirectoryName(path).Replace('\\','/'), Path.GetFileName(path));
            subMaterials.Clear();
            subPieces.Clear();
            if(finishedArt) SubLoadModels();
            var scene=EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
            Ids="subbosque"; channels.Clear(); placedTrees.Clear();
            var world=new GameObject("Mundo").transform;
            LightSubbosque();
            var cat=BuildCat(SubPixel(388,941,0)+Vector3.up*.035f,38);
            Camera camera=BuildCamera(cat.transform);
            camera.clearFlags=CameraClearFlags.SolidColor;
            camera.backgroundColor=SubColor("302940");
            camera.farClipPlane=230;
            SubGrade(camera);
            var rig=camera.GetComponent<CameraRigISO>();
            SetFloat(rig,"azimuth",0);
            SetFloat(rig,"visibleHeight",10.5f);
            var interactor=WireCat(cat,camera.transform);
            var director=BuildDirector(camera,cat);
            AddCatCombat(cat,director); AddResonance(cat,director); AddCatAnimation(cat);
            BuildSystems(cat.GetComponent<PlayerInputReader>(),interactor,director,camera);
            AddP05Interface(cat,director,"Tres calles, tres épocas. El pozo lleva de vuelta a Valdara.");
            var review=Group("Vista de revisión",world).gameObject.AddComponent<Camera>();
            review.transform.SetPositionAndRotation(SubCameraPosition,Quaternion.identity);
            review.clearFlags=CameraClearFlags.SolidColor; review.backgroundColor=SubColor("302940");
            review.nearClipPlane=1; review.farClipPlane=250; review.enabled=false;
            review.GetUniversalAdditionalCameraData().renderPostProcessing=true;
            var floors=Group("Terrazas y calles",world);
            foreach(var deck in plan.terrazas) SubBuildTerrace(floors,deck,plan);
            foreach(var route in plan.pasos) SubBuildWalk(floors,route);
            SubParapets(world,plan);
            SubScenery(world,finishedArt,plan);
            if (finishedArt)
            {
                SubColocacionesAutor(world);
                SubImplantarPlano(world);
            }
            SubAgruparObras(world);
            if (finishedArt) PrepareArchiveJourney(world, false);
            foreach(var light in Object.FindObjectsByType<Light>())light.GetUniversalAdditionalLightData();
            if (finishedArt)
            {
                MontaReflejos(scene, "Subbosque");
                MontaVida(scene, "Subbosque");
                MontaLuz(scene, "Subbosque");
            }
            EditorSceneManager.SaveScene(scene,SubScene);
            if (finishedArt && !EditorBuildSettings.scenes.Any(entry => entry.path == SubScene))
                EditorBuildSettings.scenes = EditorBuildSettings.scenes.Concat(new[] {new EditorBuildSettingsScene(SubScene, true)}).ToArray();
            AssetDatabase.SaveAssets();
            SubbosqueReview.FrameSceneView();
        }

        static void LightSubbosque()
        {
            RenderSettings.ambientMode=AmbientMode.Trilight;
            RenderSettings.ambientSkyColor=SubColor("b9b2cf");
            RenderSettings.ambientEquatorColor=SubColor("8e849c");
            RenderSettings.ambientGroundColor=SubColor("635671");
            RenderSettings.fog=true;
            RenderSettings.fogMode=FogMode.ExponentialSquared;
            RenderSettings.fogColor=SubColor("554862");
            RenderSettings.fogDensity=.0016f;
            var sun=new GameObject("Luz que desciende entre las raíces").AddComponent<Light>();
            sun.type=LightType.Directional; sun.color=SubColor("f4e9ff"); sun.intensity=1.14f;
            sun.transform.rotation=Quaternion.Euler(52,-28,0); sun.shadows=LightShadows.Soft;
            sun.shadowStrength=.59f; sun.shadowBias=.06f;
        }
        static void SubGrade(Camera camera)
        {
            const string path=Root+"/Settings/Subbosque_Ambiente.asset";
            var profile=AssetDatabase.LoadAssetAtPath<VolumeProfile>(path);
            if(!profile){profile=ScriptableObject.CreateInstance<VolumeProfile>();AssetDatabase.CreateAsset(profile,path);}
            Effect<Tonemapping>(profile).mode.Override(TonemappingMode.Neutral);
            var contrast=Effect<ColorAdjustments>(profile);
            contrast.contrast.Override(18);contrast.saturation.Override(5);contrast.postExposure.Override(0f);
            var bloom=Effect<Bloom>(profile);bloom.threshold.Override(.88f);bloom.intensity.Override(.35f);bloom.scatter.Override(.66f);
            var volume=new GameObject("Aire de las galerías").AddComponent<Volume>();
            volume.isGlobal=true;volume.sharedProfile=profile;
            camera.GetUniversalAdditionalCameraData().renderPostProcessing=true;
            EditorUtility.SetDirty(profile);
        }
        static Color SubColor(string rgb)
        {
            ColorUtility.TryParseHtmlString("#"+rgb, out Color color);
            return color;
        }

        static Material SubMat(string id, string rgb, string texture=null, float repeat=.45f, float glow=0)
        {
            if(subMaterials.TryGetValue(id,out var mat)) return mat;
            string path=SubMaterials+"/"+id+".mat";
            mat=AssetDatabase.LoadAssetAtPath<Material>(path);
            if(mat==null){mat=new Material(Shader.Find("ElBosque/Dibujo"));AssetDatabase.CreateAsset(mat,path);}
            Color color=SubColor(rgb);
            mat.SetColor("_BaseColor",color); mat.SetColor("_ShadeColor",SubColor("a598b7"));
            mat.SetColor("_EmissionColor",color.linear*glow);
            mat.SetFloat("_Cull",0); mat.SetFloat("_MapScale",repeat); mat.SetFloat("_PatchStrength",0);
            if(texture!=null)
            {
                var tex=AssetDatabase.LoadAssetAtPath<Texture2D>(texture.StartsWith("Assets/")?texture:SubTextures+"/"+texture+".png");
                if(!tex) throw new FileNotFoundException(texture);
                mat.SetTexture("_BaseMap",tex);
            }
            EditorUtility.SetDirty(mat); subMaterials.Add(id,mat);return mat;
        }
        static Material SubFloor => SubMat("Calzada de juntas vivas","eee1f0","Calzada de juntas vivas",.41f);
        static Material SubWall => SubMat("Sillería de los canales","ded8ec","Aparejo de las galerías",.54f);
        static Material SubPavimento(string calle)
        {
            switch (calle)
            {
                case "Plaza del abasto":
                case "Desembarco del pozo":
                    return SubMat("Caliza del mercado","ffe8dd","Calzada de juntas vivas",.41f);
                default:
                    return SubFloor;
            }
        }
        static Material SubCap => SubMat("Cantos desgastados","a699af");
        static Material SubRock => SubMat("Esquisto morado","82718e",Root+"/Art/Textures/Sumergida/Risco.png",.25f);

        [Serializable] class SubPigment { public string kit,material,rgb; public float brillo; }
        [Serializable] class SubPalette { public SubPigment[] pigmentos; }
        static void SubLoadModels()
        {
            var source=Path.GetFullPath(Path.Combine(Application.dataPath,"../../Art/Subbosque/referencia/pigmentos.json"));
            var palette=JsonUtility.FromJson<SubPalette>(File.ReadAllText(source)).pigmentos.ToDictionary(p=>p.kit+"/"+p.material);
            foreach(string guid in AssetDatabase.FindAssets("t:Model",new[]{SubArt}))
            {
                var model=AssetDatabase.LoadAssetAtPath<GameObject>(AssetDatabase.GUIDToAssetPath(guid));
                foreach(var filter in model.GetComponentsInChildren<MeshFilter>(true))
                {
                    var materials=filter.GetComponent<MeshRenderer>().sharedMaterials.Select(m=>SubImportedMaterial(model.name,m,palette)).ToArray();
                    string key=filter.transform==model.transform?filter.sharedMesh.name:filter.name;
                    subPieces.Add(key,(filter.sharedMesh,materials));
                }
            }
        }
        static Material SubImportedMaterial(string kit,Material original, Dictionary<string,SubPigment> palette)
        {
            if(!original || !palette.TryGetValue(kit+"/"+original.name,out var p))
                throw new InvalidDataException("Material sin pigmento en "+kit+": "+(original?original.name:"vacío"));
            if(kit=="Subbosque_Memorias" && p.material=="SB_EcoVelo")
                return SubMemoryVeil();
            if(kit=="Subbosque_Canteria" && p.material=="AguaCobalto")
                return SubWater(SubSurface.Pilon);
            if(kit=="Subbosque_Caverna" && (p.material=="AguaCresta" || p.material=="AguaCobalto"))
                return SubWater(SubSurface.Cascada);
            if(kit=="Subbosque_Caverna" && p.material=="AguaUmbria")
                return SubWater(SubSurface.Lago);
            if(kit=="Subbosque_Caverna" && p.material=="EspumaCascada")
                return SubWater(SubSurface.Espuma);
            string brushed=null;
            float repeat=.54f;
            string key=p.material;
            if(kit=="Subbosque_Caverna" && (key.StartsWith("Raiz") || key=="VetaRaiz"))
                brushed="Fibras de raíz perla";
            else if(kit=="Subbosque_Caverna" && key.StartsWith("Pizarra"))
            { brushed="Lascas de amatista"; repeat=.35f; }
            else if(key.Contains("Madera") || key.Contains("Roble") || key.Contains("Duela") ||
                    key=="TroncoArchivo" || key=="SBAb_Tabla")
            { brushed="Roble cepillado"; repeat=.92f; }
            else if(key.Contains("Pizarra") || key.Contains("Teja") || key.Contains("Laja"))
            { brushed="Láminas de pizarra"; repeat=1.4f; }
            else if(key.StartsWith("CalRosa") || key=="CalSombra" || key.Contains("Enlucido"))
            { brushed="Cal de las fachadas"; repeat=.86f; }
            else if(key.Contains("Piedra") || key.Contains("Sillar") || key.Contains("Caliza") ||
                    key.Contains("Dovela") || key.Contains("Grada"))
            { brushed="Talla de los sillares"; repeat=1.15f; }
            return SubMat(kit.Substring("Subbosque_".Length)+" "+key,p.rgb,brushed,repeat,p.brillo);
        }
        static Material SubMemoryVeil()
        {
            const string name=SubMaterials+"/Velo de las casas de memoria.mat";
            var mat=AssetDatabase.LoadAssetAtPath<Material>(name);
            if(!mat){mat=new Material(Shader.Find("ElBosque/Subbosque/Memoria entre paredes"));AssetDatabase.CreateAsset(mat,name);}
            mat.SetColor("_Mist",new Color(.55f,.40f,.92f,.31f));
            mat.SetColor("_Edge",new Color(.81f,.72f,1f,.23f));
            EditorUtility.SetDirty(mat);
            return mat;
        }
        static GameObject SubPlace(Transform parent,string id,float x,float y,float level,float yaw=0)
        {
            if(!subPieces.TryGetValue(id,out var piece)) throw new InvalidDataException("Falta integrar la pieza "+id);
            var go=Group(id,parent).gameObject;go.transform.localPosition=SubPixel(x,y,level);
            go.transform.localRotation=Quaternion.Euler(0,yaw,0);
            go.AddComponent<MeshFilter>().sharedMesh=piece.mesh;go.AddComponent<MeshRenderer>().sharedMaterials=piece.mats;
            return go;
        }
    }
}
