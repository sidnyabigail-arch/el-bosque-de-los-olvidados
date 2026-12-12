using System.Linq;
using ElBosque.Cameras;
using ElBosque.Dialogue;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;

namespace ElBosque.EditorTools
{
    public static partial class SandboxBuilder
    {
        static DialogueLine MoraSenalaLaPrimeraTabla()
        {
            var linea = Line("", "Le faltan dos tablas. Una quedó junto a esa piedra blanca.", "Senalar", PrimeraTablaDelCamino + Vector3.up * .08f);
            // Desde el lado del camino. El tablón y la piedra comparten el centro por encima de los subtítulos.
            linea.detailCameraOffset = new Vector3(1.3f, 1.22f, 1.15f);
            linea.hideDetailAfter = "valdara.tabla_1";
            return linea;
        }

        static DialogueLine MoraSenalaElClaro()
        {
            // Desde el acceso: encuadra el ramal y la madera sin introducir al jugador en la arena.
            var linea = Line("", "La otra cayó en el claro del mojón, por aquel ramal.", "Senalar", SenderoPlank + Vector3.up * .15f);
            linea.detailCameraOffset = new Vector3(-1.4f, 1.8f, -2.8f);
            linea.hideDetailAfter = "valdara.tabla_2";
            return linea;
        }

        static void DestacarPrimeraTabla(Transform entrada)
        {
            var tabla = entrada.Find("Tabla 1");
            tabla.localPosition = PrimeraTablaDelCamino;
            tabla.localScale = new Vector3(1.08f, .075f, .24f);
            tabla.localRotation = Quaternion.Euler(0f, 25f, -3f);

            const string nombre = "Piedra del tablón perdido";
            Remove(entrada, nombre);
            var piedra = Group(nombre, entrada);
            NKit("Losa_C", piedra, OnGround(PrimeraTablaDelCamino + new Vector3(.38f, 0f, -.21f))
                + Vector3.up * .02f, 17f, 1.18f, false);

            const string detalle = "Marcas de carpintería";
            Remove(tabla, detalle);
            var marcas = Group(detalle, tabla);
            var metal = Mat("Hierro", new Color(.3f, .3f, .33f));
            foreach (float x in new[] { -.39f, .39f })
                Part(PrimitiveType.Cylinder, "Clavo de la tabla", marcas,
                    new Vector3(x,.51f,.14f), new Vector3(.033f,.10f,.15f), metal);
        }

        static void GuiarHaciaMora(Transform hitos)
        {
            // Las losas existentes atraviesan el bosque. Sobre el suelo de tres bifurcaciones,
            // una señal baja sigue siendo visible aunque una copa oculte el hito de madera.
            var cal = Mat("Cal de los hitos del sendero", new Color(.91f,.84f,.66f));
            foreach (int i in new[] { 22, 14, 4 })
            {
                Vector3 centro = SenderoRoute[i];
                Vector3 rumbo = (SenderoRoute[i - 1] - centro).normalized;
                Vector3 lado = Vector3.Cross(Vector3.up, rumbo);
                var piedra = Group("Losa que guía hasta el puente", hitos);
                piedra.localPosition = OnGround(centro + lado * .68f) + Vector3.up * .023f;
                piedra.localRotation = Quaternion.LookRotation(rumbo);
                NKit("Losa_B", piedra, Vector3.zero, 16f, 1.2f, false);
                foreach (float signo in new[] { -1f, 1f })
                    Part(PrimitiveType.Cube, "Incisión de cal", piedra, new Vector3(signo*.054f,.052f,0f),
                         new Vector3(.045f,.011f,.21f),cal, Quaternion.Euler(0,-signo*36f,0));
            }
        }

        public static void ApplySalidaDelMolino()
        {
            var escena = SceneManager.GetActiveScene();
            if (escena.path != ValdaraPath || EditorApplication.isPlayingOrWillChangePlaymode)
                throw new System.InvalidOperationException("Abre Valdara en edición.");
            var mundo = escena.GetRootGameObjects().Single(o => o.name == "Mundo").transform;
            var molino = mundo.Find("Molino");
            SenalarVueltaAlPatio(molino);
            var camaraVestibulo = molino.Find("Zona TER del vestíbulo").GetComponent<CameraZone>();
            Set(camaraVestibulo, "encuadrarSegunUmbral", p => p.boolValue = true);
            EditorSceneManager.MarkSceneDirty(escena);
        }

