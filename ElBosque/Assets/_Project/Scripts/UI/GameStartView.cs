using System.Collections;
using System.IO;
using ElBosque.Core;
using ElBosque.Player;
using UnityEngine;
using UnityEngine.SceneManagement;
using UnityEngine.UIElements;

namespace ElBosque.UI
{
    /// <summary>
    /// Pantalla de inicio: título, «Nueva partida» (cómic de apertura y llegada a Valdara), «Continuar» si
    /// hay una partida guardada y «Salir». Vive en la escena Inicio; entrar en Play directamente en una
    /// región sigue empezando en ella, sin pasar por aquí.
    /// </summary>
    [RequireComponent(typeof(UIDocument))]
    [DefaultExecutionOrder(200)]
    public class GameStartView : MonoBehaviour
    {
        [SerializeField] PlayerInputReader input;
        [SerializeField] ComicView comicView;
        [SerializeField] GameDatabase database;
        [SerializeField] ComicAsset opening;
        [SerializeField] string firstScene = "Valdara";
        [SerializeField] string saveFile = "valdara_guardado.json";
        [Tooltip("Fuente del título (la de los rótulos del juego). Vacío = la del tema.")]
        [SerializeField] Font titleFont;

        VisualElement root;
        Label[] options;
        Label loadStatus;
        string[] actions;
        readonly PanelNavigation navigation = new PanelNavigation();
        int selected;
        bool busy;
        AsyncOperation senderoPreparado;

        bool HasSave => File.Exists(Path.Combine(Application.persistentDataPath, saveFile));

        void OnEnable()
        {
            VisualElement document = GetComponent<UIDocument>().rootVisualElement;
            root = new VisualElement { name = "start" };
            root.style.position = Position.Absolute;
            root.style.left = 0f;
            root.style.right = 0f;
            root.style.top = 0f;
            root.style.bottom = 0f;
            root.style.backgroundColor = new Color(0.035f, 0.05f, 0.07f);
            root.style.alignItems = Align.Center;
            root.style.justifyContent = Justify.Center;
            document.Add(root);

            var title = new Label("EL BOSQUE DE LOS OLVIDADOS");
            title.style.fontSize = 84;
            title.style.unityFontStyleAndWeight = FontStyle.Bold;
            title.style.letterSpacing = 6f;
            title.style.color = new Color(0.98f, 0.93f, 0.8f);
            title.style.marginBottom = 90f;
            if (titleFont != null)
            {
                // La fuente de título ya es gruesa: sin negrita sintética y algo más pequeña para que quepa en una línea.
                title.style.unityFontDefinition = FontDefinition.FromFont(titleFont);
                title.style.unityFontStyleAndWeight = FontStyle.Normal;
                title.style.fontSize = 72;
                title.style.letterSpacing = 4f;
                title.style.textShadow = new TextShadow { offset = new Vector2(0f, 3f), blurRadius = 12f, color = new Color(0f, 0f, 0f, 0.9f) };
            }
            root.Add(title);

#if BOSQUE_PRUEBAS_PLAZA
            actions = HasSave ? new[] { "continuar", "nueva", "plaza", "salir" } : new[] { "nueva", "plaza", "salir" };
#else
            actions = HasSave ? new[] { "continuar", "nueva", "salir" } : new[] { "nueva", "salir" };
#endif
            options = new Label[actions.Length];
            for (int i = 0; i < actions.Length; i++)
            {
                int index = i;
                var option = new Label(Name(actions[i]));
                option.style.fontSize = 40;
                option.style.marginBottom = 18f;
                option.style.paddingLeft = 36f;
                option.style.paddingRight = 36f;
                option.RegisterCallback<PointerEnterEvent>(_ => Select(index));
                option.RegisterCallback<PointerDownEvent>(_ => { Select(index); Choose(); });
                options[i] = option;
                root.Add(option);
            }
            loadStatus = new Label();
            loadStatus.style.display = DisplayStyle.None;
            loadStatus.style.color = new Color(.98f, .83f, .60f);
            loadStatus.style.fontSize = 25;
            root.Add(loadStatus);
            Select(0);
        }

        void OnDisable() => root?.RemoveFromHierarchy();

        void Start() => input.SetContext(InputContext.Menu);

        void Update()
        {
            if (busy) return;
            Vector2Int step = navigation.Step(input.Navigate);
            if (step.y != 0) Select((selected + step.y + options.Length) % options.Length);
            if (input.ConfirmPressedThisFrame) Choose();
        }

        void Select(int index)
        {
            selected = index;
            for (int i = 0; i < options.Length; i++)
            {
                bool on = i == index;
                options[i].style.color = on ? new Color(0.98f, 0.8f, 0.42f) : new Color(0.8f, 0.82f, 0.82f, 0.75f);
                options[i].text = on ? $"›  {Name(actions[i])}  ‹" : Name(actions[i]);
            }
        }

        void Choose()
        {
            if (busy) return;
            switch (actions[selected])
            {
#if BOSQUE_PRUEBAS_PLAZA
                case "plaza":
                    busy = true;
                    if (!ElBosque.DevTools.PlazaTestRoutes.EnterPlaza())
                    {
                        busy = false;
                        loadStatus.text = "No se pudo abrir la plaza de pruebas.";
                        loadStatus.style.display = DisplayStyle.Flex;
                    }
                    break;
#endif
                case "nueva":
                    busy = true;
                    root.style.display = DisplayStyle.None;
                    if (Application.CanStreamedLevelBeLoaded(firstScene))
                    {
                        senderoPreparado = SceneManager.LoadSceneAsync(firstScene);
                        if (senderoPreparado != null) senderoPreparado.allowSceneActivation = false;
                    }
                    comicView.Play(opening, () => StartCoroutine(CargarSendero()));
                    break;
                case "continuar":
                    busy = true;
                    string path = Path.Combine(Application.persistentDataPath, saveFile);
                    if (!SaveSystem.LoadFile(path, firstScene, database))
                    {
                        busy = false;
                        loadStatus.text = "No se pudo leer la partida guardada.";
                        loadStatus.style.display = DisplayStyle.Flex;
                    }
                    break;
                default:
#if UNITY_EDITOR
                    UnityEditor.EditorApplication.isPlaying = false;
#else
                    Application.Quit();
#endif
                    break;
            }
        }

        IEnumerator CargarSendero()
        {
            root.style.display = DisplayStyle.Flex;
            foreach (var option in options) option.style.display = DisplayStyle.None;
            loadStatus.text = "Cargando el sendero de Valdara…";
            loadStatus.style.display = DisplayStyle.Flex;
            // Pintar el aviso antes de que la activación de la escena ocupe el hilo de Unity.
            yield return null;
            yield return new WaitForEndOfFrame();
            if (senderoPreparado != null)
            {
                database.RecordTravelKeepsakes();
                senderoPreparado.allowSceneActivation = true;
                yield return senderoPreparado;
                yield break;
            }
            foreach (var option in options) option.style.display = DisplayStyle.Flex;
            loadStatus.text = "No se ha podido abrir el sendero de Valdara.";
            busy = false;
        }

        void OnDestroy()
        {
            // Si se cierra la escena de título desde el Editor, se libera la cola de cargas pendientes.
            if (senderoPreparado != null && !senderoPreparado.isDone)
                senderoPreparado.allowSceneActivation = true;
        }

        static string Name(string action) => action switch
        {
            "nueva" => "Nueva partida",
            "continuar" => "Continuar",
#if BOSQUE_PRUEBAS_PLAZA
            "plaza" => "Plaza de pruebas",
#endif
            _ => "Salir"
        };
    }
}
