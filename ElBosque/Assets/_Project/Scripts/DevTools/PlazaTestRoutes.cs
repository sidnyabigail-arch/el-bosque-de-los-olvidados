#if BOSQUE_PRUEBAS_PLAZA
using System;
using System.IO;
using ElBosque.Core;
using ElBosque.UI;
using UnityEngine;
using UnityEngine.SceneManagement;

namespace ElBosque.DevTools
{
    public static class PlazaTestRoutes
    {
        static readonly (string scene, string title, string description)[] Routes = {
            ("JardinUltimo", "Jardín del Último Atardecer",
                "En la biblioteca de Valdara, compara la carta con la nota que Lira encontró en el archivo. Reconoce la escritura de Nara y su firma de campanera. Lira te enseña el mapa de la flor. Cruza el arco junto a la biblioteca para llegar al Jardín."),
            ("PantanoOlvido", "Pantano del Olvido",
                "Tras cotejar la nota de Nara con Lira, busca a Timo en el taller del alambique de Valdara. Te encarga recuperar una bobina. Fabrica la lámpara, guarda provisiones y consulta su mapa de refugios para llegar al embarcadero."),
            ("AldeaSumergida", "Aldea Sumergida",
                "Consigue Cambio en el Jardín. Trae la bobina maestra del Pantano y coteja su firma con el registro de Lira para verificar Memoria. Lee la carta de boyas en la biblioteca y sigue la orilla hasta el muelle de Valdara para embarcar."),
            ("CumbresEco", "Cumbres del Eco",
                "En la Aldea Sumergida, rompe las tres órdenes que atan al Barquero y acepta la llave del último camino. Coteja la placa de la llave con la nota de Nara bajo el sello de evacuación. Sigue desde la Aldea el camino al primer campanario."),
            ("Subbosque", "Subbosque",
                "Regresa a Valdara después de abrir el sendero de la torre de Nara. Durante la defensa, reúne a los vecinos y estabiliza la red y el pozo. Baja por el pozo de la plaza hasta las calles del archivo."),
            ("CorazonBlanco", "Corazón Blanco",
                "Lleva a la plaza la copia del lector del Subbosque y escucha a los cuatro portavoces. Reparte las mechas entre los puestos que han aceptado sostenerlas. Vuelve con Nara y sal por el arco norte de Valdara para llegar al pie del Árbol Central.")
        };

        // Los nombres de plantilla eligen un momento de la campaña dentro de la misma escena.
        static readonly (string file, string action, string hint)[][] Moments =
        {
            new[] {
                ("JardinUltimo", "Investigar la fuente", "Acércate al brocal y observa la salpicadura. Puedes marcar la losa con tiza."),
                ("JardinUltimo-Guardiana", "Ayudar a la Guardiana", "Acerca la campanilla a las astas de la Guardiana para empezar el encuentro.")
            },
            new[] {
                ("PantanoOlvido", "Investigar las voces con Timo", "Escucha a Timo y levanta la lámpara junto a la ventana. Sigue el ritmo de las raíces bajo las tablas."),
                ("PantanoOlvido-Laboratorio", "Abrir el laboratorio", "El Coro ya está en silencio. Abre la puerta del laboratorio y busca la bobina maestra.")
            },
            new[] {
                ("AldeaSumergida", "Hablar con la nutria", "Habla con la nutria y baja a la bomba. Sujeta la palanca, orienta la salida hacia el huerto y mueve el émbolo."),
                ("AldeaSumergida-Barquero", "Encontrar al Barquero", "Acércate a la garza en el muelle. Habla con ella para descubrir qué la mantiene atada a la barca."),
                ("AldeaSumergida-Muelle", "Investigar la pasarela", "Examina los dos planos del embarcadero y comprueba qué pasarela corresponde al muelle actual.")
            },
            new[] {
                ("CumbresEco", "Visitar el taller de Nara", "En la torre de Nara, pon la campanilla y la foto en la mesa."),
                ("CumbresEco-Campana", "Tocar el primer campanario", "Mira la frase grabada en el atril. Elige las cuerdas y toca los signos en orden para abrir el paso.")
            },
            new[] {
                ("Subbosque", "Reunirse con Pip y Elio", "Pip y Elio te esperan junto al pozo. Puedes devolverle la cinta a Pip o anudarla con él al poste."),
                ("Subbosque-Inicio", "Explorar el mercado", "Examina la placa junto al pozo para marcar el regreso, consultar el plano y encontrar la entrada al atajo."),
                ("Subbosque-Refugio", "Abrir el refugio", "Mira el cerrojo de la galería oriental. Sigue el conducto hasta las entregas y coordina con Elio la apertura.")
            },
            new[] {
                ("CorazonBlanco", "Enfrentar al Conservador", "Entra en el anillo y esquiva las raíces. Cuando se abra un soporte, corta su conducto de un zarpazo y toca la campanilla cerca."),
                ("CorazonBlanco-Sello", "Duelo por el sello", "Vuelve al círculo. Oirás dos llamadas. Mira qué raíces responden a cada una y abre un camino por los apoyos hasta el Conservador."),
                ("CorazonBlanco-Inicio", "Recorrer los claros", "Sigue la subida del Árbol Central. Puedes llevar un farol a la familia del primer claro o escuchar qué necesitan las vigías en el segundo.")
            },
        };

