if (UnityEditor.EditorApplication.isPlaying) return "PLAY";
var act = UnityEngine.SceneManagement.SceneManager.GetActiveScene();
if (act.isDirty) return "SUCIA " + act.path;
string prev = act.path, target = "@@SCENE@@", dir = "@@DIR@@";
if (prev != target) UnityEditor.SceneManagement.EditorSceneManager.OpenScene(target);
System.IO.Directory.CreateDirectory(dir);
var go = new UnityEngine.GameObject("AuditCam"); go.hideFlags = UnityEngine.HideFlags.HideAndDontSave;
var cam = go.AddComponent<UnityEngine.Camera>();
var main = UnityEngine.Camera.main; if (main != null) cam.CopyFrom(main);
cam.orthographic = false; cam.fieldOfView = 58f; cam.nearClipPlane = 0.08f; cam.farClipPlane = 500f; cam.enabled = false;
UnityEngine.Rendering.Universal.CameraExtensions.GetUniversalAdditionalCameraData(cam).renderPostProcessing = true;
int W = 960, H = 540;
var rt = new UnityEngine.RenderTexture(W, H, 24); var tex = new UnityEngine.Texture2D(W, H, UnityEngine.TextureFormat.RGB24, false);
var sb = new System.Text.StringBuilder(); int n = 0;
System.Action<string, UnityEngine.Vector3, UnityEngine.Vector3> shot = (name, pos, look) => {
  go.transform.position = pos; go.transform.LookAt(look);
  cam.targetTexture = rt; cam.Render(); cam.Render();
  UnityEngine.RenderTexture.active = rt; tex.ReadPixels(new UnityEngine.Rect(0, 0, W, H), 0, 0); tex.Apply();
  UnityEngine.RenderTexture.active = null; cam.targetTexture = null;
  System.IO.File.WriteAllBytes(dir + "/" + name + ".jpg", UnityEngine.ImageConversion.EncodeToJPG(tex, 88)); n++;
};
var mfs = UnityEngine.Resources.FindObjectsOfTypeAll<UnityEngine.MeshFilter>();
string[] names = { "Casa_Del_Mercado", "Casa_De_Teja", "Casa_De_La_Fotografia", "Archivo_De_Piedra", "Lector_Del_Archivo", "Refugio_Oriental", "Pozo_De_Acceso", "Puente_De_Dos_Ojos", "Porton_De_Raices", "Mesa_De_Comedor", "Toldo_De_Verduras", "Fuente_Del_Manantial" };
var all = new UnityEngine.Bounds(); bool has = false; int idx = 0;
foreach (var nm in names) {
  UnityEngine.MeshFilter found = null; idx++;
  foreach (var mf in mfs) { if (mf == null || mf.sharedMesh == null || !mf.gameObject.scene.IsValid() || !mf.gameObject.activeInHierarchy) continue; if (mf.sharedMesh.name.Contains(nm) || mf.gameObject.name.Contains(nm)) { found = mf; break; } }
  if (found == null) { sb.Append(nm + ":NO "); continue; }
  var r = found.GetComponent<UnityEngine.Renderer>(); if (r == null) continue;
  var b = r.bounds; if (!has) { all = b; has = true; } else all.Encapsulate(b);
  float d = UnityEngine.Mathf.Max(3.2f, UnityEngine.Mathf.Max(b.extents.x, b.extents.z) * 2.1f);
  float y = b.min.y + 1.1f; var look = new UnityEngine.Vector3(b.center.x, b.min.y + UnityEngine.Mathf.Min(b.size.y * 0.5f, 2.2f), b.center.z);
  string p = idx.ToString("00") + "_" + nm;
  shot(p + "_a-norte", new UnityEngine.Vector3(b.center.x + d * 0.35f, y, b.center.z + d), look);
  shot(p + "_b-lado", new UnityEngine.Vector3(b.center.x - d, y, b.center.z - d * 0.15f), look);
  sb.Append(nm + "=" + b.size.x.ToString("0.0") + "x" + b.size.y.ToString("0.0") + "x" + b.size.z.ToString("0.0") + " ");
}
if (has) {
  var c = all.center; float R = UnityEngine.Mathf.Max(all.extents.x, all.extents.z) * 0.85f; float hy = all.min.y + 8f; var lk = new UnityEngine.Vector3(c.x, all.min.y + 2f, c.z);
  shot("90_desde-el-norte", new UnityEngine.Vector3(c.x, hy + 5f, c.z + R), lk);
  shot("91_desde-el-este", new UnityEngine.Vector3(c.x + R, hy, c.z), lk);
  shot("92_desde-el-oeste", new UnityEngine.Vector3(c.x - R, hy, c.z), lk);
  shot("93_desde-el-sur-a-pie", new UnityEngine.Vector3(c.x, all.min.y + 1.3f, c.z - R * 0.8f), new UnityEngine.Vector3(c.x, all.min.y + 3f, c.z));
}
UnityEngine.Object.DestroyImmediate(go); rt.Release(); UnityEngine.Object.DestroyImmediate(tex);
if (prev != target) UnityEditor.SceneManagement.EditorSceneManager.OpenScene(prev);
return n + " capturas. " + sb.ToString();