        static void SenalarVueltaAlPatio(Transform molino)
        {
            const string nombre = "Umbrales de regreso al patio";
            Remove(molino, nombre);
            var grupo = Group(nombre, molino);
            var madera = Mat("MaderaCalida", new Color(.55f,.36f,.22f));
            var metal = Mat("Hierro del candil del torno", new Color(.21f,.16f,.12f));
            var laton = Mat("Metal pulido del torno", new Color(.82f,.58f,.26f));
            var mecha = Mat("Mecha del torno", new Color(1f,.64f,.25f), true);
            // Los zócalos comparten la planta de los muros existentes. Quedan fuera del grupo
            // que se vuelve translúcido. Se conserva la abertura de 1,4 m para volver al vestíbulo.
            var tabique = molino.Find("Muro divisorio").GetComponent<IsoOccluder>();
            SetFloat(tabique, "hiddenBodyOpacity", .54f);
            SetFloat(tabique, "hiddenOpacity", .48f);
            foreach (var tramo in new[] { new Vector2(-3.25f,1.1f), new Vector2(1.25f,5.1f) })
                Part(PrimitiveType.Cube,"Zócalo fijo del tabique",grupo,new Vector3(tramo.x,.15f,7.6f),
                     new Vector3(tramo.y,.24f,.29f),madera);
            foreach (var vano in new[] { new Vector3(-2f,0,7.6f), Vector3.zero })
            {
                bool interior = vano.z > 0f;
                float jamba = interior ? .75f : .60f;
                var marco = Group(interior ? "Paso al vestíbulo" : "Paso al patio",grupo);
                marco.localPosition = vano;
                foreach (float lado in new[] { -1f,1f })
                {
                    var pie = new Vector3(jamba*lado,.34f,.012f);
                    Part(PrimitiveType.Cube,"Pie de jamba",marco,pie,new Vector3(.10f,.6f,.30f),madera);
                    Part(PrimitiveType.Cube,"Abrazadera de latón",marco,pie+Vector3.up*.19f,new Vector3(.115f,.045f,.32f),laton);
                }
                // El signo se lee desde dentro tanto en TER como en ISO: el sol representa el patio.
                var sol = Group("Sol del patio", marco);
                sol.localPosition = new Vector3(jamba+.12f,.88f,.21f);
                Part(PrimitiveType.Cylinder,"Disco de hierro",sol,Vector3.zero,new Vector3(.35f,.018f,.35f),
                    metal,Quaternion.Euler(90f,0,0));
                Part(PrimitiveType.Sphere,"Centro de ámbar",sol,new Vector3(0,0,.034f),new Vector3(.11f,.11f,.029f),mecha);
                for(int r=0;r<6;r++)
                {
                    var giro=Quaternion.AngleAxis(r*60f,Vector3.forward);
                    Part(PrimitiveType.Cube,"Rayo del sol",sol,giro*(Vector3.up*.095f)+Vector3.forward*.028f,
                        new Vector3(.024f,.056f,.014f),laton,giro);
                }
            }

            // La restauración enciende la ruta de vuelta solo después de recoger la copia.
            var huellas=Group("Marcas de sol en el suelo",grupo);
            Gate(grupo, huellas.gameObject, shownFrom: "valdara.molino.copia_placa", hiddenFrom: "lira_espera");
            var ruta = new[] { new Vector3(-1.6f,0,9.85f), new Vector3(-2f,0,8.3f),
                new Vector3(-2f,0,6.24f), new Vector3(-.5f,0,3.1f), new Vector3(0f,0,.58f),
                new Vector3(0,0,-1.2f) };
            for(int i=0;i<ruta.Length-1;i++)
            {
                var marca=Group("Marca hacia el patio",huellas);
                marca.localPosition=ruta[i]+Vector3.up*.067f;
                marca.localRotation=Quaternion.LookRotation(ruta[i+1]-ruta[i]);
                Part(PrimitiveType.Cylinder,"Latón encastrado",marca,Vector3.zero,new Vector3(.28f,.006f,.28f),laton);
                foreach (float lado in new[] { -1f,1f })
                    Part(PrimitiveType.Cube,"Punta hacia la salida",marca,new Vector3(lado*.055f,.015f,.025f),
                        new Vector3(.039f,.012f,.18f),mecha,Quaternion.Euler(0,-lado*35f,0));
            }
        }
    }
}
