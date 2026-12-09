#if UNITY_EDITOR
using System.Collections;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using ElBosque.Core;
using ElBosque.UI;
using UnityEditor;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.InputSystem.LowLevel;
using UnityEngine.UIElements;

namespace ElBosque.DevTools
{
    /// <summary>Consulta el cuaderno con dispositivos de entrada, sin modificar recursos de campaña.</summary>
    public sealed class NotebookFieldTest : RecorridoConMandoTest
    {
        static string destination;
        static int expectedWidth, expectedHeight;
        protected override string OutputFolder => destination;
        protected override string Title => "El cuaderno de campo";
        const string ObjectiveNote = "Quiero comparar el croquis de la casa de Alma con el camino que se abre junto al río.";
        const string PlaceName = "Mirador de los alisos";
        const string LongTitle = "Cuaderno del guarda de la ribera";
        readonly List<EvidenceDefinition> samples = new List<EvidenceDefinition>();
        readonly List<string> oldIds = new List<string>(), oldWhere = new List<string>(), oldPlaces = new List<string>(), oldNotes = new List<string>();
        readonly List<string> oldUnreadIds=new List<string>(), oldUnreadPlaces=new List<string>();
        Dictionary<string,EvidenceDefinition> oldEvidence;
        string oldObjective;
        Keyboard keys;
        Mouse mouse;
        NotebookView book;
        VisualElement root;
        bool prepared;
        EvidenceDefinition map, portrait;