        public static int MomentCount(int region) => Moments[region].Length;
        public static string Action(int region, int moment) => Moments[region][moment].action;
        public static string Hint(int region, int moment) => Moments[region][moment].hint;

        static string nextHint;
        internal static void ShowArrivalHint()
        {
            if (!AwayFromPlaza || string.IsNullOrEmpty(nextHint)) return;
            Messages.Show(nextHint);
            nextHint = null;
        }

        public static int Count => Routes.Length;
        public static string Title(int index) => Routes[index].title;
        public static string Description(int index) => Routes[index].description;
        public static bool Active { get; private set; }
        public static bool AwayFromPlaza { get; private set; }
        internal static string SaveDirectory => Path.Combine(Application.persistentDataPath,"pruebas-plaza");
        static string ReturnFile => Path.Combine(SaveDirectory,"regreso-a-plaza.json");
        static bool loading;
        static string seedFile, seedScene;

        internal static void SeedSlotOnArrival(string scene, string slot)
        {
            if (!Active || seedScene!=scene || string.IsNullOrEmpty(seedFile)) return;
            try { File.Copy(seedFile,slot,true); }
            catch (Exception e) when (e is IOException || e is UnauthorizedAccessException)
            {
                Debug.LogWarning("No se pudo guardar el punto de llegada de prueba: "+e.Message);
                Messages.Show("El punto de llegada no se pudo guardar en el perfil de pruebas.");
            }
            seedFile=seedScene=null;
        }

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        static void Reset()
        {
            Active = AwayFromPlaza = loading = false;
            nextHint = null;
            seedFile=seedScene=null;
            SceneManager.sceneLoaded -= Loaded;
            SceneManager.sceneLoaded += Loaded;
        }

        static void Loaded(Scene scene, LoadSceneMode mode)
        {
            loading = false;
            if (scene.name=="Inicio") { Active=AwayFromPlaza=false; seedFile=seedScene=null; }
        }

        static string Template(string scene)
        {
#if UNITY_EDITOR
            return Path.GetFullPath(Path.Combine(Application.dataPath,"../PruebasPlaza/Partidas",scene+".json"));
#else
            return Path.Combine(Application.streamingAssetsPath,"PruebasPlaza",scene+".json");
#endif
        }

        public static bool EnterPlaza() => Open(Template("Valdara"),"Valdara",false);

        public static void Travel(int index) => Travel(index, 0);

        public static void Travel(int index, int moment)
        {
            if (loading || AwayFromPlaza || SceneManager.GetActiveScene().name!="Valdara" ||
                index<0 || index>=Count || moment<0 || moment>=MomentCount(index)) return;
            var saves = UnityEngine.Object.FindAnyObjectByType<SaveSystem>();
            if (!saves) return;
            try
            {
                Directory.CreateDirectory(SaveDirectory);
                saves.WritePlazaReturn(ReturnFile);
                string scene = Routes[index].scene;
                if (Open(Template(Moments[index][moment].file), scene, true))
                {
                    nextHint = Hint(index, moment);
                    return;
                }
            }
            catch (Exception e) when (e is IOException || e is UnauthorizedAccessException)
            {
                Debug.LogWarning("No se pudo preparar el viaje de prueba: "+e.Message);
            }
            Messages.Show("No se pudo preparar esta visita. Sigues en la plaza.");
        }

        public static void ReturnToPlaza()
        {
            if (!loading && AwayFromPlaza && !Open(ReturnFile,"Valdara",false))
                Messages.Show("No se pudo recuperar el punto de regreso de la plaza.");
        }

        static bool Open(string path, string scene, bool away)
        {
            if (loading) return false;
            var databases = Resources.FindObjectsOfTypeAll<GameDatabase>();
            var database=Array.Find(databases, candidate => candidate.name=="GameDatabase");
            if (!database) return false;
            bool previousActive=Active, previousAway=AwayFromPlaza;
            try
            {
                Directory.CreateDirectory(SaveDirectory);
                loading=true;
                Active=true;
                AwayFromPlaza=away;
                seedFile=path;
                seedScene=scene;
                if (SaveSystem.LoadFile(path,scene,database)) return true;
            }
            catch (Exception e) when (e is IOException || e is UnauthorizedAccessException)
            {
                Debug.LogWarning("No se pudo abrir la partida de prueba: "+e.Message);
            }
            seedFile=seedScene=null;
            Active=previousActive;
            AwayFromPlaza=previousAway;
            loading=false;
            return false;
        }
    }
}
#endif
