// Plantilla de C# de tools/luz/lib.sh (una toma en Play): no se usa sola. lib.sh sustituye las @@MARCAS@@ y la ejecuta en
// el Editor con `unity command script eval --file`, ya en Play.
//
// Deja puesto un gancho en Application.onBeforeRender que hace, fotograma a fotograma y sin esperar al guion, una lista
// de tomas. Cada toma: llevar al gato al punto (CatMotor.Teleport, con la altura ajustada al suelo por un rayo), esperar a
// que la cámara se asiente, poner la fase del día (TimeOfDay.Apply, solo donde hay TimeOfDay), esperar otra vez, medir el
// tiempo de fotograma, las llamadas de dibujo y los triángulos, y guardar lo que enseña la ventana Game
// (ScreenCapture.CaptureScreenshot: con posprocesado, features del renderer e interfaz, a la resolución de la ventana).
// Con un clip, además, una secuencia a paso fijo (Time.captureDeltaTime) de N fotogramas repartidos en S segundos.
//
// Medida: Time.unscaledDeltaTime en cada onBeforeRender. Se descartan los fotogramas que se comen un `script eval` (el
// del guion o el de cualquier otro agente): cada eval compila y carga un ensamblado (AppDomain.AssemblyLoad) y los sondeos
// de lib.sh, además, suben «luzSondeo». Se tira ese fotograma y el siguiente.
//
// Estado en AppDomain: «luzEstado» (texto corto: «i/n etapa», «fin n», «corte i», «error …») y «luzResultados»; los
// resultados (una línea por toma, separada por tabuladores; columnas en lib.sh, COLUMNAS) también van a
// <salida>/resultados.tsv. El gancho se quita solo al acabar, al salir de Play o con un error.
using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Text;
using System.Threading;
using UnityEngine;

if (!Application.isPlaying) return "NO PLAY";
var dominio = AppDomain.CurrentDomain;
var viejo = dominio.GetData("luzTomaCb") as UnityEngine.Events.UnityAction;
if (viejo != null) Application.onBeforeRender -= viejo;
var viejaCarga = dominio.GetData("luzTomaCarga") as AssemblyLoadEventHandler;
if (viejaCarga != null) dominio.AssemblyLoad -= viejaCarga;
Time.captureDeltaTime = 0f;

var inv = CultureInfo.InvariantCulture;
string salida = "@@SALIDA@@";
string[] tomas = "@@TOMAS@@".Split(new[] { ';' }, StringSplitOptions.RemoveEmptyEntries);
float asiento = float.Parse("@@ASIENTO@@", inv), asientoFase = float.Parse("@@ASIENTO_FASE@@", inv);
float limite = float.Parse("@@LIMITE@@", inv);
int muestras = int.Parse("@@MUESTRAS@@", inv);
bool capturar = "@@CAPTURA@@" == "1";
float clipSegundos = float.Parse("@@CLIP_SEG@@", inv);
int clipN = int.Parse("@@CLIP_N@@", inv);
const float clipPaso = 1f / 30f;
Directory.CreateDirectory(salida);

var gato = UnityEngine.Object.FindAnyObjectByType<ElBosque.Player.CatMotor>();
if (gato == null) return "SIN GATO: la escena no tiene CatMotor";
var director = UnityEngine.Object.FindAnyObjectByType<ElBosque.Cameras.CameraDirector>();
var dia = UnityEngine.Object.FindAnyObjectByType<ElBosque.Core.TimeOfDay>();

var resultados = new StringBuilder();
long[] cargas = { 0 };
AssemblyLoadEventHandler alCargar = (s, e) => Interlocked.Increment(ref cargas[0]);
dominio.AssemblyLoad += alCargar;
dominio.SetData("luzTomaCarga", alCargar);
dominio.SetData("luzResultados", "");
dominio.SetData("luzSondeo", 0);

int i = -1, framesEtapa = 0, descartados = 0, manchaHasta = -1, clipK = 1, clipHechos = 0, clipFrame = 0;
long cargasVistas = 0;
int sondeoVisto = 0;
float inicio = Time.realtimeSinceStartup, t0 = 0f;
string etapa = "siguiente", punto = "", fase = "", archivo = "", nota = "", modoPedido = "";
var dts = new List<float>();
var llamadas = new List<int>();
var triangulos = new List<int>();
var pases = new List<int>();
string medida = "-\t-\t-\t0\t0\t-\t-\t-";

string Modo() => director == null ? "-" : director.Target.ToString().ToLowerInvariant();
bool Asentada() => director == null || (!director.IsTransitioning && director.IsCameraSafe);

float Percentil(List<float> v, float p)
{
    if (v.Count == 0) return float.NaN;
    var o = v.OrderBy(x => x).ToList();
    float r = p * (o.Count - 1);
    int a = Mathf.FloorToInt(r), b = Mathf.Min(o.Count - 1, a + 1);
    return Mathf.Lerp(o[a], o[b], r - a);
}
int Mediana(List<int> v) => v.Count == 0 ? -1 : v.OrderBy(x => x).ElementAt(v.Count / 2);

