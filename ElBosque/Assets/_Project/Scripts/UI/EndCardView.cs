using ElBosque.Core;
using ElBosque.Mission;
using ElBosque.Player;
using ElBosque.Resonance;
using UnityEngine;
using UnityEngine.UIElements;

namespace ElBosque.UI
{
    /// <summary>
    /// Pantalla final de la vista previa (§9.7, paso 14): resume las consecuencias de lo que hizo el
    /// jugador sin revelar al Conservador, con el tiempo jugado. Se muestra una vez; después se puede
    /// seguir explorando.
    /// </summary>
    [RequireComponent(typeof(UIDocument))]
    [DefaultExecutionOrder(200)]
    public class EndCardView : MonoBehaviour
    {
        const string Hidden = "hidden";
        string SeenEvent => endFlag switch
        {
            "protagonista_registrado" => "fin/registro_visto",
            "refugio_entregado" => "fin/refugio_visto",
            "biblioteca_concluida" => "fin/biblioteca_vista",
            _ => "fin/visto"
        };

        [SerializeField] PlayerInputReader input;
        [SerializeField] string endFlag = "fin_vista_previa";
        [SerializeField] string ribbonFlag = "prueba_cinta_preservada";

        VisualElement panel;
        VisualElement lines;
        Label time;
        Label confirmKey;

        public bool IsOpen { get; private set; }

        void OnEnable()
        {
            VisualElement root = GetComponent<UIDocument>().rootVisualElement;
            panel = root.Q("endCard");
            lines = root.Q("endLines");
            time = root.Q<Label>("endTime");
            confirmKey = root.Q<Label>("endConfirmKey");
        }

        void Update()
        {
            if (!IsOpen)
            {
                if (GameState.HasFlag(endFlag) && !GameState.IsConsumed(SeenEvent) && input.IsGameplay
                    && !Cutscene.AnyPlaying && !Cinematics.Playing) Open();
                return;
            }
            if (input.ConfirmPressedThisFrame || input.CancelPressedThisFrame) Close();
        }

        void Open()
        {
            IsOpen = true;
            GameState.TryConsume(SeenEvent);
            input.SetContext(InputContext.Menu);
            lines.Clear();
            AnchorSite chosen = AnchorNetwork.Chosen;
            if (chosen != null) Add($"Protegiste el {chosen.Label} y resistió la noche.");
            if (GameState.HasFlag(ribbonFlag)) Add("La cinta de Pip conservó su firma en la caja de testigos: nadie pudo borrarla.");
            Add("Pip y Elio siguen vivos, en un refugio al este. El molino recuerda el camino.");
            if (endFlag == "protagonista_registrado")
            {
                panel.Q<Label>(className: "inspection__title").text = "Tu cuaderno está enlazado";
                Add("Mora, Brumo y Lira reconocieron la casa de Pip. Su contorno volvió un instante al solar.");
                Add("Tu anotación quedó enlazada con la caja y la campanilla. Puedes volver a leerla en el atril. Lira tiene otra hoja para comparar con tu carta.");
            }
            else Add(endFlag == "refugio_entregado" ? "La ficha guardada con Lira demuestra que llegaron víveres al refugio de mantenimiento. Mora ha visto la prueba." : endFlag == "biblioteca_concluida"
                ? "Con Lira encontraste el nombre de Elio, el sector este y la torre de campanas en el registro anterior."
                : "Nara sigue sin aparecer. La torre de campanas espera.");
            time.text = $"Tiempo jugado: {RouteProgress.Format(RouteProgress.PlaySeconds)}";
            confirmKey.text = input.ConfirmGlyph;
            panel.RemoveFromClassList(Hidden);
            Debug.Log($"[El Bosque] Fin de la vista previa en {RouteProgress.Format(RouteProgress.PlaySeconds)}");
        }

        void Add(string text)
        {
            var line = new Label(text);
            line.AddToClassList("end-card__line");
            line.pickingMode = PickingMode.Ignore;
            lines.Add(line);
        }

        void Close()
        {
            IsOpen = false;
            panel.AddToClassList(Hidden);
            input.SetContext(InputContext.Exploration);
        }
    }
}
