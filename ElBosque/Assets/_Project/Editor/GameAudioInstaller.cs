using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Text.RegularExpressions;
using ElBosque.Audio;
using ElBosque.Player;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;

namespace ElBosque.EditorTools
{
    /// <summary>
    /// Sonido del juego en el proyecto (H08):
    /// - <see cref="Install"/> («El Bosque/Sonido/Instalar biblioteca») copia <c>Art/Audio/juego/sonidos/</c> (fuera de
    ///   Unity, fuente de verdad) a <c>Assets/_Project/Audio/Juego/</c>, deja los ajustes de importación y crea o pone al
    ///   día el banco <c>Assets/_Project/Audio/Resources/BancoSonidos.asset</c>. Las variantes <c>clave_01</c>,
    ///   <c>clave_02</c>… van a la misma clave. Los ajustes retocados a mano en el banco se conservan; las claves nuevas
    ///   toman los de <see cref="Defaults"/>.
    /// - <see cref="PrepareScene"/> («Preparar escena abierta») deja en la escena el servicio con el banco, el oyente en
    ///   el gato y sus sonidos. No hace falta para que suene (el servicio se crea solo), pero así quedan a la vista y se
    ///   pueden ajustar. No lo llama ningún constructor de región: eso se decide en la fase 2.
    /// </summary>
    public static class GameAudioInstaller
    {
        const string TargetFolder = "Assets/_Project/Audio/Juego";
        const string BankFolder = "Assets/_Project/Audio/Resources";
        const string BankPath = BankFolder + "/" + SoundBank.ResourcePath + ".asset";
        static readonly Regex Variant = new Regex(@"_\d+$");

        static string SourceFolder => Path.GetFullPath(Path.Combine(Application.dataPath, "../../Art/Audio/juego/sonidos"));

        [MenuItem("El Bosque/Sonido/Instalar biblioteca")]
        public static SoundBank Install()
        {
            if (!Directory.Exists(SourceFolder))
            {
                Debug.LogError($"[El Bosque] No existe {SourceFolder}");
                return null;
            }
            EnsureFolder(TargetFolder);
            EnsureFolder(BankFolder);

            int copied = 0;
            var sources = Directory.GetFiles(SourceFolder).Where(IsAudio).OrderBy(f => f).ToList();
            foreach (string source in sources)
            {
                string asset = $"{TargetFolder}/{Path.GetFileName(source)}";
                string copy = Path.GetFullPath(Path.Combine(Application.dataPath, "..", asset));
                if (File.Exists(copy) && SameBytes(source, copy)) continue;
                File.Copy(source, copy, true);
                AssetDatabase.ImportAsset(asset, ImportAssetOptions.ForceUpdate);
                copied++;
            }
            var installed = new HashSet<string>(sources.Select(Path.GetFileName));
            foreach (string stray in Directory.GetFiles(Path.GetFullPath(Path.Combine(Application.dataPath, "..", TargetFolder))).Where(IsAudio))
                if (!installed.Contains(Path.GetFileName(stray)))
                    Debug.LogWarning($"[El Bosque] {TargetFolder}/{Path.GetFileName(stray)} ya no está en la biblioteca: se queda, pero no entra en el banco");

            var clips = new List<AudioClip>();
            foreach (string source in sources)
            {
                string asset = $"{TargetFolder}/{Path.GetFileName(source)}";
                if (AssetImporter.GetAtPath(asset) is AudioImporter importer && Configure(importer, Path.GetFileNameWithoutExtension(source))) importer.SaveAndReimport();
                var clip = AssetDatabase.LoadAssetAtPath<AudioClip>(asset);
                if (clip != null) clips.Add(clip);
            }

            SoundBank bank = AssetDatabase.LoadAssetAtPath<SoundBank>(BankPath);
            if (bank == null)
            {
                bank = ScriptableObject.CreateInstance<SoundBank>();
                AssetDatabase.CreateAsset(bank, BankPath);
            }
            var previous = new Dictionary<string, SoundBank.Entry>();
            foreach (SoundBank.Entry kept in bank.Entries)
                if (kept != null && !string.IsNullOrEmpty(kept.key)) previous[kept.key] = kept;
            var entries = new List<SoundBank.Entry>();
            foreach (IGrouping<string, AudioClip> group in clips.GroupBy(c => Variant.Replace(c.name, "")).OrderBy(g => g.Key))
            {
                SoundBank.Entry entry = previous.TryGetValue(group.Key, out SoundBank.Entry kept) ? kept : Defaults(group.Key);
                entry.key = group.Key;
                entry.clips = group.OrderBy(c => c.name).ToArray();
                entries.Add(entry);
            }
            bank.SetEntries(entries);
            if (bank.Scenes.Count == 0) bank.SetSceneAmbience(DefaultScenes());
            EditorUtility.SetDirty(bank);
            AssetDatabase.SaveAssets();

            // Claves que el código puede pedir y no tienen archivo (sonarán en silencio con un aviso).
            var missing = typeof(SoundKeys).GetFields(BindingFlags.Public | BindingFlags.Static)
                .Where(f => f.IsLiteral && f.FieldType == typeof(string))
                .Select(f => (string)f.GetRawConstantValue())
                .Where(key => entries.All(e => e.key != key)).ToList();
            Debug.Log($"[El Bosque] Sonido: {sources.Count} archivos ({copied} copiados o cambiados), {entries.Count} claves en {BankPath}"
                + (missing.Count > 0 ? $". Claves sin archivo (no sonarán): {string.Join(", ", missing)}" : ""));
            return bank;
        }