// Altura del suelo: entre los impactos hacia abajo que miran arriba, el más cercano a la altura pedida; con «auto», el
// más alto. No cuenta disparadores ni el propio gato.
float Suelo(float x, float z, string altura)
{
    bool auto = altura == "auto" || altura == "-" || altura == "";
    float pedida = auto ? 0f : float.Parse(altura, inv);
    var desde = new Vector3(x, auto ? 120f : pedida + 1.6f, z);
    var golpes = Physics.RaycastAll(desde, Vector3.down, auto ? 240f : 4f, ~0, QueryTriggerInteraction.Ignore)
        .Where(h => h.normal.y > 0.6f && !h.collider.transform.IsChildOf(gato.transform)).ToList();
    if (golpes.Count == 0) return pedida;
    if (auto) return golpes.Max(h => h.point.y);
    return golpes.OrderBy(h => Mathf.Abs(h.point.y - pedida)).First().point.y;
}

void Termina(string estado)
{
    Time.captureDeltaTime = 0f;
    dominio.AssemblyLoad -= alCargar;
    var cb = dominio.GetData("luzTomaCb") as UnityEngine.Events.UnityAction;
    if (cb != null) Application.onBeforeRender -= cb;
    dominio.SetData("luzTomaCb", null);
    dominio.SetData("luzTomaCarga", null);
    dominio.SetData("luzResultados", resultados.ToString());
    File.WriteAllText(Path.Combine(salida, "resultados.tsv"), resultados.ToString());
    dominio.SetData("luzEstado", estado);
}

