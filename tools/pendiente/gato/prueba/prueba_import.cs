// Importación de prueba del gato de Tripo, fuera de Play y sin tocar el gato del juego: dos copias de Gato_Animado.fbx en
// Art/Models/_PruebaGato/, una como Humanoid con CharacterImport (brazos en cruz y máscara con todos los huesos) y otra como
// Generic (los clips tal como salen de Blender). Compara, clip a clip y dibujo a dibujo, dónde quedan manos, pies, rodillas,
// codos, cabeza, cola, cabo, campanita y bolso en las dos (lo que Humanoid cambia: recortes de músculo y retargeting), qué
// músculos se salen de su rango, si los huesos que Humanoid no conoce llevan curvas, y los identificadores de los objetos
// que guardan las escenas. Escribe el informe en __OUT__ y borra la carpeta de prueba si __BORRA__ es true.
string src = "/home/usuario/Projects/Game/Art/Personajes/fbx/Gato_Animado.fbx";
string dir = "Assets/_Project/Art/Models/_PruebaGato";
string pH = dir + "/GatoH.fbx", pG = dir + "/GatoG.fbx";
var sb = new System.Text.StringBuilder();
if (!UnityEditor.AssetDatabase.IsValidFolder(dir)) UnityEditor.AssetDatabase.CreateFolder("Assets/_Project/Art/Models", "_PruebaGato");
if (!System.IO.File.Exists(pH)) { System.IO.File.Copy(src, pH); System.IO.File.Copy(src, pG); UnityEditor.AssetDatabase.ImportAsset(pH); UnityEditor.AssetDatabase.ImportAsset(pG); }
var ig = (UnityEditor.ModelImporter)UnityEditor.AssetImporter.GetAtPath(pG);
ig.animationType = UnityEditor.ModelImporterAnimationType.Generic;
ig.importAnimation = true;
ig.clipAnimations = System.Linq.Enumerable.ToArray(System.Linq.Enumerable.Select(ig.defaultClipAnimations, t => { t.name = t.takeName.Substring(t.takeName.LastIndexOf('|') + 1); return t; }));
ig.SaveAndReimport();
sb.AppendLine(ElBosque.EditorTools.CharacterImport.ConfigureHumanoid(pH));
ElBosque.EditorTools.CharacterImport.ConfigureClips(pH);
var ih = (UnityEditor.ModelImporter)UnityEditor.AssetImporter.GetAtPath(pH);
foreach (var c in ih.clipAnimations) { var mk = new UnityEngine.AvatarMask(); c.ConfigureMaskFromClip(ref mk); int act = 0; for (int i = 0; i < mk.transformCount; i++) if (mk.GetTransformActive(i)) act++; sb.Append(c.name + " máscara " + c.maskType + " (" + mk.transformCount + " rutas, " + act + " activas); "); }
sb.AppendLine();
var modelH = UnityEditor.AssetDatabase.LoadAssetAtPath<UnityEngine.GameObject>(pH);
// Identificadores (las escenas guardan los del gato antiguo: raíz -8679921383154817045, Animator 5866666021909216657,
// malla -3382042023680458526, LeftUpLeg 8083214695179537050, RightUpLeg -810153037937371275).
foreach (var o in new UnityEngine.Object[] { modelH.transform, modelH.GetComponent<UnityEngine.Animator>(), modelH.GetComponentInChildren<UnityEngine.SkinnedMeshRenderer>() })
{ string g; long id; UnityEditor.AssetDatabase.TryGetGUIDAndLocalFileIdentifier(o, out g, out id); sb.Append(o.GetType().Name + " " + o.name + " " + id + "; "); }
foreach (var t in modelH.GetComponentsInChildren<UnityEngine.Transform>(true)) if (t.name == "LeftUpLeg" || t.name == "RightUpLeg") { string g; long id; UnityEditor.AssetDatabase.TryGetGUIDAndLocalFileIdentifier(t, out g, out id); sb.Append(t.name + " " + id + " rot " + t.localRotation.ToString("F4") + "; "); }
var smrH = modelH.GetComponentInChildren<UnityEngine.SkinnedMeshRenderer>();
sb.AppendLine("malla " + smrH.sharedMesh.name + " " + smrH.sharedMesh.vertexCount + " vért., " + smrH.sharedMesh.triangles.Length / 3 + " triáng., " + smrH.sharedMesh.subMeshCount + " submallas, UV " + smrH.sharedMesh.uv.Length + ", materiales " + smrH.sharedMaterials.Length + " (" + smrH.sharedMaterials[0].name + "), padre " + smrH.transform.parent.name + ", huesos " + smrH.bones.Length);
var avatar = modelH.GetComponent<UnityEngine.Animator>().avatar;
sb.AppendLine("avatar " + (avatar != null ? avatar.name + " válido " + avatar.isValid + " humano " + avatar.isHuman : "ninguno"));

