// Prueba de ElBosque.EditorTools.LuzRenderer (contrato 2 del plan «Luz viva») sobre una COPIA de PC_Renderer.asset en una
// carpeta temporal de Assets que se borra al final. La lanza tools/luz/prueba_renderer.sh con el cerrojo de Unity. Fuera de
// Play. Comprueba: alta de las cinco features nuevas en cualquier orden, orden canónico, desconocidas al final, sin
// duplicados al repetir, error si el tipo no cuadra, «Bordes» y la oclusión protegidas, Quita, reordenar una lista
// desordenada y que lista y mapa de identificadores queden igual en disco. El renderer de verdad solo se lee.
using System;
using System.IO;
using System.Linq;
using System.Text;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering.Universal;
using ElBosque.EditorTools;

if (EditorApplication.isPlaying) return "PLAY: no pruebo";
var informe = new StringBuilder();
int fallos = 0;
void Comprueba(bool ok, string que) { if (!ok) fallos++; informe.Append(ok ? "  ok   " : "  FALLO ").Append(que).Append('\n'); }
string L(ScriptableRendererData r) => string.Join(" → ", LuzRenderer.Lista(r));

string realAntes = string.Join(" → ", LuzRenderer.Lista());
informe.Append("PC_Renderer: ").Append(realAntes).Append('\n');
informe.Append(LuzRenderer.Informe()).Append('\n');

