// Sonda ejecutada por unity command script eval. El panel maximizado de SceneView también dibuja
// durante Play si se deja Game en una ventana flotante. Guardamos la instancia anterior en SessionState.
using System;
using System.Linq;
using System.Reflection;
using UnityEditor;
using UnityEngine;

const string clave = "ElBosque.TERMedicion.Panel";
const string accion = "@@ACCION@@";
var flags = BindingFlags.Instance | BindingFlags.Public | BindingFlags.NonPublic;
var tipoVentana = typeof(EditorWindow);
var tipoJuego = tipoVentana.Assembly.GetType("UnityEditor.GameView");
var tipoPanel = tipoVentana.Assembly.GetType("UnityEditor.HostView");
var tipoPestanas = tipoVentana.Assembly.GetType("UnityEditor.DockArea");
var padre = tipoVentana.GetField("m_Parent", flags);
var seleccion = tipoPanel.GetProperty("actualView", flags);
var ventanas = Resources.FindObjectsOfTypeAll<EditorWindow>();
string Id(UnityEngine.Object objeto) => objeto ? objeto.GetEntityId().ToString() : "";
EditorWindow Busca(string id) => ventanas.FirstOrDefault(v => Id(v) == id);
object Padre(EditorWindow v) => v ? padre.GetValue(v) : null;
bool Visible(EditorWindow v) => Padre(v) is object h && seleccion.GetValue(h) as EditorWindow == v;

string estado = SessionState.GetString(clave, "");
if (accion == "restaurar")
{
    if (estado == "") return "Panel sin cambios";
    var partes = estado.Split('|');
    var juego = Busca(partes[1]);
    var escena = Busca(partes[2]);
    var foco = Busca(partes[3]);
    if (partes[0] == "panel")
    {
        var host = Resources.FindObjectsOfTypeAll(tipoPanel).FirstOrDefault(v => Id(v) == partes[4]);
        if (!escena || !host) return "No se encontró el panel original de SceneView";
        seleccion.SetValue(host, escena);
        escena.Repaint();
        if (juego)
        {
            padre.SetValue(juego, null);
            UnityEngine.Object.DestroyImmediate(juego);
        }
    }
    else if (juego)
    {
        if (partes[0] == "pestana")
        {
            if (juego.maximized) juego.maximized = false;
            juego.Close();
        }
        else if (juego.maximized != (partes[5] == "True"))
            juego.maximized = partes[5] == "True";
    }
    if (foco) foco.Focus();
    SessionState.EraseString(clave);
    return "Panel original restituido";
}

if (estado != "") return "Hay una restauración de panel pendiente";
var focoOriginal = EditorWindow.focusedWindow;
var juegos = ventanas.Where(v => v.GetType() == tipoJuego).ToArray();
var escenaVisible = ventanas.OfType<SceneView>().FirstOrDefault(v => Visible(v));
var juegoVisible = juegos.FirstOrDefault(Visible);
void Guarda(string modo, EditorWindow v, object host) =>
    SessionState.SetString(clave, string.Join("|", modo, Id(v), Id(escenaVisible), Id(focoOriginal),
        Id(host as UnityEngine.Object), (modo == "prestada" && v.maximized).ToString()));

if (juegoVisible && (juegoVisible.docked || !escenaVisible))
{
    Guarda("prestada", juegoVisible, null);
    if (juegoVisible.docked && escenaVisible) juegoVisible.maximized = true;
    juegoVisible.Focus();
    return "Juego en la vista existente";
}
if (!escenaVisible) return "No se encontró una vista de juego o de escena visible";
var panel = Padre(escenaVisible);
var temporal = (EditorWindow)ScriptableObject.CreateInstance(tipoJuego);
temporal.titleContent = new GUIContent("Luz viva · medición TER");
if (tipoPestanas.IsInstanceOfType(panel))
{
    var agrega = tipoPestanas.GetMethod("AddTab", flags, null, new[] { tipoVentana, typeof(bool) }, null);
    if (agrega == null) { UnityEngine.Object.DestroyImmediate(temporal); return "DockArea no admite AddTab"; }
    Guarda("pestana", temporal, panel);
    agrega.Invoke(panel, new object[] { temporal, true });
    if (temporal.docked) temporal.maximized = true;
}
else
{
    // MaximizedHostView no tiene pestañas. Cambiar actualView invoca las operaciones de Unity
    // para registrar el nuevo panel. La SceneView y su cámara se conservan para la restauración.
    Guarda("panel", temporal, panel);
    seleccion.SetValue(panel, temporal);
}
temporal.Focus();
temporal.Repaint();
return "Juego en el panel de SceneView";
