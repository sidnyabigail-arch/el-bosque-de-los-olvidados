using System;
using System.Collections.Generic;
using System.Linq;
using System.Text;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering.Universal;
using Object = UnityEngine.Object;

namespace ElBosque.EditorTools
{
    /// <summary>
    /// Alta de las features de URP del plan «Luz viva» (docs/PLAN-LUZ-VIVA.md, contrato 2) en
    /// Assets/Settings/PC_Renderer.asset. Es la única puerta para tocar la lista de features de ese renderer:
    /// ningún frente las da de alta por su cuenta.
    ///
    /// - <see cref="Asegura{T}(string)"/> encuentra la feature por su nombre o la crea como subasset del renderer
    ///   (lista <c>m_RendererFeatures</c> y mapa de identificadores <c>m_RendererFeatureMap</c>, como hace el
    ///   inspector de URP) y deja la lista en el orden canónico (<see cref="Orden"/>). Se puede repetir: no duplica.
    /// - Las features que no conoce van al final, en el orden en que estaban; las de script perdido (una
    ///   compilación rota) van detrás de todas y conservan su identificador. No se pierde ninguna.
    /// - La oclusión ambiental («ScreenSpaceAmbientOcclusion», de SandboxBuilder.SetupOcclusion) y «Bordes» (de
    ///   PixelArt.SetupRenderer) no se tocan: ni sus ajustes ni sus identificadores, y no se pueden quitar.
    /// - Solo guarda el renderer cuando algo cambió. Después de cambiar los ajustes de la feature devuelta,
    ///   <see cref="Guarda"/>.
    ///
    /// Se llama con el cerrojo de Unity tomado (tools/region/comun.sh, turno_unity): el renderer es de todas las
    /// regiones. Mobile_Renderer no recibe nada.
    /// </summary>
    public static class LuzRenderer
    {
        public const string RendererPath = "Assets/Settings/PC_Renderer.asset";

        public const string OclusionAmbiental = "ScreenSpaceAmbientOcclusion";
        public const string Reflejos = "Reflejos";
        public const string Fantasmas = "Fantasmas";
        public const string Bordes = "Bordes";
        public const string LuzVolumetrica = "Luz volumétrica";
        public const string Desenfoque = "Desenfoque";

        /// <summary>Orden canónico de las features conocidas (contrato 2 del plan).</summary>
        public static readonly string[] Orden = { OclusionAmbiental, Reflejos, Fantasmas, Bordes, LuzVolumetrica, Desenfoque };

        /// <summary>Nombre con el que SandboxBuilder.SetupOcclusion crea la oclusión si falta.</summary>
        const string OclusionAmbientalAlternativa = "Oclusión ambiental";
        const string SinScript = "(script perdido)";

        // ---------- API del contrato ----------

        /// <summary>
        /// La feature de tipo <typeparamref name="T"/> llamada <paramref name="nombre"/> en PC_Renderer: la que hay
        /// o una nueva (activa, con los valores por defecto del tipo). Deja la lista en el orden canónico.
        /// Si ya existe una con ese nombre pero de otro tipo, lanza una excepción: no la sustituye.
        /// </summary>
        public static T Asegura<T>(string nombre) where T : ScriptableRendererFeature => Asegura<T>(Carga(), nombre);

        /// <summary>Quita la feature llamada <paramref name="nombre"/> (lista, mapa y subasset). Devuelve si había una.</summary>
        public static bool Quita(string nombre) => Quita(Carga(), nombre);

        /// <summary>Nombres de las features de PC_Renderer, en el orden en que se ejecutan.</summary>
        public static string[] Lista() => Lista(Carga());

        /// <summary>Pone la lista en el orden canónico sin crear nada. Devuelve si hubo que moverla.</summary>
        [MenuItem("El Bosque/Luz viva/Ordenar las features del renderer")]
        public static bool Ordena()
        {
            var renderer = Carga();
            bool cambio = Ordena(renderer);
            if (cambio) GuardaRenderer(renderer);
            return cambio;
        }

