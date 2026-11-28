// Ráfaga de efectos en Play (la lanza prueba/rafaga.sh con el turno de Unity). En cada fotograma (Application.onBeforeRender):
//  1. base: 20 fotogramas sin efectos, llamadas de dibujo y lotes de la escena;
//  2. calienta: dispara cada clave tantas veces como su tope (las reservas crecen aquí, como en la primera pelea) y espera;
//  3. por clave: 20 disparos seguidos, uno por fotograma, delante del gato; mide la memoria que reservan Vfx.Play y el
//     LateUpdate de la biblioteca (GC.GetAllocatedBytesForCurrentThread antes y después), partículas vivas, efectos vivos,
//     llamadas de dibujo, lotes y SetPass de la vista Game (UnityEditor.UnityStats, el último fotograma dibujado; el contador
//     «Draw Calls Count» de ProfilerRecorder da 0 en el Editor); luego espera a que no quede nada vivo;
//  4. todas a la vez: una de cada clave en el mismo fotograma (el peor caso), con y sin movimiento reducido;
//  5. Attach: polvo de carrera pegado al gato 1 s, Stop, y comprobación de que el asa caduca.
// Resultado en AppDomain «vfxRafaga» (estado) y en __OUT__ (tabla). No toca el juego salvo los efectos.
var outPath = "__OUT__";
var old = System.AppDomain.CurrentDomain.GetData("vfxRafagaCb") as UnityEngine.Events.UnityAction;
if (old != null) UnityEngine.Application.onBeforeRender -= old;
var keys = (ElBosque.Vfx.VfxKey[])System.Enum.GetValues(typeof(ElBosque.Vfx.VfxKey));
var rtType = typeof(ElBosque.Vfx.VfxRuntime);
var drawRec = Unity.Profiling.ProfilerRecorder.StartNew(Unity.Profiling.ProfilerCategory.Render, "Draw Calls Count");
var batchRec = Unity.Profiling.ProfilerRecorder.StartNew(Unity.Profiling.ProfilerCategory.Render, "Batches Count");
var gcRec = Unity.Profiling.ProfilerRecorder.StartNew(Unity.Profiling.ProfilerCategory.Memory, "GC Allocated In Frame");
var sb = new System.Text.StringBuilder();
var cat = UnityEngine.Object.FindAnyObjectByType<ElBosque.Player.CatMotor>();
var cam = UnityEngine.Camera.main;
UnityEngine.Vector3 basePos = cat != null ? cat.transform.position : UnityEngine.Vector3.zero;
UnityEngine.Vector3 right = cam != null ? UnityEngine.Vector3.ProjectOnPlane(cam.transform.right, UnityEngine.Vector3.up).normalized : UnityEngine.Vector3.right;
UnityEngine.Vector3 at = basePos + right * 0.9f;
string phase = "base"; int frame = 0, keyIndex = 0, shot = 0; float waitUntil = 0f, phaseStart = 0f;
long baseDraw = 0, baseBatch = 0, baseSet = 0; int baseN = 0;
long maxDraw = 0, maxBatch = 0, maxSet = 0, maxLive = 0, maxActive = 0, playBytes = 0, lateBytes = 0, frameGcMax = 0;
System.Action lateUpdate = null;
ElBosque.Vfx.VfxHandle handle = default;
System.Action<string> note = line => { sb.AppendLine(line); System.AppDomain.CurrentDomain.SetData("vfxRafaga", phase + " · " + line); };
System.Func<ElBosque.Vfx.VfxKey, UnityEngine.Vector3> place = k =>
{
    switch (k)
    {
        case ElBosque.Vfx.VfxKey.PolvoPaso: case ElBosque.Vfx.VfxKey.PolvoCarrera: case ElBosque.Vfx.VfxKey.PolvoFrenada:
        case ElBosque.Vfx.VfxKey.PolvoEsquiva: case ElBosque.Vfx.VfxKey.PolvoAterrizaje: case ElBosque.Vfx.VfxKey.PulsoResonancia:
        case ElBosque.Vfx.VfxKey.Recoger: case ElBosque.Vfx.VfxKey.CortezaAviso: case ElBosque.Vfx.VfxKey.CortezaAvisoBarrido:
        case ElBosque.Vfx.VfxKey.CortezaRaizSale: case ElBosque.Vfx.VfxKey.CortezaDerrota:
            return at;
        default:
            return at + UnityEngine.Vector3.up * 0.42f;
    }
};
System.Action resetMax = () => { maxDraw = 0; maxBatch = 0; maxSet = 0; maxLive = 0; maxActive = 0; playBytes = 0; lateBytes = 0; frameGcMax = 0; };
System.Action sample = () =>
{
    maxDraw = System.Math.Max(maxDraw, UnityEditor.UnityStats.drawCalls); maxBatch = System.Math.Max(maxBatch, UnityEditor.UnityStats.dynamicBatches); maxSet = System.Math.Max(maxSet, UnityEditor.UnityStats.setPassCalls);
    maxLive = System.Math.Max(maxLive, ElBosque.Vfx.VfxDebug.LiveParticles); maxActive = System.Math.Max(maxActive, ElBosque.Vfx.VfxDebug.ActiveEffects);
    frameGcMax = System.Math.Max(frameGcMax, gcRec.LastValue);
};
UnityEngine.Events.UnityAction cb = null;
cb = () =>
{
    if (!UnityEngine.Application.isPlaying) { UnityEngine.Application.onBeforeRender -= cb; return; }
    try
    {
        var rt = ElBosque.Vfx.VfxRuntime.Current;
        if (rt != null && lateUpdate == null)
            lateUpdate = (System.Action)System.Delegate.CreateDelegate(typeof(System.Action), rt, rtType.GetMethod("LateUpdate", System.Reflection.BindingFlags.Instance | System.Reflection.BindingFlags.NonPublic));
        float now = UnityEngine.Time.time;
        frame++;
        switch (phase)
        {
            case "base":
                if (frame > 5) { baseDraw += UnityEditor.UnityStats.drawCalls; baseBatch += UnityEditor.UnityStats.dynamicBatches; baseSet += UnityEditor.UnityStats.setPassCalls; baseN++; }
                if (baseN >= 20)
                {
                    note("base: " + (baseDraw / baseN) + " llamadas de dibujo, " + (baseBatch / baseN) + " lotes dinámicos, " + (baseSet / baseN) + " SetPass por fotograma (media de 20, sin efectos; vista Game)");
                    foreach (var k in keys) for (int i = 0; i < ElBosque.Vfx.VfxLibrary.PoolCap(k); i++) ElBosque.Vfx.Vfx.Play(k, place(k), right, 1f);
                    note("calienta: reservas montadas " + ElBosque.Vfx.VfxDebug.PooledEffects + " efectos");
                    phase = "espera"; waitUntil = now + 6.5f;
                }
                break;
            case "espera":
                if (now >= waitUntil || ElBosque.Vfx.VfxDebug.ActiveEffects == 0)
                {
                    note("tras calentar: vivos " + ElBosque.Vfx.VfxDebug.ActiveEffects + ", partículas " + ElBosque.Vfx.VfxDebug.LiveParticles + ", en reservas " + ElBosque.Vfx.VfxDebug.PooledEffects);
                    note("clave | partículas máx | efectos máx | llamadas máx (base " + (baseDraw / baseN) + ") | lotes dinámicos máx (base " + (baseBatch / baseN) + ") | SetPass máx (base " + (baseSet / baseN) + ") | bytes en 20 Play | bytes en LateUpdate | GC del fotograma máx | al acabar");
                    phase = "rafaga"; keyIndex = 0; shot = 0; resetMax();
                }
                break;
            case "rafaga":
            {
                var k = keys[keyIndex];
                sample();
                if (shot < 20)
                {
                    long b0 = System.GC.GetAllocatedBytesForCurrentThread();
                    ElBosque.Vfx.Vfx.Play(k, place(k) + right * (0.05f * shot), right, 1f);
                    long b1 = System.GC.GetAllocatedBytesForCurrentThread();
                    if (lateUpdate != null) lateUpdate();
                    long b2 = System.GC.GetAllocatedBytesForCurrentThread();
                    playBytes += b1 - b0; lateBytes += b2 - b1;
                    shot++;
                    if (shot == 20) { phaseStart = now; }
                }
                else if (ElBosque.Vfx.VfxDebug.ActiveEffects == 0 || now - phaseStart > 7f)
                {
                    note(k + " | " + maxLive + " | " + maxActive + " | " + maxDraw + " | " + maxBatch + " | " + maxSet + " | " + playBytes + " | " + lateBytes + " | " + frameGcMax
                        + " | vivos " + ElBosque.Vfx.VfxDebug.ActiveEffects + ", partículas " + ElBosque.Vfx.VfxDebug.LiveParticles + " (" + (now - phaseStart).ToString("0.00") + " s)");
                    keyIndex++; shot = 0; resetMax();
                    if (keyIndex >= keys.Length) { phase = "todas"; shot = 0; }
                }
                break;
            }
            case "todas":
            case "todas reducido":
            {
                sample();
                if (shot == 0)
                {
                    ElBosque.Vfx.Vfx.ReducedMotion = phase == "todas reducido";
                    int i = 0;
                    foreach (var k in keys) { ElBosque.Vfx.Vfx.Play(k, place(k) + right * (0.25f * (i % 5)) + UnityEngine.Vector3.forward * (0.3f * (i / 5)), right, 1f); i++; }
                    phaseStart = now; shot = 1;
                }
                else if (ElBosque.Vfx.VfxDebug.ActiveEffects == 0 || now - phaseStart > 7f)
                {
                    note(phase + ": una de cada clave a la vez → partículas máx " + maxLive + ", efectos máx " + maxActive + ", llamadas máx " + maxDraw + " (base " + (baseDraw / baseN) + "), lotes dinámicos máx " + maxBatch + " (base " + (baseBatch / baseN) + "), SetPass máx " + maxSet + "; al acabar vivos " + ElBosque.Vfx.VfxDebug.ActiveEffects);
                    resetMax(); shot = 0;
                    if (phase == "todas") phase = "todas reducido";
                    else { ElBosque.Vfx.Vfx.ReducedMotion = false; phase = "saturado"; }
                }
                break;
            }
            case "saturado":
                // Todas las reservas llenas en el mismo fotograma (cada clave tantas veces como su tope): el peor caso posible.
                sample();
                if (shot == 0)
                {
                    int i = 0;
                    foreach (var k in keys) for (int c = 0; c < ElBosque.Vfx.VfxLibrary.PoolCap(k); c++) { ElBosque.Vfx.Vfx.Play(k, place(k) + right * (0.2f * (i % 6)) + UnityEngine.Vector3.forward * (0.25f * (i / 6)), right, 1f); i++; }
                    note("saturado: " + i + " disparos; capacidad viva " + ElBosque.Vfx.VfxDebug.ActiveCapacity + " (tope " + ElBosque.Vfx.VfxRuntime.ParticleBudget + ")");
                    phaseStart = now; shot = 1;
                }
                else if (ElBosque.Vfx.VfxDebug.ActiveEffects == 0 || now - phaseStart > 7f)
                {
                    note("saturado → partículas máx " + maxLive + ", efectos máx " + maxActive + ", llamadas máx " + maxDraw + " (base " + (baseDraw / baseN) + "); al acabar vivos " + ElBosque.Vfx.VfxDebug.ActiveEffects + ", capacidad " + ElBosque.Vfx.VfxDebug.ActiveCapacity);
                    resetMax(); shot = 0; phase = "attach";
                }
                break;
            case "attach":
                if (shot == 0)
                {
                    handle = ElBosque.Vfx.Vfx.Attach(ElBosque.Vfx.VfxKey.PolvoCarrera, cat.transform, UnityEngine.Vector3.zero);
                    phaseStart = now; shot = 1;
                }
                else if (shot == 1 && now - phaseStart > 1f)
                {
                    note("attach: vivo tras 1 s " + handle.IsAlive);
                    handle.Stop(); shot = 2; phaseStart = now;
                }
                else if (shot == 2 && (!handle.IsAlive || now - phaseStart > 3f))
                {
                    note("attach: tras Stop, vivo " + handle.IsAlive + " a los " + (now - phaseStart).ToString("0.00") + " s; efectos vivos " + ElBosque.Vfx.VfxDebug.ActiveEffects);
                    var h2 = ElBosque.Vfx.Vfx.Attach(ElBosque.Vfx.VfxKey.PolvoCarrera, cat.transform, UnityEngine.Vector3.zero);
                    note("attach: el asa vieja tras reutilizar el objeto, vivo " + handle.IsAlive + " (la nueva " + h2.IsAlive + ")");
                    h2.StopImmediately();
                    phase = "fin";
                    System.IO.File.WriteAllText(outPath, sb.ToString());
                    drawRec.Dispose(); batchRec.Dispose(); gcRec.Dispose();
                    UnityEngine.Application.onBeforeRender -= cb;
                    System.AppDomain.CurrentDomain.SetData("vfxRafagaCb", null);
                    System.AppDomain.CurrentDomain.SetData("vfxRafaga", "fin");
                }
                break;
        }
    }
    catch (System.Exception e)
    {
        note("ERROR " + e.GetType().Name + ": " + e.Message);
        System.IO.File.WriteAllText(outPath, sb.ToString());
        UnityEngine.Application.onBeforeRender -= cb;
        System.AppDomain.CurrentDomain.SetData("vfxRafaga", "fin con error");
    }
};
UnityEngine.Application.onBeforeRender += cb;
System.AppDomain.CurrentDomain.SetData("vfxRafagaCb", cb);
System.AppDomain.CurrentDomain.SetData("vfxRafaga", "empieza");
return "ráfaga puesta; gato en " + basePos.ToString("F2");