        public static void Run(string folder, int width, int height)
        {
            destination=folder;expectedWidth=width;expectedHeight=height;
            Directory.CreateDirectory(folder);
            Launch<NotebookFieldTest>();
        }
        VisualElement Element(string name) => root.Q(name);
        string Heading => root.Q<Label>("notebookTitle").text;
        bool Visible(VisualElement element) => element!=null && element.resolvedStyle.display!=DisplayStyle.None &&
            element.worldBound.height>1 && element.worldBound.width>1;
        protected override IEnumerator Checks()
        {
            Bind();
            book=FindAnyObjectByType<NotebookView>();
            root=book.GetComponent<UIDocument>().rootVisualElement;
            var originalInput=InputSystem.settings;
            var playInput=Instantiate(originalInput);
            playInput.hideFlags=HideFlags.HideAndDontSave;
            playInput.editorInputBehaviorInPlayMode=InputSettings.EditorInputBehaviorInPlayMode.AllDeviceInputAlwaysGoesToGameView;
            playInput.backgroundBehavior=InputSettings.BackgroundBehavior.IgnoreFocus;
            InputSystem.settings=playInput;
            keys=InputSystem.AddDevice<Keyboard>();
            mouse=InputSystem.AddDevice<Mouse>();
            InputSystem.EnableDevice(keys);
            InputSystem.EnableDevice(mouse);
            InputSystem.EnableDevice(Pad);
            var serializedReader=new SerializedObject(Reader);
            var actionAsset=(InputActionAsset)serializedReader.FindProperty("actions").objectReferenceValue;
            var notebookAction=actionAsset.FindAction("Player/Notebook",true);
            void Trace(InputAction.CallbackContext ctx) => Log("Acción de cuaderno · "+ctx.phase+" · "+ctx.control.path);
            notebookAction.started+=Trace;
            notebookAction.performed+=Trace;
            try
            {
                if(!Check(Screen.width==expectedWidth && Screen.height==expectedHeight,"Vista de juego "+Screen.width+" × "+Screen.height)) yield break;
                // Abrimos primero. El guardado normal espera al salir del menú. Restauramos las
                // entradas originales antes de abandonar la escena y jamás pedimos un guardado.
                yield return WaitFor(()=>Reader.IsGameplay && director.IsCameraSafe && !director.CinematicActive && !talk.IsRunning,8);
                Log("Contexto al abrir · "+Reader.Context+" · cámara "+director.Target+" · voz "+talk.Speaker+" · controles "+keys.enabled+" · cuaderno "+book.isActiveAndEnabled);
                yield return KeyPress(Key.Tab);
                if(!Check(book.IsOpen && book.Tab==0,"Tab abre el cuaderno en Objetivo · abierta "+book.IsOpen+
                    ", pestaña "+book.Tab+", contexto "+Reader.Context+", dispositivo "+Reader.LastDevice+", cámara "+director.IsCameraSafe+
                    ", combate "+director.CombatActive+", conversación "+talk.IsRunning+", acción "+notebookAction.enabled+", teclado "+keys.enabled))
                {
                    yield return KeyPress(Key.F);
                    if(!book.IsOpen) yield return Press(GamepadButton.Select);
                    if(!book.IsOpen){Stop("El mando tampoco abre el cuaderno");yield break;}
                }
                yield return PrepareShortIndex();
                PreparePages();
                yield return Frames(5);
                var index=root.Q<ScrollView>("notebookIndexScroll");
                var reading=root.Q<ScrollView>("notebookReading");
                if(!Check(index!=null && reading!=null && Element("notebookReadMore")!=null,"El índice y la ficha tienen desplazamiento independiente")) yield break;
                yield return Photo("01-objetivo");
                Check(!string.IsNullOrWhiteSpace(Notebook.Objective) && root.Q<Label>("notebookText").text.Contains(Notebook.Objective), "Objetivo presenta la indicación vigente de la partida");
                yield return Press(GamepadButton.DpadRight);
                if(!Check(book.Tab==1,"La cruceta abre Pruebas")) yield break;
                if(!Check(Notebook.Entries.Count>=30 && Notebook.Places.Count>=26,"Índice largo · "+Notebook.Entries.Count+" pruebas y "+Notebook.Places.Count+" lugares")) yield break;
                var rows=Element("notebookList");
                var marked=rows.Query<TextElement>().ToList().Count(e=>e.text!=null && e.text.Contains("Sin leer") && Visible(e));
                Check(marked>0,"Las pruebas recientes tienen distintivo Sin leer · "+marked);
                var firstTitle=Notebook.Entries[0].Evidence.Title;
                Check(Heading==firstTitle,"Pruebas empieza por su primera ficha");
                yield return Press(GamepadButton.DpadUp);
                yield return WaitFor(()=>Heading==LongTitle && RowOnScreen(index,LongTitle),1.3f);
                Check(Heading==LongTitle && index.scrollOffset.y>0 && RowOnScreen(index,LongTitle),
                    "Arriba desde la primera ficha trae la última a la vista");
                yield return Press(GamepadButton.DpadDown);
                yield return WaitFor(()=>Heading==firstTitle && RowOnScreen(index,firstTitle),1.3f);
                Check(Heading==firstTitle && RowOnScreen(index,firstTitle),"Abajo desde la última ficha trae la primera a la vista");
                yield return SelectEvidence(map.Title,true);
                if(blocked) yield break;
                var source=root.Q<Label>("notebookMeta").text;
                var mapEntry=Notebook.Entries.First(entry=>entry.Evidence==map);
                Check(source.Contains(mapEntry.Where) && source.Contains(EvidenceDefinition.Describe(map.Provenance)),
                    "La ficha conserva el origen y la procedencia del croquis");
                CheckRoundTrip();
                yield return Photo("02-pruebas-croquis");
                yield return Zoom(map,"03-zoom-croquis",true);
                if(blocked) yield break;
                yield return SelectEvidence(portrait.Title,false);
                if(blocked) yield break;
                yield return Zoom(portrait,"04-zoom-foto",false);
                if(blocked) yield break;

                yield return SelectEvidence(LongTitle,true);
                if(blocked) yield break;
                var row=rows.Query<TextElement>().ToList().FirstOrDefault(item=>item.text==LongTitle);
                yield return WaitFor(()=>IndexVisible(index,row),1.3f);
                var viewport=index.contentViewport.worldBound;
                Log("Medición del índice · fila "+(row==null?"ausente":row.worldBound.ToString())+" · ventana "+viewport+
                    " · contenido "+rows.worldBound+" · desplazamiento "+index.scrollOffset.y+" de "+index.verticalScroller.highValue+
                    " · altura del cuaderno "+Element("notebook").worldBound.height);
                Check(index.scrollOffset.y>0 && IndexVisible(index,row),
                          "El índice lleva su última entrada a la vista · desplazamiento "+index.scrollOffset.y.ToString("F0"));
                Check(Visible(Element("notebookReadMore")), "La ficha extensa ofrece Leer");
                var body=root.Q<Label>("notebookText");
                Check(body.text.Contains("Última anotación"),"La ficha contiene hasta la última anotación");
                CheckCover("índice largo");
                yield return Photo("05-indice-largo");
                yield return KeyPress(Key.Enter);
                float initial=reading.scrollOffset.y;
                for(int n=0;n<16 && reading.scrollOffset.y<=initial+30;n++)
                    yield return Press(GamepadButton.DpadDown);
                Check(Heading==LongTitle && reading.scrollOffset.y>initial+30 && book.Tab==1,
                    "Leer desplaza el texto sin cambiar de ficha · "+reading.scrollOffset.y.ToString("F0")+
                    " de "+reading.verticalScroller.highValue.ToString("F0"));
                yield return Photo("06-ficha-en-lectura");
                yield return KeyPress(Key.Escape);
                if(!Check(book.IsOpen && book.Tab==1 && Heading==LongTitle,"Escape vuelve al índice conservando la ficha")) yield break;
                yield return KeyPress(Key.RightArrow);
                if(!Check(book.Tab==2,"Flecha derecha abre Lugares")) yield break;
                for(int n=0;n<Notebook.Places.Count+1 && book.OpenPlaceName!=PlaceName;n++)
                    yield return KeyPress(Key.DownArrow);
                if(!Check(book.OpenPlaceName==PlaceName,"Las flechas seleccionan una entrada avanzada de Lugares"))yield break;
                yield return Photo("07-lugares");
                yield return Click(Element("tabObjective"));
                if(!Check(book.Tab==0,"Un clic real sobre Objetivo cambia de pestaña"))yield break;
                Notebook.NotePlace(PlaceName,"La nota recibió una segunda observación de la orilla.");
                Check(Notebook.IsUnread(Notebook.Places.First(p=>p.Name==PlaceName)), "Actualizar un lugar ya leído lo marca de nuevo");
                yield return Click(Element("lastEvidence"));
                if(!Check(book.Tab==1 && Heading==LongTitle,"El clic en Última prueba abre la ficha correspondiente"))yield break;
                yield return Click(Element("tabObjective"));
                yield return Click(Element("tabEvidence"));
                if(!Check(book.Tab==1,"Un clic real sobre Pruebas cambia de pestaña"))yield break;
                var first=Element("notebookList").Query<TextElement>().ToList()
                    .FirstOrDefault(e=>e.text==portrait.Title && IndexVisible(index,e));
                if(first!=null)
                {
                    yield return Click(first);
                    Check(Heading==portrait.Title,"Un clic selecciona la fotografía en el índice");
                    yield return Click(Element("notebookIllustration"));
                    Check(Visible(Element("notebookZoom")),"Clicar la fotografía la amplía");
                    yield return Click(Element("notebookZoomImage"));
                    Check(!Visible(Element("notebookZoom")),"Clicar la fotografía ampliada vuelve a la ficha");
                }
                else Check(false,"La fotografía tiene una fila visible para seleccionar con el ratón");
                ExportImport(false);
                Check(!Notebook.HasUnreadEvidence && !Notebook.HasUnreadPlaces,
                      "Una partida anterior sin campos de lectura considera conocidas sus entradas");
                RestorePages();
                yield return Press(GamepadButton.Select);
                if(!Check(!book.IsOpen && Reader.IsGameplay,"Select cierra el cuaderno y devuelve el control"))yield break;
                yield return Press(GamepadButton.Select);
                if(!Check(book.IsOpen,"Select vuelve a abrir el cuaderno"))yield break;
                yield return KeyPress(Key.F);
                Check(!book.IsOpen && Reader.IsGameplay,"F cierra el cuaderno abierto con el mando");
            }
            finally
            {
                RestorePages();
                notebookAction.started-=Trace;
                notebookAction.performed-=Trace;
                if(keys!=null && keys.added) InputSystem.RemoveDevice(keys);
                if(mouse!=null && mouse.added) InputSystem.RemoveDevice(mouse);
                InputSystem.settings=originalInput;
                Destroy(playInput);
                foreach(var sample in samples) if(sample) Destroy(sample);
            }
        }
        static bool IndexVisible(ScrollView s,VisualElement e) => e!=null && s.contentViewport.worldBound.Contains(e.worldBound.center);
        bool RowOnScreen(ScrollView index,string heading) =>
            Element("notebookList").Query<TextElement>().ToList().Any(item=>item.text==heading && IndexVisible(index,item));
        void CheckCover(string size)
        {
            var cover=Element("notebookBook").worldBound;
            var footer=Element("notebookControls").parent;
            var page=Element("notebookFolio");
            var close=Element("notebookClose");
            bool Fits(VisualElement element)
            {
                var bounds=element.worldBound;
                return Visible(element) && bounds.xMin>=cover.xMin-.5f && bounds.xMax<=cover.xMax+.5f &&
                    bounds.yMin>=cover.yMin-.5f && bounds.yMax<=cover.yMax+.5f;
            }
            Log("Cubierta "+size+" · "+cover+" · pie "+footer.worldBound+" · folio "+page.worldBound+" · cierre "+close.worldBound);
            Check(Fits(footer) && Fits(page) && Fits(close),"Pie, folio y cierre dentro de la cubierta · "+size);
            Check(Visible(Element("notebookPadKey")) && !Visible(Element("notebookCloseKey")),
                "El cierre muestra el botón de dos rectángulos al usar mando · "+size);
        }
        IEnumerator KeyPress(Key k)
        {
            InputSystem.QueueStateEvent(keys,new KeyboardState(k));yield return Frames(2);
            InputSystem.QueueStateEvent(keys,new KeyboardState());yield return Frames(2);
        }
        IEnumerator Click(VisualElement element)
        {
            if(element==null) { Stop("Falta el destino del clic");yield break; }
            string name=element.name;
            bool Positioned()
            {
                if(!string.IsNullOrEmpty(name)) element=Element(name);
                return element!=null && element.panel!=null && Visible(element) && float.IsFinite(element.worldBound.center.x)
                    && float.IsFinite(element.worldBound.center.y);
            }
            yield return WaitFor(Positioned,1.5f);
            if(!Positioned()) { Stop("El destino del clic no recibió geometría · "+name);yield break; }
            var min=RuntimePanelUtils.ScreenToPanel(root.panel,Vector2.zero);
            var max=RuntimePanelUtils.ScreenToPanel(root.panel,new Vector2(Screen.width,Screen.height));
            var at=element.worldBound.center;
            var xy=new Vector2((at.x-min.x)/(max.x-min.x)*Screen.width, Screen.height-(at.y-min.y)/(max.y-min.y)*Screen.height);
            var panel=root.panel.visualTree;
            void Down(PointerDownEvent e)=>Log("Ratón presiona · "+e.target+" · "+e.position);
            void Up(PointerUpEvent e)=>Log("Ratón suelta · "+e.target+" · "+e.position);
            void Hit(ClickEvent e)=>Log("Ratón pulsa · "+e.target+" · "+e.position);
            panel.RegisterCallback<PointerDownEvent>(Down,TrickleDown.TrickleDown);
            panel.RegisterCallback<PointerUpEvent>(Up,TrickleDown.TrickleDown);
            panel.RegisterCallback<ClickEvent>(Hit,TrickleDown.TrickleDown);
            try
            {
                Log("Objetivo del ratón · "+element.name+" · panel "+at+" · pantalla "+xy+" · elegible "+root.panel.Pick(at));
                InputSystem.QueueStateEvent(mouse,new MouseState {position=xy});yield return Frames(3);
                var down=new MouseState {position=xy}.WithButton(UnityEngine.InputSystem.LowLevel.MouseButton.Left);
                InputSystem.QueueStateEvent(mouse,down);yield return Frames(3);
                InputSystem.QueueStateEvent(mouse,new MouseState {position=xy});yield return Frames(4);
            }
            finally
            {
                panel.UnregisterCallback<PointerDownEvent>(Down,TrickleDown.TrickleDown);
                panel.UnregisterCallback<PointerUpEvent>(Up,TrickleDown.TrickleDown);
                panel.UnregisterCallback<ClickEvent>(Hit,TrickleDown.TrickleDown);
            }
        }
        IEnumerator SelectEvidence(string title,bool gamepad)
        {
            for(int i=0;i<=Notebook.Entries.Count && Heading!=title;i++)
            {
                var order=Notebook.Entries.Select(e=>e.Evidence.Title).ToList();
                bool up=order.IndexOf(title)<order.IndexOf(Heading);
                if(gamepad) yield return Press(up?GamepadButton.DpadUp:GamepadButton.DpadDown);
                else yield return KeyPress(up?Key.UpArrow:Key.DownArrow);
            }
            if(Heading!=title) {Stop("No se encuentra la ficha con la navegación normal · "+title);yield break;}
            yield return Frames(3);
            var folio=Element("notebookFolio") as TextElement;
            Check(folio!=null && !string.IsNullOrWhiteSpace(folio.text),"El folio identifica la selección · "+title);
        }
        IEnumerator Zoom(EvidenceDefinition evidence,string picture,bool gamepad)
        {
            var image=root.Q<Image>("notebookIllustration");
            if(!Check(image!=null && image.image==evidence.Illustration && image.image!=null,"La miniatura usa la ilustración original · "+evidence.Title)) {blocked=true;yield break;}
            if(gamepad) yield return Press(GamepadButton.South);else yield return KeyPress(Key.Enter);
            yield return Frames(4);
            var zoom=Element("notebookZoom");
            bool needsReading=!Visible(zoom) && Visible(Element("notebookReadMore"));
            if(needsReading)
            {
                if(gamepad) yield return Press(GamepadButton.South); else yield return KeyPress(Key.Enter);
                yield return Frames(4);
            }
            var large=root.Q<Image>("notebookZoomImage");
            if(!Check(Visible(zoom) && large!=null && large.image==evidence.Illustration && large.worldBound.width>image.worldBound.width,
                 "La ampliación abre la imagen correcta · "+evidence.Title)){blocked=true;yield break;}
            yield return Photo(picture);
            if(gamepad) yield return Press(GamepadButton.East);else yield return KeyPress(Key.Escape);
            yield return Frames(4);
            if(!Check(book.IsOpen && !Visible(zoom) && Heading==evidence.Title,"Volver conserva pestaña y ficha · "+evidence.Title))blocked=true;
            if(needsReading) { if(gamepad) yield return Press(GamepadButton.East); else yield return KeyPress(Key.Escape); }
        }
        IEnumerator PrepareShortIndex()
        {
            oldObjective=Notebook.Objective;
            oldEvidence=Notebook.Entries.Select(e=>e.Evidence).GroupBy(e=>e.Id).ToDictionary(g=>g.Key,g=>g.First());
            Notebook.Export(oldIds,oldWhere,oldPlaces,oldNotes,oldUnreadIds,oldUnreadPlaces);
            prepared=true;
            if (string.IsNullOrWhiteSpace(Notebook.Objective)) Notebook.SetObjective(ObjectiveNote);
            map=AssetDatabase.LoadAssetAtPath<EvidenceDefinition>("Assets/_Project/Data/Evidence/CroquisCasaAlma.asset");
            portrait=AssetDatabase.LoadAssetAtPath<EvidenceDefinition>("Assets/_Project/Data/Evidence/Fotografia.asset");
            Notebook.Record(map,"Guardado al salir de casa");Notebook.Record(portrait,"Encontrada junto al sobre de Alma");
            yield return Press(GamepadButton.DpadRight);
            yield return SelectEvidence(map.Title,true);
            CheckCover("índice corto");
            yield return Photo("00-fichas-reales");
            yield return Press(GamepadButton.DpadLeft);
        }
        void ExportImport(bool withReadState)
        {
            var ids=new List<string>();var where=new List<string>();var places=new List<string>();var notes=new List<string>();
            var unread=new List<string>();var unreadPlaces=new List<string>();
            var catalog=Notebook.Entries.Select(e=>e.Evidence).GroupBy(e=>e.Id).ToDictionary(g=>g.Key,g=>g.First());
            Notebook.Export(ids,where,places,notes,unread,unreadPlaces);
            Notebook.Import(ids,where,Notebook.Objective,places,notes,id=>catalog[id],withReadState?unread:null,withReadState?unreadPlaces:null);
        }
        void CheckRoundTrip()
        {
            bool priorRead=!Notebook.IsUnread(map), priorUnopened=Notebook.IsUnread(samples[25]);
            ExportImport(true);
            Check(priorRead && !Notebook.IsUnread(map),"Exportar e importar conserva la lectura del croquis");
            Check(priorUnopened && Notebook.IsUnread(samples[25]),"Exportar e importar conserva una prueba que todavía nadie abrió");
        }
        void PreparePages()
        {
            string[] regions={"El vado","El huerto","La cuesta","La cantera","El campanario","La galería","El mirador"};
            string[] keepsakes={"La señal de tiza","El recibo de madera","La cuerda de medir","La copia del sello"};
            for(int i=0;i<28;i++)
            {
                string name=i==27 ? LongTitle : keepsakes[i/7]+" · "+regions[i%7];
                var evidence=ScriptableObject.CreateInstance<EvidenceDefinition>();
                evidence.hideFlags=HideFlags.DontSave;samples.Add(evidence);
                var record=new SerializedObject(evidence);
                record.FindProperty("id").stringValue="prueba_temporal_cuaderno_"+i;
                record.FindProperty("title").stringValue=name;
                record.FindProperty("description").stringValue=i==27 ? string.Join("\n\n",Enumerable.Range(1,20).Select(n=>
                    "Apunte "+n+". Al caer la tarde recorrí la ribera con las dos marcas del puente a la vista. Anoté en qué piedra resonó la campanilla y pedí a quien estaba en la orilla que lo confirmara con su firma."))+"\n\nÚltima anotación: el farol de la orilla sigue encendido." : "El registro conserva las marcas hechas a mano por quienes visitaron este lugar.";
                record.FindProperty("provenance").enumValueIndex=i%3;
                record.ApplyModifiedPropertiesWithoutUndo();
                Notebook.Record(evidence,regions[i%7]);
                Notebook.NotePlace(i==27?PlaceName:regions[i%7]+" · "+new[]{"sendero","orilla","puente","terraza"}[i/7],
                                   i==27?"Las hendiduras en la baranda señalan el nivel que alcanzó el río en primavera.":"La libreta guarda el lugar donde coincidieron ambas señales.");
            }
        }
        void RestorePages()
        {
            if(!prepared) return;
            prepared=false;
            Notebook.Import(oldIds,oldWhere,oldObjective,oldPlaces,oldNotes,id=>oldEvidence.TryGetValue(id,out var e)?e:null,oldUnreadIds,oldUnreadPlaces);
        }
    }
}
#endif