        /// <summary>Guarda PC_Renderer después de cambiar los ajustes de una de sus features.</summary>
        public static void Guarda(ScriptableRendererFeature feature)
        {
            if (feature != null) EditorUtility.SetDirty(feature);
            GuardaRenderer(Carga());
        }

        /// <summary>Una línea por feature: posición, nombre, tipo, activa o no, identificador local y si el mapa cuadra.</summary>
        [MenuItem("El Bosque/Luz viva/Informe de las features del renderer")]
        public static string Informe() => Informe(Carga());

        // ---------- Sobre cualquier renderer (lo usan las pruebas con una copia) ----------

        public static T Asegura<T>(ScriptableRendererData renderer, string nombre) where T : ScriptableRendererFeature
        {
            if (renderer == null) throw new ArgumentNullException(nameof(renderer));
            if (string.IsNullOrWhiteSpace(nombre)) throw new ArgumentException("La feature necesita un nombre", nameof(nombre));
            nombre = nombre.Trim().Normalize();

            ScriptableRendererFeature existente = Busca(renderer, nombre);
            if (existente != null)
            {
                if (!(existente is T propia))
                    throw new InvalidOperationException(
                        $"[Luz viva] En {AssetDatabase.GetAssetPath(renderer)} ya hay una feature «{existente.name}» de tipo " +
                        $"{existente.GetType().FullName}, no {typeof(T).FullName}. Si es tuya y cambió de tipo, quítala antes con " +
                        $"LuzRenderer.Quita(\"{nombre}\").");
                bool movida = Ordena(renderer);
                bool mapa = ArreglaMapa(renderer);
                if (movida || mapa) GuardaRenderer(renderer);
                return propia;
            }

            if (renderer.rendererFeatures.Contains(null))
                Debug.LogWarning($"[Luz viva] {renderer.name} tiene features con el script perdido (¿compilación rota?): se conservan al final");

            // Como el inspector de URP (ScriptableRendererDataEditor.AddComponent): subasset, lista y mapa a la vez.
            var nueva = ScriptableObject.CreateInstance<T>();
            nueva.name = nombre;
            nueva.hideFlags |= HideFlags.HideInHierarchy;
            nueva.SetActive(true);
            AssetDatabase.AddObjectToAsset(nueva, renderer);
            AssetDatabase.TryGetGUIDAndLocalFileIdentifier(nueva, out string _, out long id);

            var serializado = new SerializedObject(renderer);
            SerializedProperty lista = serializado.FindProperty("m_RendererFeatures");
            SerializedProperty ids = serializado.FindProperty("m_RendererFeatureMap");
            lista.arraySize++;
            lista.GetArrayElementAtIndex(lista.arraySize - 1).objectReferenceValue = nueva;
            ids.arraySize++;
            ids.GetArrayElementAtIndex(ids.arraySize - 1).longValue = id;
            serializado.ApplyModifiedPropertiesWithoutUndo();

            Ordena(renderer);
            GuardaRenderer(renderer);
            // Si el identificador local solo existe tras guardar, el mapa se completa ahora.
            if (ArreglaMapa(renderer)) GuardaRenderer(renderer);
            Debug.Log($"[Luz viva] Feature «{nombre}» ({typeof(T).Name}) dada de alta en {renderer.name}: {string.Join(" → ", Lista(renderer))}");
            return nueva;
        }

