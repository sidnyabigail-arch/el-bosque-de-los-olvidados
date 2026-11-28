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
        [SerializeField] ComicAsset opening;
        [SerializeField] string firstScene = "Valdara";
        [SerializeField] string saveFile = "valdara_guardado.json";
        [Tooltip("Fuente del título (la de los rótulos del juego). Vacío = la del tema.")]
        [SerializeField] Font titleFont;

        VisualElement root;
        Label[] options;
        string[] actions;
        readonly PanelNavigation navigation = new PanelNavigation();
        int selected;
        bool busy;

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

            actions = HasSave ? new[] { "continuar", "nueva", "salir" } : new[] { "nueva", "salir" };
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
                case "nueva":
                    busy = true;
                    root.style.display = DisplayStyle.None;
                    comicView.Play(opening, () => SceneManager.LoadScene(firstScene), keepBlack: true);
                    break;
                case "continuar":
                    busy = true;
                    DontDestroyOnLoad(gameObject);
                    StartCoroutine(Continue());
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

        /// <summary>La partida la carga el SaveSystem de la escena de juego: se abre esa escena y se le pide.</summary>
        IEnumerator Continue()
        {
            yield return SceneManager.LoadSceneAsync(firstScene);
            // Un fotograma para que pase el Start de esta escena: Load() la recarga, y si su Start aún no ha corrido
            // gastaría aquí la posición guardada y la escena recargada arrancaría en el punto inicial.
            yield return null;
            var saves = FindAnyObjectByType<SaveSystem>();
            if (saves != null) saves.Load();
            Destroy(gameObject);
        }

        static string Name(string action) => action == "nueva" ? "Nueva partida" : action == "continuar" ? "Continuar" : "Salir";
    }
}