const string carpeta = "Assets/LuzRendererPrueba_tmp";
const string copia = carpeta + "/PC_Renderer_prueba.asset";
if (AssetDatabase.IsValidFolder(carpeta)) AssetDatabase.DeleteAsset(carpeta);
AssetDatabase.CreateFolder("Assets", "LuzRendererPrueba_tmp");
try
{
    Comprueba(AssetDatabase.CopyAsset(LuzRenderer.RendererPath, copia), "copia del renderer");
    var r = AssetDatabase.LoadAssetAtPath<ScriptableRendererData>(copia);
    Comprueba(L(r) == realAntes, "la copia tiene las mismas features: " + L(r));
    var bordes = r.rendererFeatures.First(f => f != null && f.name == "Bordes");
    AssetDatabase.TryGetGUIDAndLocalFileIdentifier(bordes, out string _, out long idBordes);

    var d = LuzRenderer.Asegura<FullScreenPassRendererFeature>(r, "Desenfoque");
    LuzRenderer.Asegura<FullScreenPassRendererFeature>(r, "Zeta desconocida");
    var re = LuzRenderer.Asegura<FullScreenPassRendererFeature>(r, "Reflejos");
    LuzRenderer.Asegura<FullScreenPassRendererFeature>(r, "Luz volumétrica");
    LuzRenderer.Asegura<FullScreenPassRendererFeature>(r, "Fantasmas");
    string esperado = "ScreenSpaceAmbientOcclusion → Reflejos → Fantasmas → Bordes → Luz volumétrica → Desenfoque → Zeta desconocida";
    Comprueba(L(r) == esperado, "orden canónico y la desconocida al final: " + L(r));

    var re2 = LuzRenderer.Asegura<FullScreenPassRendererFeature>(r, "Reflejos");
    Comprueba(ReferenceEquals(re, re2) && r.rendererFeatures.Count == 7, "repetir Asegura devuelve la misma y no duplica");
    // Nombre con la tilde descompuesta (NFD): es la misma.
    LuzRenderer.Asegura<FullScreenPassRendererFeature>(r, "Luz volumétrica");
    Comprueba(r.rendererFeatures.Count == 7, "«Luz volumétrica» en NFD es la misma");

    bool lanzo = false;
    try { LuzRenderer.Asegura<ScreenSpaceAmbientOcclusion>(r, "Reflejos"); } catch (InvalidOperationException) { lanzo = true; }
    Comprueba(lanzo && r.rendererFeatures.Count == 7, "tipo distinto con el mismo nombre: excepción, no sustituye");
    lanzo = false;
    try { LuzRenderer.Quita(r, "Bordes"); } catch (InvalidOperationException) { lanzo = true; }
    Comprueba(lanzo, "Bordes no se puede quitar");
    lanzo = false;
    try { LuzRenderer.Quita(r, "ScreenSpaceAmbientOcclusion"); } catch (InvalidOperationException) { lanzo = true; }
    Comprueba(lanzo, "la oclusión ambiental no se puede quitar");
    var ao = LuzRenderer.Asegura<ScreenSpaceAmbientOcclusion>(r, "ScreenSpaceAmbientOcclusion");
    Comprueba(ao != null && r.rendererFeatures.Count == 7, "Asegura de la oclusión que ya hay la encuentra");

    AssetDatabase.TryGetGUIDAndLocalFileIdentifier(bordes, out string _, out long idBordes2);
    Comprueba(idBordes == idBordes2 && bordes.isActive, "Bordes conserva su identificador local y sigue activa");

    // Desordenar a mano (como si alguien la hubiera añadido por el inspector) y volver a ordenar.
    var so = new SerializedObject(r);
    so.FindProperty("m_RendererFeatures").MoveArrayElement(5, 0);
    so.FindProperty("m_RendererFeatureMap").MoveArrayElement(5, 0);
    so.ApplyModifiedPropertiesWithoutUndo();
    Comprueba(!LuzRenderer.EnOrden(r), "desordenada a mano: " + L(r));
    Comprueba(LuzRenderer.Ordena(r) && L(r) == esperado, "Ordena la deja en el orden canónico");
    Comprueba(!LuzRenderer.Ordena(r), "Ordena otra vez no mueve nada");

    Comprueba(LuzRenderer.Quita(r, "Zeta desconocida") && !LuzRenderer.Quita(r, "Zeta desconocida"), "Quita: la primera vez sí, la segunda no");
    Comprueba(AssetDatabase.LoadAllAssetsAtPath(copia).OfType<ScriptableRendererFeature>().Count() == 6, "el subasset quitado ya no está en el archivo");
    string inf = LuzRenderer.Informe(r);
    Comprueba(inf.Contains("mapa de identificadores: cuadra") && inf.Contains("orden: canónico"), "Informe: mapa y orden bien");

    // Lo que quedó en disco: tantas referencias como identificadores (16 cifras hexadecimales por identificador).
    AssetDatabase.SaveAssetIfDirty(r);
    string yaml = File.ReadAllText(Path.GetFullPath(copia));
    int refs = yaml.Split('\n').SkipWhile(l => !l.StartsWith("  m_RendererFeatures:")).Skip(1).TakeWhile(l => l.StartsWith("  - {fileID:")).Count();
    string mapa = yaml.Split('\n').First(l => l.StartsWith("  m_RendererFeatureMap:")).Substring("  m_RendererFeatureMap: ".Length).Trim();
    Comprueba(refs == 6 && mapa.Length == 6 * 16, $"en disco: {refs} referencias y mapa de {mapa.Length / 16} identificadores");
    informe.Append(inf).Append('\n');
}
catch (Exception e) { fallos++; informe.Append("  EXCEPCIÓN ").Append(e.GetType().Name).Append(": ").Append(e.Message).Append('\n'); }
finally { AssetDatabase.DeleteAsset(carpeta); }

string realDespues = string.Join(" → ", LuzRenderer.Lista());
Comprueba(realDespues == realAntes, "PC_Renderer sin cambios: " + realDespues);
Comprueba(!AssetDatabase.IsValidFolder(carpeta), "carpeta temporal borrada");
File.WriteAllText(Path.Combine(Path.GetTempPath(), "luzrenderer_prueba.txt"), informe.ToString());
return (fallos == 0 ? "PRUEBA OK" : $"PRUEBA CON {fallos} FALLOS") + " · informe en " + Path.Combine(Path.GetTempPath(), "luzrenderer_prueba.txt");