        public static bool Quita(ScriptableRendererData renderer, string nombre)
        {
            if (renderer == null) throw new ArgumentNullException(nameof(renderer));
            ScriptableRendererFeature feature = Busca(renderer, (nombre ?? "").Trim());
            if (feature == null) return false;
            if (EsOclusion(feature) || Igual(feature.name, Bordes))
                throw new InvalidOperationException($"[Luz viva] «{feature.name}» no se quita desde LuzRenderer: es de antes del plan y la usan todas las regiones");

            int indice = renderer.rendererFeatures.IndexOf(feature);
            var serializado = new SerializedObject(renderer);
            SerializedProperty lista = serializado.FindProperty("m_RendererFeatures");
            SerializedProperty ids = serializado.FindProperty("m_RendererFeatureMap");
            int antes = lista.arraySize;
            lista.DeleteArrayElementAtIndex(indice);
            // En versiones antiguas, borrar una referencia no nula solo la vacía: hace falta otra vez.
            if (lista.arraySize == antes) lista.DeleteArrayElementAtIndex(indice);
            if (ids.arraySize > indice) ids.DeleteArrayElementAtIndex(indice);
            serializado.ApplyModifiedPropertiesWithoutUndo();

            AssetDatabase.RemoveObjectFromAsset(feature);
            Object.DestroyImmediate(feature, true);
            ArreglaMapa(renderer);
            GuardaRenderer(renderer);
            Debug.Log($"[Luz viva] Feature «{nombre}» quitada de {renderer.name}: {string.Join(" → ", Lista(renderer))}");
            return true;
        }

        public static string[] Lista(ScriptableRendererData renderer) =>
            renderer.rendererFeatures.Select(f => f == null ? SinScript : f.name).ToArray();

        public static string Informe(ScriptableRendererData renderer)
        {
            var serializado = new SerializedObject(renderer);
            SerializedProperty ids = serializado.FindProperty("m_RendererFeatureMap");
            List<ScriptableRendererFeature> lista = renderer.rendererFeatures;
            var texto = new StringBuilder($"{AssetDatabase.GetAssetPath(renderer)}: {lista.Count} features, mapa de {ids.arraySize}");
            bool cuadra = ids.arraySize == lista.Count;
            for (int i = 0; i < lista.Count; i++)
            {
                ScriptableRendererFeature f = lista[i];
                long enMapa = i < ids.arraySize ? ids.GetArrayElementAtIndex(i).longValue : 0;
                long real = 0;
                if (f != null) AssetDatabase.TryGetGUIDAndLocalFileIdentifier(f, out string _, out real);
                bool ok = f == null || real == enMapa;
                cuadra &= ok;
                texto.Append($"\n  {i}. {(f == null ? SinScript : f.name)} [{(f == null ? "?" : f.GetType().Name)}] " +
                             $"{(f == null ? "" : f.isActive ? "activa" : "apagada")} id {enMapa}{(ok ? "" : $" (el subasset es {real})")}");
            }
            texto.Append(cuadra ? "\n  mapa de identificadores: cuadra" : "\n  mapa de identificadores: NO CUADRA");
            texto.Append(EnOrden(renderer) ? "\n  orden: canónico" : "\n  orden: NO canónico (LuzRenderer.Ordena())");
            return texto.ToString();
        }

        /// <summary>Mueve lista y mapa a la vez al orden canónico. Devuelve si movió algo (no guarda).</summary>
        public static bool Ordena(ScriptableRendererData renderer)
        {
            List<ScriptableRendererFeature> actual = renderer.rendererFeatures;
            int n = actual.Count;
            // Orden estable: rango canónico y, a igual rango, el sitio que tenían.
            List<int> deseado = Enumerable.Range(0, n).OrderBy(i => Rango(actual[i])).ThenBy(i => i).ToList();
            if (deseado.SequenceEqual(Enumerable.Range(0, n))) return false;

            var serializado = new SerializedObject(renderer);
            SerializedProperty lista = serializado.FindProperty("m_RendererFeatures");
            SerializedProperty ids = serializado.FindProperty("m_RendererFeatureMap");
            bool conMapa = ids.arraySize == lista.arraySize;
            // MoveArrayElement mueve el elemento serializado tal cual: las referencias a scripts perdidos y sus
            // identificadores viajan con él.
            var posiciones = Enumerable.Range(0, n).ToList();
            for (int destino = 0; destino < n; destino++)
            {
                int origen = posiciones.IndexOf(deseado[destino]);
                if (origen == destino) continue;
                lista.MoveArrayElement(origen, destino);
                if (conMapa) ids.MoveArrayElement(origen, destino);
                int v = posiciones[origen];
                posiciones.RemoveAt(origen);
                posiciones.Insert(destino, v);
            }
            serializado.ApplyModifiedPropertiesWithoutUndo();
            ArreglaMapa(renderer);
            return true;
        }

