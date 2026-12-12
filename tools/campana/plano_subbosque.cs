// C11 · Abrir Inicio en Play sin pausar, con turno de Unity reservado y Game View a 1920×1080.
// Desde la raíz: unity command script eval --project-path "$(realpath ElBosque)" --caller plugin --skill unity-cli --file tools/campana/plano_subbosque.cs
// Se copian tres guardados históricos en una carpeta privada. Cada croquis se abre y se cierra con mando.
// La CLI devuelve la carpeta de inicial.png, orden.png, registro.png y recorrido.txt. Esperar FIN o FALLO y salir de Play.
using System;
using System.IO;
using System.Linq;
using System.Collections;
using System.Collections.Generic;
using System.Reflection;
using ElBosque.Core;
using ElBosque.Player;
using ElBosque.Cameras;
using UnityEditor;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.InputSystem.LowLevel;
using UnityEngine.SceneManagement;
using ElBosque.Interaction;
using ElBosque.UI;
using ElBosque.Regions.Archive;
using UnityEngine.UIElements;
using Q = ElBosque.Regions.Archive.ArchiveExpedition;

if (!EditorApplication.isPlaying || EditorApplication.isPaused || SceneManager.GetActiveScene().name != "Inicio")
    throw new InvalidOperationException("Arrancar en Inicio, en Play sin pausar.");
string repo = Path.GetFullPath(Path.Combine(Application.dataPath, "../.."));
string expedition = Path.Combine(repo, "Art/Subbosque/expedicion/revision-2026-12-11");
string[] names = { "inicial", "orden", "registro" };
string[] sources = {
    Path.Combine(repo, "Art/Subbosque/expedicion/revision-2026-12-12/tablero-orientacion/prueba-final/guardado.json"),
    Path.Combine(expedition, "taller-pozo-003230/taller/calle-taller.json"),
    Path.Combine(expedition, "del-pozo-al-taller/calle-tras-el-taller.json")
};
var flags = BindingFlags.NonPublic | BindingFlags.Instance;
var fileName = typeof(SaveSystem).GetField("fileName", flags);
var standalone = typeof(SaveSystem).GetField("standaloneFile", flags);
var db = AssetDatabase.LoadAssetAtPath<GameDatabase>("Assets/_Project/Data/GameDatabase.asset");
if (!db || fileName == null || standalone == null || !sources.All(File.Exists))
    throw new InvalidOperationException("Faltan las semillas históricas, la base de datos o los campos de ranura.");
string dir = Directory.CreateDirectory(Path.Combine(Path.GetTempPath(),
    "bosque-plano-subbosque-" + Guid.NewGuid().ToString("N"))).FullName;
for (int i = 0; i < sources.Length; i++)
    File.Copy(sources[i], Path.Combine(dir, "entrada-" + names[i] + ".json"));
