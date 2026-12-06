using ElBosque.Core;
using ElBosque.Interaction;
using ElBosque.Resonance;
using UnityEngine;

namespace ElBosque.Mission
{
    /// <summary>Equivale las partidas anteriores, donde Mora entregaba un soporte distinto del fragmento.</summary>
    public sealed class ObjetosDeValdara : MonoBehaviour
    {
        [SerializeField] ItemDefinition fragmento, soporteAntiguo, cuerda, astilla;
        const string Fragmento = "valdara.fragmento_corteza";
        void Awake()
        {
            if (!GameState.TryConsume("valdara.objetos_v21")) return;
            if (AnchorNetwork.HasChoice)
            {
                if (GameState.IsConsumed(Fragmento)) Inventory.TryRemove(fragmento, 1);
                // Antes, las dos defensas nocturnas usaban el mismo identificador que el trozo del mojón.
                int nocturnas = (GameState.IsConsumed("valdara.fragmento_noche_1") ? 1 : 0)
                               + (GameState.IsConsumed("valdara.fragmento_noche_2") ? 1 : 0);
                int restos = Mathf.Min(Inventory.Count(fragmento), nocturnas);
                if (restos > 0 && Inventory.TryRemove(fragmento, restos)) Inventory.Add(astilla, restos);
                GameState.TryConsume(Fragmento);
            }
            else if (Inventory.TryRemove(soporteAntiguo, 1))
            {
                // La antigua entrega de Mora ya permitía elegir aunque se hubiera dejado el fragmento en el claro.
                if (!GameState.IsConsumed(Fragmento) || !Inventory.Has(fragmento, 1)) Inventory.Add(fragmento, 1);
                GameState.TryConsume(Fragmento);
            }
            if (GameState.IsConsumed("valdara.lote_deposito") && !GameState.Reached(RecuperarPasarela.Hito) &&
                !Inventory.Has(cuerda, 1)) Inventory.Add(cuerda, 1);
        }
    }
}
