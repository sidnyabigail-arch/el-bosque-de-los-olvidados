using ElBosque.Dialogue;
using ElBosque.Mission;

namespace ElBosque.EditorTools
{
    /// <summary>
    /// Diálogos del final (C12.01–C13.04 y E01–E03). Los escriben los constructores de la campaña del Corazón
    /// (SandboxBuilder.CorazonCampana*.cs): si se cambia un texto aquí, se vuelve a aplicar con sus menús. El protagonista se
    /// rotula «Tú». Las líneas literales del guion van tal cual; el resto sigue las voces del §5 del informe de guion.
    /// </summary>
    public static partial class SandboxBuilder
    {
        static DialogueAsset FinalAsamblea() => Dialogue("Final_Asamblea",
            Node("inicio", lines: new[]
            {
                Line("Nara", "Lo que has traído lo puede comprobar cualquiera. Por eso estamos todos aquí."),
                Line("Nara", "Si devolvemos el pacto, los ecos que solo repiten se apagarán. Llevan años gastando lo que sostiene a los demás."),
                Line("Nara", "Quien se reconozca a sí mismo, aunque lo haya rehecho el archivo, conserva su nombre. Eso no lo decide nadie por él."),
                Line("Elio", "¿Qué pasará con mi casa si me voy?"),
                Line("Mora", "Seguirá en mi mapa. Con tu nombre en la puerta."),
                Line("Pip", "¡El camino de fuera está abierto! Por ahí se sale. Y por ahí se vuelve."),
                Line("Nara", "Nadie tiene que contestar ahora. Cada portavoz decide por los suyos, y quien necesite tiempo lo tendrá."),
                Line("Tú", "Iré a escucharlos."),
            }));

        static DialogueAsset FinalPortavoz(int i)
        {
            string flag = HeartJourney.Decision(i);
            switch (i)
            {
                case 0:
                    return Dialogue("Final_Portavoz_Mora",
                        Node("inicio", next: "menu", lines: new[]
                        {
                            Line("", "Llevo semanas borrando caminos de mi mapa y volviéndolos a dibujar. Se me gasta antes el lápiz que la paciencia."),
                        }),
                        Node("menu", choices: new[]
                        {
                            Choice("¿Qué te preocupa?", "miedo"),
                            Choice("¿Qué decides?", "decide"),
                        }),
                        Node("miedo", next: "menu", lines: new[]
                        {
                            Line("", "Que el mapa diga una cosa y el camino otra, y que nadie pueda corregir ninguno de los dos."),
                        }),
                        Node("decide", setFlag: flag, lines: new[]
                        {
                            Line("", "Quiero caminos que puedan cambiar. Y poder medirlos cuando cambien."),
                            Line("", "El puesto de mapas entra. El ancla de los caminos la sostenemos entre todos.", "Senalar"),
                            Line("", "Cuando hayas oído a los demás, recoge las mechas en la plaza. Cada luz tendrá su puesto."),
                        }));
                case 1:
                    return Dialogue("Final_Portavoz_Brumo",
                        Node("inicio", next: "menu", lines: new[]
                        {
                            Line("", "Casa que nadie habita se cae antes que la vieja. Eso lo sabe cualquier carpintero."),
                        }),
                        Node("menu", choices: new[]
                        {
                            Choice("¿Y la gente de la casa comunal?", "familias"),
                            Choice("¿Qué decides?", "decide"),
                        }),
                        Node("familias", next: "menu", lines: new[]
                        {
                            Line("", "Ahí dentro hay familias que todavía no saben ni qué recuerdan. A esas no les voy a pedir que firmen nada."),
                        }),
                        Node("decide", setFlag: flag, lines: new[]
                        {
                            Line("", "Quiero casas para los que están vivos. Para los que se quedan y para los que aún no saben si se quedan."),
                            Line("", "La casa comunal se queda abierta como refugio mientras lo piensan. Yo la mantengo en pie. Eso sí sé hacerlo."),
                        }));
                case 2:
                    return Dialogue("Final_Portavoz_Lira",
                        Node("inicio", next: "menu", lines: new[]
                        {
                            Line("", "He anotado cada cambio de los registros. Bueno: cada cambio que noté. No es lo mismo."),
                        }),
                        Node("menu", choices: new[]
                        {
                            Choice("¿Qué te preocupa?", "miedo"),
                            Choice("¿Qué decides?", "decide"),
                        }),
                        Node("miedo", next: "menu", lines: new[]
                        {
                            Line("", "Que alguien vuelva, no coincida con su ficha y corrijan a la persona en vez de la ficha. Eso ya ha pasado aquí. Creo."),
                        }),
                        Node("decide", setFlag: flag, lines: new[]
                        {
                            Line("", "Quiero registros que no sustituyan a nadie. Si una ficha y una persona no coinciden, se corrige la ficha."),
                            Line("", "La biblioteca entra con esa condición. Sostendremos el ancla de los registros."),
                        }));
                default:
                    return Dialogue("Final_Portavoz_Timo",
                        Node("inicio", next: "menu", lines: new[]
                        {
                            Line("", "¿Has visto el camino de fuera? ¡Aguanta! Lo he medido con la carretilla dos veces. Bueno, una y media."),
                        }),
                        Node("menu", choices: new[]
                        {
                            Choice("¿Quién quiere salir?", "salir"),
                            Choice("¿Qué decides?", "decide"),
                        }),
                        Node("salir", next: "menu", lines: new[]
                        {
                            Line("", "Los del taller del este y dos familias del puente. No quieren firmar nada todavía. Quieren ver qué hay fuera."),
                        }),
                        Node("decide", setFlag: flag, lines: new[]
                        {
                            Line("", "Quiero poder irme y volver. Sin que nadie tenga que quedarse quieto para que lo demás exista."),
                            Line("", "Yo los llevo por el camino de fuera. Y si quieren volver, los traigo. Eso también es decidir."),
                        }));
            }
        }