int branch = 0;
int findings = 0;
string Seed() => Path.Combine(dir, "entrada-" + names[branch] + ".json");
string Slot() => Path.Combine(dir, "ranura-" + names[branch] + ".json");
string log = Path.Combine(dir, "recorrido.txt");
var originalSettings = InputSystem.settings;
var testSettings = UnityEngine.Object.Instantiate(originalSettings);
testSettings.hideFlags = HideFlags.HideAndDontSave;
testSettings.editorInputBehaviorInPlayMode = InputSettings.EditorInputBehaviorInPlayMode.AllDeviceInputAlwaysGoesToGameView;
Gamepad pad = null;
var muted = new List<InputDevice>();
UnityEngine.Events.UnityAction<Scene, LoadSceneMode> onLoad = null;
Action<PlayModeStateChange> onExit = null;
void Finish()
{
    SceneManager.sceneLoaded -= onLoad;
    EditorApplication.playModeStateChanged -= onExit;
    if (pad != null && pad.added) InputSystem.RemoveDevice(pad);
    foreach (var d in muted) if (d.added) InputSystem.EnableDevice(d);
    InputSystem.settings = originalSettings;
    UnityEngine.Object.Destroy(testSettings);
}
void Record(string line) => File.AppendAllText(log, names[branch] + " · " + line + "\n");
void Check(bool ok, string msg)
{
    if (!ok) throw new InvalidOperationException(msg);
    Record("OK · " + msg);
}
IEnumerator WaitUntilTrue(Func<bool> predicate, float seconds, string label)
{
    float end = Time.realtimeSinceStartup + seconds;
    while (!predicate() && Time.realtimeSinceStartup < end) yield return null;
    Check(predicate(), label);
}
IEnumerator Input(GamepadState state, int frames = 3)
{
    InputSystem.QueueStateEvent(pad,state);
    for (int i = 0; i < frames; i++) yield return null;
    InputSystem.QueueStateEvent(pad,new GamepadState());
    yield return null;
    yield return null;
}
void Inspect(bool ok,string message)
{
    Record((ok ? "OK" : "HALLAZGO") + " · " + message);
    if (!ok) findings++;
}
IEnumerator Sequence(SaveSystem save)
{
    yield return null;
    yield return null;
    var cat = UnityEngine.Object.FindAnyObjectByType<CatMotor>();
    var reader = cat.GetComponent<PlayerInputReader>();
    var interactor = cat.GetComponent<Interactor>();
    var dirCam = Camera.main.GetComponent<CameraDirector>();
    bool known = branch == 2;
    if (branch == 0) Check(save.FilePath == Slot() && !Q.Has(Q.ShortcutOpen), "Guardado inicial del tablero");
    else
        Check(save.FilePath == Slot() && Q.Has(Q.Started) && Q.Has(Q.ShortcutOpen) && Q.Has(Q.ToMarket)
        && Q.Has(Q.ToTerrace) && Q.Has(Q.Rescued) && Q.Has(Q.Photo) && Q.Has(Q.Order)
        && Q.Has(Q.Nara) == known, "Restaurados los hitos reales y las dos direcciones del atajo");
    yield return WaitUntilTrue(() => reader.IsGameplay && !cat.IsLocked && dirCam.CanInspect, 12, "Exploración");
    var board = UnityEngine.Object.FindObjectsByType<ArchiveStation>().Single(s => s.PersistentId == ArchiveStation.BoardId);
    var spot = new Vector3(-8.17f,.025f,-13.96f);
    var aim = Vector3.ProjectOnPlane(board.InteractionPoint - spot, Vector3.up);
    Check(cat.IsSpaceFree(spot), "La posición de consulta está libre");
    cat.Teleport(spot,Quaternion.LookRotation(aim));
    yield return WaitUntilTrue(() => object.ReferenceEquals(interactor.Current,board), 5, "El mando apunta al tablero");
    yield return Input(new GamepadState().WithButton(GamepadButton.South));
    var hud = UnityEngine.Object.FindAnyObjectByType<HudView>();
    yield return WaitUntilTrue(() => SubbosquePlanoVista.Abierta && hud.Root.Q<SubbosquePlanoDibujo>()?.Query<Label>().ToList().Any(l=>l.text=="Mercado") == true, 7, "A abre el croquis");
    yield return null;
    var draw = hud.Root.Q<SubbosquePlanoDibujo>();
    var region = draw.contentRect;
    var sectors = SubbosquePlano.Sectores.Where(s=>s.Visible).ToList();
    var paths = SubbosquePlano.Caminos.Where(c=>c.Visible).ToList();
    var labels = draw.Query<Label>().ToList();
    string capture = Path.Combine(dir, names[branch]+".png");
    ScreenCapture.CaptureScreenshot(capture);
    yield return WaitUntilTrue(()=>File.Exists(capture) && new FileInfo(capture).Length>1024,12,"Captura del croquis");
    Inspect(sectors.Count == (known ? 9 : branch == 0 ? 2 : 8) && sectors.All(s=>labels.Count(l=>l.text==s.Nombre)==1)
        && labels.Any(l=>l.text=="Lector")==known && labels.Any(l=>l.text=="Casa de la foto")==(branch>0),
        "Los rótulos del croquis coinciden con los sectores de esta partida");
    Inspect(paths.Count(c=>c.Desde==SubbosquePlano.Lector || c.Hasta==SubbosquePlano.Lector)==(known?2:0)
        && paths.Any(c=>c.Tipo==SubbosquePlano.Tipo.Atajo)==(branch>0) && hud.Root.Q("subbosque-plano").Query<Label>().ToList().Any(l=>l.text=="Atajo comprobado")== (branch>0),
        "Escaleras del lector en su momento y leyenda de atajo comprobado");
    var project=typeof(SubbosquePlanoDibujo).GetMethod("Punto", flags);
    if(project==null) throw new MissingMethodException("SubbosquePlanoDibujo.Punto");
    Vector2 Project(SubbosquePlano.Sector s) => (Vector2)project.Invoke(draw,new object[]{s.Posicion,region});
    var scaleMethod=typeof(SubbosquePlanoDibujo).GetMethod("EscalaSimbolo",flags);
    var sectorViews=(IList)typeof(SubbosquePlanoDibujo).GetField("sectores",flags).GetValue(draw);
    float Scale(SubbosquePlano.Sector s)
    {
        if(scaleMethod==null) return 1f;
        var view=sectorViews.Cast<object>().Single(v=>object.ReferenceEquals(v.GetType().GetField("Sector").GetValue(v),s));
        return (float)scaleMethod.Invoke(draw,new object[]{view,region});
    }
    var art = draw.Q<Image>("vineta-mercado");
    Check(art != null && art.image is Texture2D && art.image == Resources.Load<Texture2D>("PlanoMercadoVineta"),
        "Viñeta presente y vinculada a Resources/PlanoMercadoVineta");
    Rect world = art.worldBound;
    var rect = Rect.MinMaxRect(draw.WorldToLocal(world.min).x,draw.WorldToLocal(world.min).y,
        draw.WorldToLocal(world.max).x,draw.WorldToLocal(world.max).y);
    float opacity = 1f;
    for (VisualElement e = art; e != null; e = e.parent)
    {
        Check(e.visible && e.resolvedStyle.display != DisplayStyle.None, "Visible "+e.name);
        opacity *= e.resolvedStyle.opacity;
    }
    opacity *= art.tintColor.a;
    Inspect(rect.width >= 155.5f && rect.height >= 103.5f && Mathf.Abs(rect.width/rect.height-1.5f)<.02f
        && region.Contains(rect.min) && region.Contains(rect.max) && opacity>=.5f,
        "Viñeta "+rect+"; alfa efectivo "+opacity.ToString("F2"));
    var previous = RenderTexture.active;
    var sample = RenderTexture.GetTemporary(48,32,0,RenderTextureFormat.ARGB32);
    var pixels = new Texture2D(48,32,TextureFormat.RGBA32,false);
    try
    {
        Graphics.Blit(art.image,sample);
        RenderTexture.active = sample;
        pixels.ReadPixels(new Rect(0,0,48,32),0,0);
        var colors=pixels.GetPixels32();
        int visiblePixels=colors.Count(c=>c.a*opacity>32);
        int clearPixels=colors.Count(c=>c.a<32);
        Inspect(visiblePixels>=16 && clearPixels>=16,"Muestra 48×32: "+visiblePixels+" píxeles visibles y "+clearPixels+" de fondo transparente");
    }
    finally
    {
        RenderTexture.active=previous;
        RenderTexture.ReleaseTemporary(sample);
        UnityEngine.Object.Destroy(pixels);
    }
    var card=hud.Root.Q("subbosque-plano-tarjeta");
    Inspect(card.Query<Label>().ToList().All(l=>!l.worldBound.Overlaps(world))
        && !card.Q("subbosque-plano-leyenda").worldBound.Overlaps(world),
        "Viñeta separada de rótulos y leyenda");
    float margenIzq=region.xMax;
    foreach(var sector in sectors)
        margenIzq=Mathf.Min(margenIzq,Project(sector).x-(sector.Id==SubbosquePlano.Mercado?38:28)*Scale(sector));
    foreach(var path in paths)
    {
        // Extremos y recodos delimitan cada tramo recto. 18 unidades cubren flechas, ondulación y traviesas.
        margenIzq=Mathf.Min(margenIzq, Project(SubbosquePlano.Buscar(path.Desde)).x-18,
            Project(SubbosquePlano.Buscar(path.Hasta)).x-18);
        if(path.Codos!=null) foreach(var point in path.Codos)
            margenIzq=Mathf.Min(margenIzq,((Vector2)project.Invoke(draw,new object[]{point,region})).x-18);
    }
    Inspect(margenIzq>rect.xMax,"Separación horizontal hasta la tinta de vías y símbolos ≥ "+(margenIzq-rect.xMax).ToString("F1"));
    // Extremos de tinta reales del dibujo, antes de los 1,5 px del borde.
    Vector2[] Stroke(SubbosquePlano.Simbolo symbol)
    {
        switch(symbol)
        {
            case SubbosquePlano.Simbolo.Casa: return new[]{new Vector2(-18,-15),new Vector2(18,-15),new Vector2(18,17),new Vector2(-18,17),new Vector2(0,-21)};
            case SubbosquePlano.Simbolo.Calle:return new[]{new Vector2(-22,-9),new Vector2(22,-9),new Vector2(22,9),new Vector2(-22,9)};
            case SubbosquePlano.Simbolo.Refugio:return new[]{new Vector2(-22,0),new Vector2(0,-20),new Vector2(22,0),new Vector2(-15,18),new Vector2(15,18)};
            case SubbosquePlano.Simbolo.Lector:return new[]{new Vector2(-22,-12),new Vector2(22,-12),new Vector2(22,8),new Vector2(-22,8),new Vector2(0,20)};
            case SubbosquePlano.Simbolo.Taller:return new[]{new Vector2(0,-22),new Vector2(21,16),new Vector2(-21,16),new Vector2(0,24)};
            case SubbosquePlano.Simbolo.Mercado:return new[]{new Vector2(0,-26),new Vector2(17,0),new Vector2(0,21),new Vector2(-17,0)};
            default:return new[]{Vector2.up*19,Vector2.down*19,Vector2.right*19,Vector2.left*19};
        }
    }
    var namesOnMap=labels.Where(l=>sectors.Any(s=>s.Nombre==l.text)).ToList();
    Record("Área real del mapa en unidades de panel "+region.size+"; salida "+Screen.width+"×"+Screen.height);
    for(int i=0;i<sectors.Count;i++)
    {
        var s=sectors[i];
        var centre=Project(s);
        float scale=Scale(s);
        float halfStroke=1.5f*Mathf.Max(.8f,scale);
        var vertices=Stroke(s.Simbolo).Select(v=>centre+v*scale).ToList();
        foreach(var other in sectors.Skip(i+1))
        {
            float nearest=vertices.Min(v=>Vector2.Distance(v,Project(other)))-halfStroke;
            if(s.Id==SubbosquePlano.Mercado)
                nearest=Mathf.Min(nearest,Vector2.Distance(centre,Project(other))-33f*scale-1.5f);
            float gap=nearest-(other.Id==SubbosquePlano.Mercado?38f:28f)*Scale(other);
            bool Par(string a, string b) => (s.Id == a && other.Id == b) || (s.Id == b && other.Id == a);
            bool anterior = Par(SubbosquePlano.Pozo, SubbosquePlano.Mercado)
                || Par(SubbosquePlano.CalleOeste, SubbosquePlano.CasaFoto)
                || Par(SubbosquePlano.CalleOeste, SubbosquePlano.Archivo)
                || Par(SubbosquePlano.Archivo, SubbosquePlano.Taller);
            if (gap < 6f || anterior || Par(SubbosquePlano.CasaFoto, SubbosquePlano.Lector))
                Inspect(gap>=0,s.Nombre+" / "+other.Nombre+" · margen entre tinta y fondo posterior "+gap.ToString("F1")+" unidades");
        }
        foreach(var l in namesOnMap)
            if(vertices.Any(v=>l.worldBound.Contains(draw.LocalToWorld(v)))) Inspect(false,"El rótulo "+l.text+" cubre tinta del símbolo "+s.Nombre);
    }
    foreach(var l in namesOnMap)
        foreach(var k in namesOnMap.SkipWhile(k=>k!=l).Skip(1))
            if(l.worldBound.Overlaps(k.worldBound)) Inspect(false,"Solape de rótulos "+l.text+" y "+k.text);
    yield return Input(new GamepadState().WithButton(GamepadButton.East));
    yield return WaitUntilTrue(()=>!SubbosquePlanoVista.Abierta && reader.IsGameplay && !cat.IsLocked,5,"B devuelve el control");
    if (branch+1 < names.Length)
    {
        branch++;
        Check(SaveSystem.LoadFile(Seed(),"Subbosque",db),"Carga de la siguiente partida histórica");
    }
    else
    {
        Record("FIN · hallazgos="+findings);
        Finish();
    }
}
IEnumerator Guard(IEnumerator operation)
{
    var stack = new Stack<IEnumerator>();
    stack.Push(operation);
    while (stack.Count > 0)
    {
        object current = null;
        bool more = false;
        try
        {
            more = stack.Peek().MoveNext();
            if (more) current = stack.Peek().Current;
        }
        catch (Exception e)
        {
            Record("FALLO · " + e);
            Finish();
            yield break;
        }
        if (!more) { stack.Pop(); continue; }
        if (current is IEnumerator nested) stack.Push(nested);
        else yield return current;
    }
}
onExit = state => { if (state == PlayModeStateChange.ExitingPlayMode) { Record("FALLO · Play interrumpido"); Finish(); } };
onLoad = (scene, mode) =>
{
    var saves = UnityEngine.Object.FindObjectsByType<SaveSystem>(FindObjectsInactive.Include);
    foreach (var s in saves) { fileName.SetValue(s,Slot()); standalone.SetValue(s,Slot()); }
    if (scene.name != "Subbosque" || saves.Length != 1 || saves[0].FilePath != Slot())
    {
        Record("FALLO · Escena o ranura inesperada");
        EditorApplication.isPlaying = false;
        return;
    }
    saves[0].StartCoroutine(Guard(Sequence(saves[0])));
};
try
{
    InputSystem.settings = testSettings;
    foreach (var d in InputSystem.devices.ToArray())
        if (d.enabled) { muted.Add(d); InputSystem.DisableDevice(d); }
    pad = InputSystem.AddDevice<Gamepad>("Plano avanzado");
    SceneManager.sceneLoaded += onLoad;
    EditorApplication.playModeStateChanged += onExit;
    if (!SaveSystem.LoadFile(Seed(), "Subbosque", db)) throw new InvalidOperationException("No pudo cargarse la semilla");
}
catch { Finish(); throw; }
return dir;
