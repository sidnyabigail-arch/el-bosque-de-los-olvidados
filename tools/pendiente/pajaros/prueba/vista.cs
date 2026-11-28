// Foto de la cámara de juego a 1920×1080 (como la ventana de juego a pantalla completa) en __OUT__.png, sin interfaz. Devuelve
// dónde cae en la imagen cada pájaro en su sitio a menos de 25 m del gato («x,y» por pájaro, separados por «;»; los que la cámara
// no ve no salen) y la cámara (modo y zona). Lo dibuja después marca.sh.
var cam = UnityEngine.Camera.main;
const int W = 1920, H = 1080;
var cat = UnityEngine.Object.FindAnyObjectByType<ElBosque.Player.CatMotor>().transform;
var rt = new UnityEngine.RenderTexture(W, H, 24);
var old = cam.targetTexture;
cam.targetTexture = rt;
var marks = new System.Text.StringBuilder();
int seen = 0, away = 0;
foreach (var b in UnityEngine.Object.FindObjectsByType<ElBosque.Mission.FleeOnApproach>(UnityEngine.FindObjectsInactive.Exclude))
{
    var p = b.transform.position;
    if ((p - cat.position).magnitude > 25f) continue;
    if (b.Away) { away++; continue; }
    var s = cam.WorldToScreenPoint(p + UnityEngine.Vector3.up * 0.12f);
    if (s.z <= 0f || s.x < 0f || s.x > W || s.y < 0f || s.y > H) continue;
    seen++;
    marks.Append((int)s.x).Append(',').Append(H - (int)s.y).Append(';');
}
cam.Render();
cam.targetTexture = old;
UnityEngine.RenderTexture.active = rt;
var img = new UnityEngine.Texture2D(W, H, UnityEngine.TextureFormat.RGB24, false);
img.ReadPixels(new UnityEngine.Rect(0, 0, W, H), 0, 0); img.Apply();
UnityEngine.RenderTexture.active = null;
System.IO.File.WriteAllBytes("__OUT__.png", UnityEngine.ImageConversion.EncodeToPNG(img));
rt.Release();
var d = UnityEngine.Object.FindAnyObjectByType<ElBosque.Cameras.CameraDirector>();
return marks + " " + seen + " a la vista, " + away + " volando · cámara " + d.Target + (d.Zone != null ? " " + d.Zone.name : "") + " a " + (cam.transform.position - cat.position).magnitude.ToString("0.0") + " m del gato";
