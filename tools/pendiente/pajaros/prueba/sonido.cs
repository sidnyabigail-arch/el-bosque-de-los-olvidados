// Instala los sonidos de los pájaros SIN Play y sin «Instalar biblioteca» (que guarda todos los recursos sucios del proyecto):
// 1. copia Art/Audio/juego/sonidos/ave_alarma_*.wav a Assets/_Project/Audio/Juego/ y los importa con los ajustes del instalador
//    (GameAudioInstaller.Configure);
// 2. en el banco (Audio/Resources/BancoSonidos.asset): entrada «ave_alarma» con esos clips y los valores de
//    GameAudioInstaller.Defaults (en su sitio alfabético, como la pone el instalador); «aves_aleteo» con los mismos valores
//    nuevos de Defaults (más bajo, caída lineal hasta 14 m, una voz, 2,5 s entre dos) conservando sus clips; «ave_frase» con
//    volumen 0,4 (antes 0,5) para que la frase más cercana quede por debajo del aleteo;
// 3. guarda solo el banco (SaveAssetIfDirty). Devuelve las entradas como quedan.
var src = System.IO.Path.GetFullPath(System.IO.Path.Combine(UnityEngine.Application.dataPath, "../../Art/Audio/juego/sonidos"));
const string target = "Assets/_Project/Audio/Juego";
const string bankPath = "Assets/_Project/Audio/Resources/BancoSonidos.asset";
var installer = System.Type.GetType("ElBosque.EditorTools.GameAudioInstaller, ElBosque.Editor");
var flags = System.Reflection.BindingFlags.Static | System.Reflection.BindingFlags.NonPublic | System.Reflection.BindingFlags.Public;
var configure = installer.GetMethod("Configure", flags);
var defaults = installer.GetMethod("Defaults", flags);
var log = new System.Text.StringBuilder();
var clips = new System.Collections.Generic.List<UnityEngine.AudioClip>();
foreach (var file in System.Linq.Enumerable.OrderBy(System.IO.Directory.GetFiles(src, "ave_alarma_*.wav"), f => f))
{
    string name = System.IO.Path.GetFileName(file);
    string asset = target + "/" + name;
    string copy = System.IO.Path.GetFullPath(System.IO.Path.Combine(UnityEngine.Application.dataPath, "..", asset));
    bool same = System.IO.File.Exists(copy) && System.Linq.Enumerable.SequenceEqual(System.IO.File.ReadAllBytes(copy), System.IO.File.ReadAllBytes(file));
    if (!same) { System.IO.File.Copy(file, copy, true); UnityEditor.AssetDatabase.ImportAsset(asset, UnityEditor.ImportAssetOptions.ForceUpdate); }
    var importer = (UnityEditor.AudioImporter)UnityEditor.AssetImporter.GetAtPath(asset);
    if ((bool)configure.Invoke(null, new object[] { importer, System.IO.Path.GetFileNameWithoutExtension(name) })) importer.SaveAndReimport();
    var clip = UnityEditor.AssetDatabase.LoadAssetAtPath<UnityEngine.AudioClip>(asset);
    clips.Add(clip);
    var s = importer.defaultSampleSettings;
    log.Append(name + (same ? " (ya estaba)" : " copiado") + ": " + (clip != null ? clip.length.ToString("0.000") + " s, " + clip.channels + " canal" : "SIN CLIP") + ", " + s.loadType + " " + s.compressionFormat + " mono " + importer.forceToMono + "; ");
}
var bank = UnityEditor.AssetDatabase.LoadAssetAtPath<ElBosque.Audio.SoundBank>(bankPath);
var entries = new System.Collections.Generic.List<ElBosque.Audio.SoundBank.Entry>(bank.Entries);
var alarm = entries.Find(e => e.key == ElBosque.Audio.SoundKeys.BirdAlarm);
if (alarm == null)
{
    // En su sitio alfabético (antes de «ave_frase»), como la pondría el instalador: el resto del banco no se mueve.
    alarm = (ElBosque.Audio.SoundBank.Entry)defaults.Invoke(null, new object[] { ElBosque.Audio.SoundKeys.BirdAlarm });
    int at = entries.FindIndex(e => string.Compare(e.key, alarm.key, System.StringComparison.CurrentCulture) > 0);
    entries.Insert(at < 0 ? entries.Count : at, alarm);
}
alarm.clips = clips.ToArray();
var fresh = (ElBosque.Audio.SoundBank.Entry)defaults.Invoke(null, new object[] { ElBosque.Audio.SoundKeys.BirdsFlee });
var flee = entries.Find(e => e.key == ElBosque.Audio.SoundKeys.BirdsFlee);
flee.volume = fresh.volume; flee.minDistance = fresh.minDistance; flee.maxDistance = fresh.maxDistance; flee.cooldown = fresh.cooldown;
flee.maxVoices = fresh.maxVoices; flee.pitchJitter = fresh.pitchJitter; flee.volumeJitter = fresh.volumeJitter; flee.linearRolloff = fresh.linearRolloff;
var phrase = entries.Find(e => e.key == ElBosque.Audio.SoundKeys.BirdPhrase);
phrase.volume = 0.4f;
bank.SetEntries(entries);
UnityEditor.EditorUtility.SetDirty(bank);
UnityEditor.AssetDatabase.SaveAssetIfDirty(bank);
foreach (var e in new[] { alarm, flee, phrase })
    log.Append(e.key + ": " + e.clips.Length + " clips, " + e.category + ", vol " + e.volume + " ±" + e.volumeJitter + ", tono ±" + e.pitchJitter + ", " + e.minDistance + "–" + e.maxDistance + " m " + (e.linearRolloff ? "lineal" : "log") + ", enfriamiento " + e.cooldown + " s, voces " + e.maxVoices + "; ");
log.Append("claves en el banco: " + bank.Entries.Count);
return log.ToString();