        /// <summary>
        /// Deja en la escena abierta el servicio (con el banco), el oyente en el gato y <see cref="CatSounds"/>.
        /// No guarda la escena salvo que se pida.
        /// </summary>
        [MenuItem("El Bosque/Sonido/Preparar escena abierta")]
        public static void PrepareOpenScene() => PrepareScene(false);

        public static void PrepareScene(bool save)
        {
            SoundBank bank = AssetDatabase.LoadAssetAtPath<SoundBank>(BankPath);
            if (bank == null) bank = Install();
            if (bank == null) return;
            Scene scene = SceneManager.GetActiveScene();

            var service = Object.FindAnyObjectByType<AudioService>();
            if (service == null) service = new GameObject("Sonido del juego").AddComponent<AudioService>();
            var serialized = new SerializedObject(service);
            serialized.FindProperty("bank").objectReferenceValue = bank;
            serialized.ApplyModifiedPropertiesWithoutUndo();

            var cat = Object.FindAnyObjectByType<CatMotor>();
            if (cat != null)
            {
                if (cat.GetComponent<CatSounds>() == null) cat.gameObject.AddComponent<CatSounds>();
                var rig = Object.FindAnyObjectByType<ListenerRig>();
                if (rig == null)
                {
                    var go = new GameObject("Oyente (gato)");
                    go.AddComponent<AudioListener>();
                    rig = go.AddComponent<ListenerRig>();
                }
                var rigData = new SerializedObject(rig);
                rigData.FindProperty("cat").objectReferenceValue = cat.transform;
                Camera main = Camera.main;
                if (main != null) rigData.FindProperty("cameraTransform").objectReferenceValue = main.transform;
                rigData.ApplyModifiedPropertiesWithoutUndo();
            }
            else
            {
                Debug.Log($"[El Bosque] {scene.name}: sin gato; el oyente se queda en la cámara");
            }

            EditorSceneManager.MarkSceneDirty(scene);
            if (save) EditorSceneManager.SaveScene(scene);
            Debug.Log($"[El Bosque] Sonido preparado en {scene.name}" + (save ? " (guardada)" : " (sin guardar)"));
        }

        // ---------- Ajustes por clave ----------

