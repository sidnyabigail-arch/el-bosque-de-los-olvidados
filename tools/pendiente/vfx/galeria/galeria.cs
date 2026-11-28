// Galería de efectos (se ejecuta con «unity command script eval» desde galeria.sh, fuera de Play, en la escena abierta).
// Por cada clave: monta el efecto suelto (VfxDebug.Preview), lo deja en cada instante con su reloj (SimulateAt, semilla fija) y
// lo fotografía con una cámara temporal copiada de la de juego (misma tubería, posproceso y pose isométrica de CameraRigISO):
// «juego» = la vista de juego a 1920 × 1080 recortada alrededor del efecto (los píxeles que tendrá en pantalla), «cerca» = un
// primer plano ortográfico y «reducido» = la vista de juego con movimiento reducido. Pone una copia del gato y, si hace falta,
// de la Corteza (sin guardarlas) para ver la escala y qué tapa. No guarda nada en la escena y lo borra todo al acabar.
// Sustituciones: __OUT__ __KEYS__ __X__ __Z__ __YAW__ __TIMES__
var outDir = "__OUT__";
var keyNames = "__KEYS__".Split(',');
var times = System.Array.ConvertAll("__TIMES__".Split(','), s => int.Parse(s));
float px = __X__f, pz = __Z__f, yaw = __YAW__f;
var log = new System.Text.StringBuilder();
var made = new System.Collections.Generic.List<UnityEngine.Object>();
var scene = UnityEngine.SceneManagement.SceneManager.GetActiveScene();
bool dirtyBefore = scene.isDirty;
try
{
    // Suelo en el punto pedido.
    UnityEngine.Vector3 ground;
    UnityEngine.RaycastHit hit;
    if (UnityEngine.Physics.Raycast(new UnityEngine.Vector3(px, 60f, pz), UnityEngine.Vector3.down, out hit, 200f, ~0, UnityEngine.QueryTriggerInteraction.Ignore)) ground = hit.point;
    else ground = new UnityEngine.Vector3(px, 0f, pz);
    log.Append("suelo " + ground.ToString("F2") + " (" + (hit.collider != null ? hit.collider.name : "sin colisión") + ")\n");

    // Pose de la cámara de juego.
    var rig = UnityEngine.Object.FindAnyObjectByType<ElBosque.Cameras.CameraRigISO>(UnityEngine.FindObjectsInactive.Include);
    float az = 45f, el = 35f, vis = 9.5f, dist = 40f;
    if (rig != null)
    {
        var so = new UnityEditor.SerializedObject(rig);
        az = so.FindProperty("azimuth").floatValue; el = so.FindProperty("elevation").floatValue;
        vis = so.FindProperty("visibleHeight").floatValue; dist = so.FindProperty("distance").floatValue;
    }
    log.Append("cámara ISO azimut " + az + " elevación " + el + " altura visible " + vis + "\n");
    UnityEngine.Camera src = UnityEngine.Camera.main;
    if (src == null) foreach (var c in UnityEngine.Object.FindObjectsByType<UnityEngine.Camera>(UnityEngine.FindObjectsInactive.Include)) if (src == null || c.depth > src.depth) src = c;
    var camGo = new UnityEngine.GameObject("VfxGaleriaCam") { hideFlags = UnityEngine.HideFlags.HideAndDontSave };
    made.Add(camGo);
    var cam = camGo.AddComponent<UnityEngine.Camera>();
    cam.CopyFrom(src);
    var srcData = src.GetComponent<UnityEngine.Rendering.Universal.UniversalAdditionalCameraData>();
    var dstData = camGo.AddComponent<UnityEngine.Rendering.Universal.UniversalAdditionalCameraData>();
    if (srcData != null) UnityEditor.EditorUtility.CopySerialized(srcData, dstData);
    cam.enabled = false;
    cam.orthographic = true;
    cam.nearClipPlane = 0.3f; cam.farClipPlane = 200f;
    var rot = UnityEngine.Quaternion.Euler(el, az, 0f);
    log.Append("cámara copiada de " + src.name + " · posproceso " + (srcData != null && srcData.renderPostProcessing) + "\n");

    // Atrezo: copias del gato y de la Corteza de la escena (solo lo visible), sin guardar.
    System.Func<UnityEngine.GameObject, UnityEngine.GameObject> copy = original =>
    {
        var g = UnityEngine.Object.Instantiate(original);
        g.hideFlags = UnityEngine.HideFlags.DontSave;
        foreach (var t in g.GetComponentsInChildren<UnityEngine.Transform>(true)) t.gameObject.hideFlags = UnityEngine.HideFlags.DontSave;
        foreach (var b in g.GetComponentsInChildren<UnityEngine.Behaviour>(true)) if (!(b is UnityEngine.Animator)) b.enabled = false;
        foreach (var cc in g.GetComponentsInChildren<UnityEngine.Collider>(true)) cc.enabled = false;
        g.SetActive(true);
        made.Add(g);
        return g;
    };
    UnityEngine.GameObject catProp = null, cortezaProp = null;
    var motor = UnityEngine.Object.FindAnyObjectByType<ElBosque.Player.CatMotor>(UnityEngine.FindObjectsInactive.Include);
    if (motor != null)
    {
        var anim = motor.GetComponentInChildren<UnityEngine.Animator>(true);
        catProp = copy(anim != null && anim.gameObject != motor.gameObject ? anim.gameObject : motor.gameObject);
        log.Append("gato: " + (anim != null ? anim.name : "-") + " humanoide " + (anim != null && anim.isHuman) + "\n");
    }
    var corteza = UnityEngine.Object.FindAnyObjectByType<ElBosque.Combat.Corteza>(UnityEngine.FindObjectsInactive.Include);
    if (corteza != null)
    {
        var body = corteza.transform.Find("Cuerpo");
        cortezaProp = copy(body != null ? body.gameObject : corteza.gameObject);
        log.Append("corteza: " + cortezaProp.name + "\n");
    }
    System.Action<UnityEngine.GameObject, UnityEngine.Vector3, float> place = (g, p, y) =>
    {
        if (g == null) return;
        g.transform.SetParent(null, false);
        g.transform.SetPositionAndRotation(p, UnityEngine.Quaternion.Euler(0f, y, 0f));
        g.SetActive(true);
    };
    System.Action<UnityEngine.GameObject> hide = g => { if (g != null) g.SetActive(false); };

    var fwd = UnityEngine.Quaternion.Euler(0f, yaw, 0f) * UnityEngine.Vector3.forward;
    var rtGame = new UnityEngine.RenderTexture(1920, 1080, 24, UnityEngine.RenderTextureFormat.ARGB32) { antiAliasing = 4 };
    var rtNear = new UnityEngine.RenderTexture(1920, 1080, 24, UnityEngine.RenderTextureFormat.ARGB32) { antiAliasing = 4 };
    made.Add(rtGame); made.Add(rtNear);

    // Saca un recorte de w × h píxeles centrado en el punto del mundo «centre» de una vista ortográfica de altura visible «visible».
    System.Func<UnityEngine.RenderTexture, UnityEngine.Vector3, float, int, int, string, bool> shoot = (rt, centre, visible, w, h, path) =>
    {
        cam.orthographicSize = visible * 0.5f;
        cam.transform.SetPositionAndRotation(centre - rot * UnityEngine.Vector3.forward * dist, rot);
        cam.targetTexture = rt;
        cam.Render();
        cam.targetTexture = null;
        var prev = UnityEngine.RenderTexture.active;
        UnityEngine.RenderTexture.active = rt;
        var img = new UnityEngine.Texture2D(w, h, UnityEngine.TextureFormat.RGB24, false);
        img.ReadPixels(new UnityEngine.Rect((rt.width - w) / 2, (rt.height - h) / 2, w, h), 0, 0);
        img.Apply();
        UnityEngine.RenderTexture.active = prev;
        System.IO.File.WriteAllBytes(path, UnityEngine.ImageConversion.EncodeToPNG(img));
        UnityEngine.Object.DestroyImmediate(img);
        return true;
    };

    foreach (var keyName in keyNames)
    {
        var key = (ElBosque.Vfx.VfxKey)System.Enum.Parse(typeof(ElBosque.Vfx.VfxKey), keyName);
        string dir = System.IO.Path.Combine(outDir, keyName);
        System.IO.Directory.CreateDirectory(dir);
        foreach (var old in System.IO.Directory.GetFiles(dir, "*.png")) System.IO.File.Delete(old);
        // Puesta en escena: dónde va el efecto, quién está y cuánto se ve.
        var right = UnityEngine.Vector3.Cross(UnityEngine.Vector3.up, fwd);
        UnityEngine.Vector3 at = ground, look = ground + UnityEngine.Vector3.up * 0.35f;
        float wM = 3.2f, hM = 2.2f, near = 2.6f;
        var fdir = fwd;   // forward que se le pasa al efecto
        hide(catProp); hide(cortezaProp);
        switch (key)
        {
            case ElBosque.Vfx.VfxKey.GolpeLigero:
            case ElBosque.Vfx.VfxKey.GolpeRemate:
                place(catProp, ground - fwd * 0.75f, yaw); place(cortezaProp, ground + fwd * 0.25f, yaw + 180f);
                at = ground + UnityEngine.Vector3.up * 0.42f; look = at; break;
            case ElBosque.Vfx.VfxKey.EstelaGolpe1:
            case ElBosque.Vfx.VfxKey.EstelaGolpe2:
            case ElBosque.Vfx.VfxKey.EstelaRemate:
                place(catProp, ground, yaw); at = ground + UnityEngine.Vector3.up * 0.36f; look = at + fwd * 0.3f; break;
            case ElBosque.Vfx.VfxKey.PulsoResonancia:
                place(catProp, ground, yaw); at = ground + UnityEngine.Vector3.up * 0.04f; look = ground; wM = 6.4f; hM = 4.4f; near = 5.6f; break;
            case ElBosque.Vfx.VfxKey.PulsoInterrumpe:
                place(cortezaProp, ground, yaw + 180f); place(catProp, ground - fwd * 1.6f, yaw); at = ground + UnityEngine.Vector3.up * 0.75f; look = ground + UnityEngine.Vector3.up * 0.5f; break;
            case ElBosque.Vfx.VfxKey.GatoHerido:
                place(catProp, ground, yaw); place(cortezaProp, ground + fwd * 0.95f, yaw + 180f); at = ground + UnityEngine.Vector3.up * 0.42f; look = at; break;
            case ElBosque.Vfx.VfxKey.Recoger:
                place(catProp, ground - fwd * 0.45f, yaw); at = ground + UnityEngine.Vector3.up * 0.12f; look = at; break;
            case ElBosque.Vfx.VfxKey.CortezaAviso:
            case ElBosque.Vfx.VfxKey.CortezaAvisoBarrido:
            case ElBosque.Vfx.VfxKey.CortezaRaizSale:
                place(cortezaProp, ground, yaw); place(catProp, ground + fwd * 2.3f, yaw + 180f); at = ground + fwd * 0.85f; look = ground + fwd * 0.9f; wM = 4.2f; hM = 2.8f; near = 3.4f;
                if (key == ElBosque.Vfx.VfxKey.CortezaRaizSale) at = ground + fwd * 0.8f;
                if (key == ElBosque.Vfx.VfxKey.CortezaAvisoBarrido) { place(catProp, ground + fwd * 1.2f, yaw + 180f); at = ground; look = ground; wM = 4.4f; hM = 3.2f; near = 3.8f; }
                break;
            case ElBosque.Vfx.VfxKey.CortezaAstillas:
                place(cortezaProp, ground, yaw + 180f); place(catProp, ground - fwd * 0.95f, yaw); at = ground + UnityEngine.Vector3.up * 0.55f; look = at; break;
            case ElBosque.Vfx.VfxKey.CortezaDerrota:
                place(cortezaProp, ground, yaw + 180f); place(catProp, ground - fwd * 1.5f, yaw); at = ground + UnityEngine.Vector3.up * 0.6f; fdir = -fwd; look = ground + UnityEngine.Vector3.up * 0.5f; wM = 3.6f; hM = 2.6f; break;
            case ElBosque.Vfx.VfxKey.PolvoPaso:
            case ElBosque.Vfx.VfxKey.PolvoCarrera:
                place(catProp, ground + fwd * 0.4f, yaw); at = ground + UnityEngine.Vector3.up * 0.02f; look = ground + UnityEngine.Vector3.up * 0.2f; break;
            case ElBosque.Vfx.VfxKey.PolvoEsquiva:
                place(catProp, ground + fwd * 1.1f, yaw); at = ground + UnityEngine.Vector3.up * 0.02f; look = ground + fwd * 0.4f + UnityEngine.Vector3.up * 0.2f; break;
            default: // polvo
                place(catProp, ground, yaw); at = ground + UnityEngine.Vector3.up * 0.02f; look = ground + UnityEngine.Vector3.up * 0.2f; break;
        }
        int gw = UnityEngine.Mathf.RoundToInt(wM * 1080f / vis), gh = UnityEngine.Mathf.RoundToInt(hM * 1080f / vis);
        int nw = UnityEngine.Mathf.RoundToInt(wM * 0.62f * 1080f / near), nh = UnityEngine.Mathf.RoundToInt(hM * 0.62f * 1080f / near);
        nw = UnityEngine.Mathf.Min(nw, 1900); nh = UnityEngine.Mathf.Min(nh, 1060);

        var inst = ElBosque.Vfx.VfxDebug.Preview(key);
        var timing = ElBosque.Vfx.VfxDebug.Timing(inst);
        var data = new System.Text.StringBuilder();
        data.Append("clave " + keyName + " capas " + inst.LayerCount + " duración " + timing.x.ToString("0.00") + " s pico " + timing.y.ToString("0.000") + " s\n");
        for (int li = 0; li < inst.LayerCount; li++) data.Append("  capa " + inst.Layer(li).name + (inst.IsInformative(li) ? " (informa)" : " (adorna)") + " máx " + inst.Layer(li).main.maxParticles + "\n");
        // Instantes propios de los efectos largos o con su momento fuerte tarde (aviso: el golpe a 0,8 / 0,9 s).
        int[] keyTimes = times;
        if (key == ElBosque.Vfx.VfxKey.CortezaDerrota) keyTimes = new[] { 0, 300, 700, 1000, 1400, 2100, 4400 };
        else if (key == ElBosque.Vfx.VfxKey.CortezaAviso) keyTimes = new[] { 0, 200, 450, 650, 780, 800, 850 };
        else if (key == ElBosque.Vfx.VfxKey.CortezaAvisoBarrido) keyTimes = new[] { 0, 250, 500, 700, 880, 900, 950 };
        else if (key == ElBosque.Vfx.VfxKey.PulsoInterrumpe) keyTimes = new[] { 0, 60, 110, 150, 300, 500, 850 };
        foreach (int ms in keyTimes)
        {
            float t = ms / 1000f + 0.001f;   // con 0 todavía no ha salido nada
            inst.SimulateAt(t, at, fdir, 1f, false, 12345u, rot * UnityEngine.Vector3.forward);
            int count = 0, layers = 0;
            for (int li = 0; li < inst.LayerCount; li++) { int n = inst.Layer(li).particleCount; count += n; if (n > 0) layers++; }
            shoot(rtGame, look, vis, gw, gh, System.IO.Path.Combine(dir, "juego_" + ms.ToString("0000") + ".png"));
            shoot(rtNear, look, near, nw, nh, System.IO.Path.Combine(dir, "cerca_" + ms.ToString("0000") + ".png"));
            inst.SimulateAt(t, at, fdir, 1f, true, 12345u, rot * UnityEngine.Vector3.forward);
            int countR = 0;
            for (int li = 0; li < inst.LayerCount; li++) countR += inst.Layer(li).particleCount;
            shoot(rtGame, look, vis, gw, gh, System.IO.Path.Combine(dir, "reducido_" + ms.ToString("0000") + ".png"));
            data.Append(ms + " ms: " + count + " partículas en " + layers + " capas · reducido " + countR + "\n");
        }
        System.IO.File.WriteAllText(System.IO.Path.Combine(dir, "datos.txt"), data.ToString());
        UnityEngine.Object.DestroyImmediate(ElBosque.Vfx.VfxDebug.RootOf(inst));
        log.Append(keyName + " ok\n");
    }
    var atlas = ElBosque.Vfx.VfxDebug.Atlas;
    var readable = new UnityEngine.Texture2D(atlas.width, atlas.height, UnityEngine.TextureFormat.RGBA32, false, true);
    readable.SetPixels32(atlas.GetPixels32(0)); readable.Apply();
    System.IO.File.WriteAllBytes(System.IO.Path.Combine(outDir, "atlas.png"), UnityEngine.ImageConversion.EncodeToPNG(readable));
    UnityEngine.Object.DestroyImmediate(readable);
}
catch (System.Exception e) { log.Append("ERROR " + e.GetType().Name + ": " + e.Message + " " + e.StackTrace.Split('\n')[0] + "\n"); }
finally
{
    foreach (var o in made) if (o != null) { if (o is UnityEngine.RenderTexture r) r.Release(); UnityEngine.Object.DestroyImmediate(o); }
}
log.Append("escena " + scene.path + (scene.isDirty ? " SUCIA" : " limpia") + " (antes " + (dirtyBefore ? "sucia" : "limpia") + ")");
System.IO.File.WriteAllText(System.IO.Path.Combine(outDir, "registro.txt"), log.ToString());
return log.ToString().Replace("\n", " | ");
