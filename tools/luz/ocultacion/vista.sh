# Hay configuraciones de escritorio sin pestaña Game. La vista temporal se cierra
# al terminar incluso si la toma se interrumpe y se devuelve el foco original.
eval "$(declare -f fija_vista | sed '1s/fija_vista/vista_f0/')"
eval "$(declare -f devuelve_vista | sed '1s/devuelve_vista/devuelve_f0/')"
fija_vista(){
  vista_f0
  [[ $TOMA_VISTA == *"SIN VENTANA GAME"* ]] || return 0
  evl 'var clase=typeof(UnityEditor.EditorWindow).Assembly.GetType("UnityEditor.GameView");
    var previa=UnityEditor.EditorWindow.focusedWindow;
    UnityEditor.SessionState.SetString("LuzVivaOcultacion.Foco", previa?previa.GetEntityId().ToString():"");
    var ventana=(UnityEditor.EditorWindow)UnityEngine.ScriptableObject.CreateInstance(clase);
    ventana.titleContent=new UnityEngine.GUIContent("Luz viva · Ocultación");
    ventana.ShowUtility(); ventana.Focus();
    UnityEditor.SessionState.SetString("LuzVivaOcultacion.Vista",ventana.GetEntityId().ToString());
    return "Vista temporal creada";' 20 >&2
  vista_f0
}
devuelve_vista(){
  devuelve_f0
  evl 'var id=UnityEditor.SessionState.GetString("LuzVivaOcultacion.Vista","");
    var foco=UnityEditor.SessionState.GetString("LuzVivaOcultacion.Foco","");
    if(id=="")return "sin vista temporal";
    var ws=UnityEngine.Resources.FindObjectsOfTypeAll<UnityEditor.EditorWindow>();
    foreach(var w in ws)if(w && w.GetEntityId().ToString()==id){w.Close();break;}
    foreach(var w in ws)if(w && w.GetEntityId().ToString()==foco){w.Focus();break;}
    UnityEditor.SessionState.EraseString("LuzVivaOcultacion.Vista");
    UnityEditor.SessionState.EraseString("LuzVivaOcultacion.Foco");
    return "foco devuelto";' 15 >/dev/null
}