        /// <summary>Ajustes iniciales de una clave nueva (después se pueden retocar en el banco).</summary>
        static SoundBank.Entry Defaults(string key)
        {
            var e = new SoundBank.Entry { key = key };
            void Set(float volume, float near, float far, float cooldown = 0.04f, int voices = 4, float pitch = 0.04f, float volumeJitter = 0.08f)
            {
                e.volume = volume;
                e.minDistance = near;
                e.maxDistance = far;
                e.cooldown = cooldown;
                e.maxVoices = voices;
                e.pitchJitter = pitch;
                e.volumeJitter = volumeJitter;
            }

            if (key.StartsWith("amb_"))
            {
                e.category = SoundCategory.Ambience;
                // El río y la rueda suenan desde un AmbientEmitter, que pone sus propias distancias.
                Set(key == SoundKeys.AmbRiver || key == SoundKeys.AmbMillWheel ? 0.8f : 0.55f, 3f, 30f, 0f, 2, 0f, 0f);
                return e;
            }
            if (key.StartsWith("ui_") || key.StartsWith("cuaderno_") || key == SoundKeys.EvidenceNoted)
            {
                e.category = SoundCategory.Interface;
                Set(0.5f, 1f, 2f, 0.03f, 2, 0.02f, 0.05f);
                if (key == SoundKeys.UiMove) e.volume = 0.35f;
                if (key == SoundKeys.UiBlocked) e.cooldown = 0.25f;
                if (key == SoundKeys.EvidenceNoted) { e.volume = 0.6f; e.cooldown = 0.5f; e.maxVoices = 1; }
                return e;
            }
            if (key == SoundKeys.BirdPhrase)
            {
                // Suenan a 6–18 m del oyente (AmbientScatter), en el canal de ambiente: ±6 % de tono y sin repetir frase.
                e.category = SoundCategory.Ambience;
                Set(0.5f, 6f, 40f, 0f, 2, 0.06f, 0.15f);
                return e;
            }
            e.category = SoundCategory.Effects;
            // La campanilla no varía de tono: el motivo tiene que reconocerse siempre igual (§14.4).
            if (key == SoundKeys.BellRing) Set(0.85f, 6f, 50f, 0.2f, 2, 0f, 0f);
            else if (key == SoundKeys.BellAnswer) Set(0.85f, 8f, 60f, 0.3f, 2, 0f, 0f);
            else if (key == SoundKeys.BellNoAnswer) Set(0.75f, 6f, 40f, 0.3f, 1, 0.01f, 0.03f);
            // Los pasos llevan su propio volumen por llamada; sin enfriamiento (al aterrizar suenan dos juntos).
            else if (key.StartsWith("paso_")) Set(0.6f, 3f, 20f, 0f, 4, 0.06f, 0.15f);
            else if (key == SoundKeys.CatHurt) Set(0.85f, 4f, 30f, 0.2f, 1);
            else if (key == SoundKeys.CatSwing || key == SoundKeys.CatDodge || key == SoundKeys.CatHop) Set(0.65f, 3f, 25f, 0.04f, 3, 0.07f);
            else if (key.StartsWith("conservador_"))
            {
                bool aviso = key.EndsWith("_aviso");
                Set(aviso ? 0.8f : 0.84f, 10f, 34f, 0.06f, aviso ? 1 : 2,
                    aviso ? 0f : 0.025f, aviso ? 0f : 0.04f);
                e.linearRolloff = true;
            }
            else if (key.StartsWith("corteza_")) Set(key == SoundKeys.CortezaWindup ? 0.7f : 0.85f, 5f, 40f, 0.08f, 3);
            // Lo que pasa lejos y tiene que oírse (§14.4: «golpes con contexto»): distancias largas, sin variar el tono.
            else if (key == SoundKeys.HouseFolds) Set(0.85f, 10f, 70f, 1f, 1, 0f, 0f);
            else if (key == SoundKeys.Knock) Set(0.9f, 12f, 90f, 0.5f, 1, 0.02f, 0.05f);
            else if (key == SoundKeys.PipKnock) Set(0.9f, 12f, 90f, 0.5f, 1, 0f, 0f);
            // Un solo disparo de viga alta, siempre igual para reconocerlo; se oye desde el patio.
            else if (key == SoundKeys.MillBeamKnock) Set(0.85f, 6f, 60f, 1f, 1, 0f, 0f);
            // Fondo del corto del agua: no varía de tono ni se solapa.
            else if (key == SoundKeys.MillRaceFall) Set(0.9f, 10f, 80f, 2f, 1, 0f, 0f);
            // Una vuelta del cilindro del invernadero: siempre igual (las tres púas son el motivo de las gotas), sin solaparse.
            else if (key == SoundKeys.GlassCylinder) Set(0.7f, 2.5f, 18f, 1.5f, 1, 0f, 0f);
            // Pájaros que huyen (FleeOnApproach, 2026-11-27): ruido pequeño, de cerca. Caída lineal hasta 14 m, una voz y 2,5 s
            // entre dos (FleeOnApproach ya suena una vez por bandada y espera lo mismo).
            else if (key == SoundKeys.BirdsFlee || key == SoundKeys.BirdAlarm)
            {
                if (key == SoundKeys.BirdsFlee) Set(0.6f, 2f, 14f, 2.5f, 1, 0.08f, 0.12f);
                else Set(0.55f, 2f, 14f, 2.5f, 1, 0.05f, 0.1f);
                e.linearRolloff = true;
            }
            else if (key == SoundKeys.HenCluck)
            {
                // Alcance corto y caída lineal: a más de 9 m no se oye ninguna gallina.
                Set(0.7f, 1.5f, 9f, 0.15f, 2, 0.06f, 0.12f);
                e.linearRolloff = true;
            }
            else if (key == SoundKeys.PushLoop) Set(0.6f, 3f, 25f, 0f, 2, 0f, 0f);
            else if (key == SoundKeys.DialClick) Set(0.7f, 3f, 20f, 0.05f, 2, 0.03f);
            else if (key == SoundKeys.GateSlide) Set(0.85f, 6f, 40f, 0.2f, 1);
            else Set(0.8f, 4f, 30f);
            return e;
        }