        public static bool EnOrden(ScriptableRendererData renderer)
        {
            List<ScriptableRendererFeature> actual = renderer.rendererFeatures;
            for (int i = 1; i < actual.Count; i++)
                if (Rango(actual[i]) < Rango(actual[i - 1])) return false;
            return true;
        }

        // ---------- Detalles ----------

        static ScriptableRendererData Carga()
        {
            var renderer = AssetDatabase.LoadAssetAtPath<ScriptableRendererData>(RendererPath);
            if (renderer == null) throw new InvalidOperationException($"[Luz viva] No encuentro {RendererPath}");
            return renderer;
        }

        static ScriptableRendererFeature Busca(ScriptableRendererData renderer, string nombre)
        {
            foreach (ScriptableRendererFeature f in renderer.rendererFeatures)
                if (f != null && Igual(f.name, nombre)) return f;
            // La oclusión ambiental se reconoce también por su tipo (puede llamarse de dos maneras).
            if (Igual(nombre, OclusionAmbiental) || Igual(nombre, OclusionAmbientalAlternativa))
                return renderer.rendererFeatures.FirstOrDefault(f => f != null && f is ScreenSpaceAmbientOcclusion);
            return null;
        }

        /// <summary>0..5 las del orden canónico; 6 las desconocidas; 7 las de script perdido.</summary>
        static int Rango(ScriptableRendererFeature f)
        {
            if (f == null) return Orden.Length + 1;
            if (EsOclusion(f)) return 0;
            for (int i = 0; i < Orden.Length; i++)
                if (Igual(f.name, Orden[i])) return i;
            return Orden.Length;
        }

        static bool EsOclusion(ScriptableRendererFeature f) =>
            f is ScreenSpaceAmbientOcclusion || Igual(f.name, OclusionAmbiental) || Igual(f.name, OclusionAmbientalAlternativa);

        static bool Igual(string a, string b) =>
            string.Equals((a ?? "").Trim().Normalize(), (b ?? "").Trim().Normalize(), StringComparison.Ordinal);

        /// <summary>
        /// Deja el mapa de identificadores a la par de la lista, como ScriptableRendererData.UpdateMap: mismo tamaño y,
        /// para cada feature cargada, su identificador local. Las de script perdido conservan el que tenían.
        /// </summary>
        static bool ArreglaMapa(ScriptableRendererData renderer)
        {
            var serializado = new SerializedObject(renderer);
            SerializedProperty ids = serializado.FindProperty("m_RendererFeatureMap");
            List<ScriptableRendererFeature> lista = renderer.rendererFeatures;
            bool cambio = false;
            if (ids.arraySize != lista.Count)
            {
                ids.arraySize = lista.Count;
                cambio = true;
            }
            for (int i = 0; i < lista.Count; i++)
            {
                if (lista[i] == null) continue;
                if (!AssetDatabase.TryGetGUIDAndLocalFileIdentifier(lista[i], out string _, out long id) || id == 0) continue;
                SerializedProperty entrada = ids.GetArrayElementAtIndex(i);
                if (entrada.longValue == id) continue;
                entrada.longValue = id;
                cambio = true;
            }
            if (cambio) serializado.ApplyModifiedPropertiesWithoutUndo();
            return cambio;
        }

        static void GuardaRenderer(ScriptableRendererData renderer)
        {
            EditorUtility.SetDirty(renderer);
            // Reconstruye los pases del renderer con la lista nueva.
            renderer.SetDirty();
            // Solo este archivo: SaveAssets guardaría también lo que otros agentes tengan a medias.
            AssetDatabase.SaveAssetIfDirty(renderer);
        }
    }
}