UnityEngine.Events.UnityAction gancho = null;
gancho = () =>
{
    try
    {
        if (!Application.isPlaying) { Termina("error: se salió de Play"); return; }
        float ahora = Time.realtimeSinceStartup;
        int f = Time.frameCount;
        // ¿Hubo un eval desde el fotograma anterior? Ese fotograma y el siguiente no cuentan.
        long c = Interlocked.Read(ref cargas[0]);
        int sondeo = dominio.GetData("luzSondeo") is int sv ? sv : 0;
        if (c != cargasVistas || sondeo != sondeoVisto) { manchaHasta = f + 1; cargasVistas = c; sondeoVisto = sondeo; }
        bool manchado = f <= manchaHasta;
        framesEtapa++;

        switch (etapa)
        {
            case "siguiente":
            {
                i++;
                if (i >= tomas.Length) { Termina("fin " + tomas.Length); return; }
                if (i > 0 && ahora - inicio > limite) { Termina("corte " + i); return; }
                // punto|x|z|giro|altura|modo|fase|archivo
                string[] p = tomas[i].Split('|');
                punto = p[0]; modoPedido = p[5]; fase = p[6]; archivo = p[7]; nota = "";
                medida = "-\t-\t-\t0\t0\t-\t-\t-";
                if (p[1] != "-")
                {
                    float x = float.Parse(p[1], inv), z = float.Parse(p[2], inv), giro = float.Parse(p[3], inv);
                    float y = Suelo(x, z, p[4]) + 0.03f;
                    gato.Teleport(new Vector3(x, y, z), Quaternion.Euler(0f, giro, 0f));
                    etapa = "asienta";
                }
                else etapa = "fase";
                t0 = ahora; framesEtapa = 0;
                dominio.SetData("luzEstado", $"{i + 1}/{tomas.Length} {punto} {fase}");
                break;
            }
            case "asienta":
                if ((ahora - t0 >= asiento && Asentada()) || ahora - t0 > asiento + 8f)
                {
                    if (!Asentada()) nota += "cámara sin asentar; ";
                    etapa = "fase"; t0 = ahora; framesEtapa = 0;
                }
                break;
            case "fase":
            {
                ElBosque.Core.TimeOfDay.Phase? quiero = fase == "tarde" ? ElBosque.Core.TimeOfDay.Phase.Evening
                    : fase == "noche" ? ElBosque.Core.TimeOfDay.Phase.Night
                    : fase == "amanecer" ? ElBosque.Core.TimeOfDay.Phase.Dawn : (ElBosque.Core.TimeOfDay.Phase?)null;
                bool espera = false;
                if (quiero.HasValue)
                {
                    if (dia == null) nota += "la escena no tiene fases; ";
                    else if (dia.Current != quiero.Value) { dia.Apply(quiero.Value); espera = true; }
                }
                etapa = espera ? "asientaFase" : (muestras > 0 ? "mide" : "captura");
                t0 = ahora; framesEtapa = 0; dts.Clear(); llamadas.Clear(); triangulos.Clear(); pases.Clear(); descartados = 0;
                break;
            }
            case "asientaFase":
                if (ahora - t0 >= asientoFase)
                {
                    etapa = muestras > 0 ? "mide" : "captura";
                    t0 = ahora; framesEtapa = 0; dts.Clear(); llamadas.Clear(); triangulos.Clear(); pases.Clear(); descartados = 0;
                }
                break;
            case "mide":
                // Los dos primeros, fuera: pueden arrastrar el cambio de etapa.
                if (framesEtapa > 2)
                {
                    if (manchado) descartados++;
                    else
                    {
                        dts.Add(Time.unscaledDeltaTime * 1000f);
                        llamadas.Add(UnityEditor.UnityStats.drawCalls);
                        triangulos.Add(UnityEditor.UnityStats.triangles);
                        pases.Add(UnityEditor.UnityStats.setPassCalls);
                    }
                }
                if (dts.Count >= muestras || framesEtapa > muestras * 4 + 20)
                {
                    if (dts.Count < muestras) nota += $"solo {dts.Count} fotogramas válidos; ";
                    medida = string.Join("\t", new[]
                    {
                        Percentil(dts, 0.5f).ToString("0.00", inv), Percentil(dts, 0.95f).ToString("0.00", inv),
                        (dts.Count > 0 ? dts.Max() : float.NaN).ToString("0.00", inv), dts.Count.ToString(inv), descartados.ToString(inv),
                        Mediana(llamadas).ToString(inv), Mediana(triangulos).ToString(inv), Mediana(pases).ToString(inv),
                    });
                    etapa = capturar ? "captura" : (clipN > 0 ? "clip" : "registra");
                    t0 = ahora; framesEtapa = 0;
                }
                break;
            case "captura":
                if (!capturar) { etapa = clipN > 0 ? "clip" : "registra"; t0 = ahora; framesEtapa = 0; break; }
                if (File.Exists(Path.Combine(salida, archivo + ".png"))) File.Delete(Path.Combine(salida, archivo + ".png"));
                ScreenCapture.CaptureScreenshot(Path.Combine(salida, archivo + ".png"));
                etapa = "esperaArchivo"; t0 = ahora; framesEtapa = 0;
                break;
            case "esperaArchivo":
            {
                var info = new FileInfo(Path.Combine(salida, archivo + ".png"));
                if (info.Exists && info.Length > 0 && framesEtapa > 2) { etapa = clipN > 0 ? "clip" : "registra"; t0 = ahora; framesEtapa = 0; }
                else if (ahora - t0 > 6f) { nota += "la captura no llegó; "; etapa = clipN > 0 ? "clip" : "registra"; t0 = ahora; framesEtapa = 0; }
                break;
            }
            case "clip":
                if (framesEtapa == 1)
                {
                    Time.captureDeltaTime = clipPaso;
                    clipK = Mathf.Max(1, Mathf.RoundToInt(clipSegundos / Mathf.Max(1, clipN - 1) / clipPaso));
                    clipHechos = 0; clipFrame = 0;
                }
                if (clipHechos < clipN)
                {
                    if (clipFrame % clipK == 0)
                    {
                        ScreenCapture.CaptureScreenshot(Path.Combine(salida, $"{archivo}_f{clipHechos:00}.png"));
                        clipHechos++;
                    }
                    clipFrame++;
                    t0 = ahora;
                }
                else
                {
                    Time.captureDeltaTime = 0f;
                    var ultimo = new FileInfo(Path.Combine(salida, $"{archivo}_f{clipN - 1:00}.png"));
                    if ((ultimo.Exists && ultimo.Length > 0) || ahora - t0 > 6f)
                    {
                        nota += $"clip {clipN} fotogramas cada {clipK} pasos de 1/30 s ({clipK * clipPaso * (clipN - 1):0.00} s); ";
                        etapa = "registra";
                    }
                }
                break;
            case "registra":
            {
                Vector3 g = gato.transform.position;
                string modo = Modo();
                if (modoPedido != "-" && modoPedido != "" && modo != modoPedido) nota += $"modo {modo}, se pedía {modoPedido}; ";
                resultados.Append(string.Join("\t", new[]
                {
                    archivo, punto, fase, modo, medida, $"{Screen.width}x{Screen.height}",
                    g.x.ToString("0.00", inv) + "," + g.y.ToString("0.00", inv) + "," + g.z.ToString("0.00", inv),
                    (ahora - inicio).ToString("0.0", inv), nota.Trim().TrimEnd(';'),
                })).Append('\n');
                dominio.SetData("luzResultados", resultados.ToString());
                File.WriteAllText(Path.Combine(salida, "resultados.tsv"), resultados.ToString());
                etapa = "siguiente"; t0 = ahora; framesEtapa = 0;
                break;
            }
        }
    }
    catch (Exception e)
    {
        Termina("error: " + e.GetType().Name + ": " + e.Message.Replace('\n', ' '));
    }
};
Application.onBeforeRender += gancho;
dominio.SetData("luzTomaCb", gancho);
dominio.SetData("luzEstado", $"0/{tomas.Length} empieza");
return $"toma puesta: {tomas.Length} tomas, ventana {Screen.width}x{Screen.height}, fases {(dia != null ? "sí" : "no")}, cámara {Modo()}";