        /// <summary>
        /// Ambiente de fondo por escena mientras el gato no esté en ninguna AmbienceZone (provisional; las zonas de la
        /// aldea, el río y el molino se colocan en la fase 2).
        /// </summary>
        static List<SoundBank.SceneAmbience> DefaultScenes() => new List<SoundBank.SceneAmbience>
        {
            new SoundBank.SceneAmbience { scene = "Valdara", day = SoundKeys.AmbForestDay, night = SoundKeys.AmbForestNight },
            new SoundBank.SceneAmbience { scene = "Sandbox", day = SoundKeys.AmbForestDay, night = SoundKeys.AmbForestNight },
            new SoundBank.SceneAmbience { scene = "JardinUltimo", day = SoundKeys.AmbForestDay, night = SoundKeys.AmbForestNight, volume = 0.7f },
            new SoundBank.SceneAmbience { scene = "AldeaSumergida", day = SoundKeys.AmbWind, night = SoundKeys.AmbForestNight, volume = 0.8f },
        };

        /// <summary>
        /// Todo en mono. Ambientes comprimidos en memoria y cargados en segundo plano (se repiten largo rato); efectos
        /// cortos descomprimidos al cargar, sin carga en segundo plano, para que suenen a la primera y sin retraso.
        /// Devuelve true si cambió algo.
        /// </summary>
        static bool Configure(AudioImporter importer, string name)
        {
            bool changed = false;
            bool ambience = name.StartsWith("amb_");
            if (!importer.forceToMono) { importer.forceToMono = true; changed = true; }
            if (importer.loadInBackground != ambience) { importer.loadInBackground = ambience; changed = true; }
            AudioImporterSampleSettings settings = importer.defaultSampleSettings;
            bool tiny = name.StartsWith("paso_") || name.StartsWith("ui_") || name.StartsWith("dial_");
            AudioClipLoadType load = ambience ? AudioClipLoadType.CompressedInMemory : AudioClipLoadType.DecompressOnLoad;
            AudioCompressionFormat format = tiny ? AudioCompressionFormat.ADPCM : AudioCompressionFormat.Vorbis;
            float quality = ambience ? 0.6f : 0.8f;
            if (settings.loadType != load || settings.compressionFormat != format || (format == AudioCompressionFormat.Vorbis && !Mathf.Approximately(settings.quality, quality)))
            {
                settings.loadType = load;
                settings.compressionFormat = format;
                settings.quality = quality;
                importer.defaultSampleSettings = settings;
                changed = true;
            }
            return changed;
        }

        // ---------- Utilidades ----------

        static bool IsAudio(string path)
        {
            string extension = Path.GetExtension(path).ToLowerInvariant();
            return extension == ".wav" || extension == ".ogg";
        }

        static void EnsureFolder(string folder)
        {
            if (AssetDatabase.IsValidFolder(folder)) return;
            string parent = Path.GetDirectoryName(folder).Replace('\\', '/');
            EnsureFolder(parent);
            AssetDatabase.CreateFolder(parent, Path.GetFileName(folder));
        }

        static bool SameBytes(string a, string b)
        {
            var fa = new FileInfo(a);
            var fb = new FileInfo(b);
            if (fa.Length != fb.Length) return false;
            byte[] x = File.ReadAllBytes(a), y = File.ReadAllBytes(b);
            for (int i = 0; i < x.Length; i++)
                if (x[i] != y[i]) return false;
            return true;
        }
    }
}