        static DialogueAsset FinalNaraPartida() => Dialogue("Final_Nara_Partida",
            Node("inicio", lines: new[]
            {
                Line("", "Ya no sostengo yo sola la aldea. Lo noto en las manos: pesan menos."),
                Line("", "Iré contigo hasta el árbol, a un sitio protegido junto al núcleo. Desde allí sostendré lo que la aldea me preste."),
                Line("", "Mora marcará la ruta. Los demás se quedan en sus anclas."),
                Line("Tú", "¿Y si tengo que volver?"),
                Line("", "Vuelves. Ese camino no se cierra detrás de ti. Revisa lo que llevas y ve cuando quieras."),
            }));

        static DialogueAsset FinalEncuentro() => Dialogue("Final_Conservador_Encuentro",
            Node("inicio", lines: new[]
            {
                Line("", "Has abierto caminos que tuve que cerrar."),
                Line("Tú", "Y has borrado a quienes querían usarlos."),
                Line("", "Afuera pueden perderlo todo."),
                Line("Nara", "Eso no te da derecho a decidir su vida."),
            }));

        static DialogueAsset FinalCasaCopiada() => Dialogue("Final_Casa_Copiada",
            Node("inicio", lines: new[]
            {
                Line("Alma", "Podemos quedarnos aquí."),
            }));

        static DialogueAsset FinalRenuncia() => Dialogue("Final_Conservador_Renuncia",
            Node("inicio", lines: new[]
            {
                Line("", "Si os dejo cambiar, no podré conservarlo todo."),
                Line("Nara", "No vamos a pedirte eso."),
                Line("Tú", "Vas a devolverles la decisión."),
                Line("Mora", "Y sus nombres."),
            }));

        static DialogueAsset EpilogoCarta() => Dialogue("Epilogo_Carta",
            Node("inicio", lines: new[]
            {
                Line("Tú", "«Alma: el camino llega hasta la casa de Nara. Te he dibujado los puentes»."),
                Line("Tú", "Falta alguien que la lleve."),
            }));

        static DialogueAsset EpilogoMesa() => Dialogue("Epilogo_Mesa",
            Node("inicio", lines: new[]
            {
                Line("Nara", "Alma…"),
                Line("Alma", "Esta vez pude seguir el camino hasta el final."),
            }));

        static DialogueAsset EpilogoPuertas() => Dialogue("Epilogo_Puertas",
            Node("inicio", lines: new[]
            {
                Line("Alma", "¿Vendrás a verme?"),
                Line("Tú", "Quiero quedarme un tiempo."),
                Line("Alma", "Entonces ven a verme cuando puedas."),
                Line("Tú", "Ahora puedo."),
            }));
    }
}