var scene = UnityEditor.SceneManagement.EditorSceneManager.NewPreviewScene();
try
{
    var h = (UnityEngine.GameObject)UnityEditor.PrefabUtility.InstantiatePrefab(modelH, scene);
    var g = (UnityEngine.GameObject)UnityEditor.PrefabUtility.InstantiatePrefab(UnityEditor.AssetDatabase.LoadAssetAtPath<UnityEngine.GameObject>(pG), scene);
    System.Func<UnityEngine.GameObject, System.Collections.Generic.Dictionary<string, UnityEngine.Transform>> bonesOf = go =>
    { var d = new System.Collections.Generic.Dictionary<string, UnityEngine.Transform>(); foreach (var t in go.GetComponentsInChildren<UnityEngine.Transform>(true)) if (!d.ContainsKey(t.name)) d[t.name] = t; return d; };
    var bh = bonesOf(h); var bg = bonesOf(g);
    string[] watch = { "LeftHand", "RightHand", "Dedos.L", "Dedos.R", "LeftForeArm", "RightForeArm", "LeftFoot", "RightFoot", "LeftToeBase", "RightToeBase", "LeftLeg", "RightLeg", "Head", "Oreja.L", "Oreja.R", "Tail3", "Tail5", "Bufanda3", "Bufanda4", "Campanita", "Bolso" };
    var hp = new UnityEngine.HumanPoseHandler(avatar, g.transform);
    var pose = new UnityEngine.HumanPose();
    var clipsG = new System.Collections.Generic.Dictionary<string, UnityEngine.AnimationClip>();
    foreach (var o in UnityEditor.AssetDatabase.LoadAllAssetsAtPath(pG)) if (o is UnityEngine.AnimationClip ac && !ac.name.StartsWith("__preview__")) clipsG[ac.name] = ac;
    foreach (var o in UnityEditor.AssetDatabase.LoadAllAssetsAtPath(pH))
    {
        if (!(o is UnityEngine.AnimationClip ch) || ch.name.StartsWith("__preview__") || !clipsG.ContainsKey(ch.name)) continue;
        var cg = clipsG[ch.name];
        int frames = UnityEngine.Mathf.RoundToInt(ch.length * ch.frameRate);
        float worst = 0f; string worstAt = ""; float tailRot = 0f, scarfRot = 0f;
        var outOfRange = new System.Collections.Generic.Dictionary<string, float>();
        var perBone = new System.Collections.Generic.Dictionary<string, float>();
        for (int f = 0; f <= frames; f++)
        {
            float t = UnityEngine.Mathf.Min(ch.length, f / ch.frameRate);
            cg.SampleAnimation(g, t);
            hp.GetHumanPose(ref pose);
            for (int m = 0; m < pose.muscles.Length; m++)
            {
                float v = UnityEngine.Mathf.Abs(pose.muscles[m]);
                if (v > 1.02f) { string k = UnityEngine.HumanTrait.MuscleName[m]; if (!outOfRange.ContainsKey(k) || outOfRange[k] < v) outOfRange[k] = v; }
            }
            ch.SampleAnimation(h, t);
            foreach (var n in watch)
            {
                if (!bh.ContainsKey(n) || !bg.ContainsKey(n)) continue;
                var a = h.transform.InverseTransformPoint(bh[n].position);
                var b = g.transform.InverseTransformPoint(bg[n].position);
                float e = (a - b).magnitude;
                if (!perBone.ContainsKey(n) || perBone[n] < e) perBone[n] = e;
                if (e > worst) { worst = e; worstAt = n + " f" + f; }
            }
            tailRot = UnityEngine.Mathf.Max(tailRot, UnityEngine.Quaternion.Angle(bh["Tail3"].localRotation, bg["Tail3"].localRotation));
            scarfRot = UnityEngine.Mathf.Max(scarfRot, UnityEngine.Quaternion.Angle(bh["Bufanda3"].localRotation, bg["Bufanda3"].localRotation));
        }
        int tailCurves = 0, scarfCurves = 0, otherExtra = 0;
        foreach (var bnd in UnityEditor.AnimationUtility.GetCurveBindings(ch)) { if (bnd.path.Contains("Tail")) tailCurves++; else if (bnd.path.Contains("Bufanda")) scarfCurves++; else if (bnd.path != "") otherExtra++; }
        sb.Append("[curvas: cola " + tailCurves + ", bufanda " + scarfCurves + ", otros huesos " + otherExtra + "] ");
        sb.Append(ch.name + " (" + frames + " f): peor " + (worst * 100f).ToString("0.0") + " cm en " + worstAt + " · ");
        foreach (var kv in perBone) if (kv.Value > 0.01f) sb.Append(kv.Key + " " + (kv.Value * 100f).ToString("0.0") + " ");
        sb.Append("· Tail3 " + tailRot.ToString("0.0") + "°, Bufanda3 " + scarfRot.ToString("0.0") + "° de diferencia");
        if (outOfRange.Count > 0) { sb.Append(" · músculos fuera de rango:"); foreach (var kv in outOfRange) sb.Append(" " + kv.Key + " " + kv.Value.ToString("0.00")); }
        sb.AppendLine();
    }
    hp.Dispose();
}
finally { UnityEditor.SceneManagement.EditorSceneManager.ClosePreviewScene(scene); }
System.IO.File.WriteAllText("__OUT__", sb.ToString());
if (__BORRA__) UnityEditor.AssetDatabase.DeleteAsset(dir);
return "informe en __OUT__";
