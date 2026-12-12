using System.Collections.Generic;
using ElBosque.Core;
using ElBosque.Dialogue;
using UnityEngine;

namespace ElBosque.Mission
{
    /// <summary>
    /// Diálogos de la misión opcional del puesto de flores de Pip. Se construyen en ejecución
    /// (ScriptableObject.CreateInstance, igual que las páginas de VillageCrisis) y se cachean.
    /// Cada línea lleva su hablante: Pip, Elio o «Tú» (el protagonista no tiene nombre).
    /// Quien los lanza llama a PuestoDePip.Aceptar() / CerrarHistoria() al terminar; aquí no se marca nada.
    /// </summary>
    public static class PuestoDePipDialogos
    {
        public const string Hablante = "Pip";

        // Mismas claves que PuestoDePip (contrato); se repiten para no depender del orden de compilación.
        const string Reparado = "pip_puesto.reparado";
        const string LugarClave = "pip_puesto.lugar";

        static readonly Dictionary<string, DialogueAsset> cache = new Dictionary<string, DialogueAsset>();

        /// <summary>Pip, en su rincón del altillo, pide ayuda para volver a montar el puesto.</summary>
        public const string AceptaOferta = "aceptar";
        public static DialogueAsset Oferta()
        {
            var oferta = Obtener("oferta", () => new[]
            {
                L("Pip", "¡Has venido! ¿Te acuerdas de mi puesto de flores? Se quedó volcado y estropeado cuando nos fuimos."),
                L("Pip", "Lo dejamos en el patio de casa. Las cajas están torcidas y los botes por el suelo."),
                L("Elio", "Es su orgullo, aunque no lo diga. Lleva días hablando de flores."),
                L("Pip", "¿Me ayudas a montarlo otra vez? Primero hay que levantar el puesto viejo.")
            });
            var inicio = oferta.Nodes[0];
            if (inicio.choices.Count == 0)
            {
                inicio.focusFirstChoice = true;
                inicio.choices.Add(new DialogueChoice { text = "Te ayudo", target = AceptaOferta });
                inicio.choices.Add(new DialogueChoice { text = "Vuelvo más tarde" });
                var acepta = new DialogueNode { id = AceptaOferta };
                acepta.lines.Add(L("Pip", "Después eliges tú. Marqué un sitio junto al pozo y otro al lado del mercado. ¡Déjame este ramo en el mostrador!"));
                acepta.lines.Add(L("Tú", "Dame el ramo. Cuando lo tenga listo, vuelvo a buscarte."));
                oferta.Nodes.Add(acepta);
            }
            return oferta;
        }

        /// <summary>Una línea breve según lo que falte (puesto sin arreglar, sin lugar, ya colocado).</summary>
        public static DialogueAsset Recordatorio()
        {
            if (GameState.GetValue(LugarClave, 0) > 0)
                return Obtener("recordatorio_colocado", () => new[]
                {
                    L("Pip", "¡El puesto ya está en su sitio! Ven, que quiero contarte una cosa."),
                    L("Pip", "Habla conmigo otra vez y te lo cuento con calma."),
                    L("Pip", "Las flores ya tienen casa.")
                });
            if (GameState.Reached(Reparado))
                return Obtener("recordatorio_lugar", () => new[]
                {
                    L("Pip", "¡Qué bien quedó el puesto, ya está derecho!"),
                    L("Pip", "Ahora falta elegir el sitio. Hay dos marcas: ve a verlas."),
                    L("Pip", "Escoge la que más te guste; a mí me valen las dos.")
                });
            return Obtener("recordatorio_reparar", () => new[]
            {
                L("Pip", "¿Has pasado por el patio de casa? El puesto sigue volcado junto a las cajas."),
                L("Pip", "Hay que enderezarlo primero. Después tú eliges dónde ponerlo."),
                L("Pip", "¡Sin prisa! Las flores esperan.")
            });
        }

        /// <summary>Pip cierra su historia. lugar 1|2; la cinta violeta nunca se mueve.</summary>
        public static DialogueAsset Cierre(bool cintaDevuelta, int lugar)
        {
            string sitio = NombreDeLugar(lugar);
            return Obtener("cierre_" + (cintaDevuelta ? "devuelta" : "anudada") + "_" + sitio, () =>
            {
                var lines = new List<DialogueLine>
                {
                    L("Pip", "¡Ya tengo puesto otra vez! Y en «" + sitio + "», el sitio que elegiste."),
                    L("Pip", "Gracias por levantarlo conmigo. Sin ti seguiría con las cajas por el suelo."),
                    L("Tú", "Te ha quedado muy bonito."),
                    L("Elio", "Ya está atando ramos a todo el que pasa. Yo solo hago los nudos.")
                };
                if (cintaDevuelta)
                {
                    lines.Add(L("Pip", "Mi cinta violeta la llevo yo, aquí en la muñeca. Para el puesto he atado una nueva."));
                    lines.Add(L("Pip", "Así hay una para mí y otra para quien se pare a mirar. ¡Siempre habrá un ramo para ti!"));
                }
                else
                {
                    lines.Add(L("Pip", "La violeta sigue en el poste del pozo, donde la dejamos. Ahí está bien: no la toco."));
                    lines.Add(L("Pip", "Para el puesto corté una cinta nueva del carrete. ¡Siempre habrá un ramo para ti!"));
                }
                return lines.ToArray();
            });
        }

        static string NombreDeLugar(int lugar)
        {
            var lugares = PuestoDePipArte.Lugares;
            if (lugares == null || lugares.Length == 0) return "su nuevo sitio";
            return lugares[Mathf.Clamp(lugar, 1, lugares.Length) - 1].nombre;
        }

        static DialogueLine L(string hablante, string texto) => new DialogueLine { speaker = hablante, text = texto };

        static DialogueAsset Obtener(string clave, System.Func<DialogueLine[]> lineas)
        {
            if (cache.TryGetValue(clave, out var guardado) && guardado) return guardado;
            var asset = ScriptableObject.CreateInstance<DialogueAsset>();
            asset.name = "Pip · puesto · " + clave;
            asset.hideFlags |= HideFlags.DontUnloadUnusedAsset;
            var nodo = new DialogueNode { id = "inicio" };
            nodo.lines.AddRange(lineas());
            asset.Nodes.Add(nodo);
            cache[clave] = asset;
            return asset;
        }
    }
}
