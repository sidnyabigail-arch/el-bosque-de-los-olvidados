// Foto de la cámara de juego a 1920×1080 (como la ventana de juego a pantalla completa) en __OUT__.png. Devuelve dónde cae
// el gato en la imagen (centro a 0,4 m sobre los pies) y cuántos píxeles mide de alto (de los pies a 0,84 m).
var cam = UnityEngine.Camera.main;
const int W = 1920, H = 1080;
var cat = UnityEngine.Object.FindAnyObjectByType<ElBosque.Player.CatMotor>().transform;
var rt = new UnityEngine.RenderTexture(W, H, 24);
var old = cam.targetTexture;
cam.targetTexture = rt;
var c = cam.WorldToScreenPoint(cat.position + UnityEngine.Vector3.up * 0.4f);
var feet = cam.WorldToScreenPoint(cat.position);
var top = cam.WorldToScreenPoint(cat.position + UnityEngine.Vector3.up * 0.84f);
cam.Render();
cam.targetTexture = old;
UnityEngine.RenderTexture.active = rt;
var img = new UnityEngine.Texture2D(W, H, UnityEngine.TextureFormat.RGB24, false);
img.ReadPixels(new UnityEngine.Rect(0, 0, W, H), 0, 0); img.Apply();
UnityEngine.RenderTexture.active = null;
System.IO.File.WriteAllBytes("__OUT__.png", UnityEngine.ImageConversion.EncodeToPNG(img));
rt.Release();
return ((int)c.x) + " " + (H - (int)c.y) + " " + UnityEngine.Mathf.Abs(top.y - feet.y).ToString("0") + " __MODO__";
