using System;
using System.Linq;
using ElBosque.Cameras;
using ElBosque.Combat;
using ElBosque.Player;
using UnityEditor;
using UnityEditor.Animations;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;
using Object = UnityEngine.Object;

namespace ElBosque.EditorTools
{
    public static partial class SandboxBuilder
    {
        const string ModeloConservador = Root + "/Art/Models/ConservadorSandbox.fbx";
        const string CarpetaEnsayo = Root + "/Art/Animations";
        const string NombreEnsayo = "Ensayo del Conservador";

        [MenuItem("El Bosque/Pruebas/Instalar ensayo del Conservador en Sandbox")]
        public static void InstalarEnsayoConservador()
        {
            var escena = SceneManager.GetActiveScene();
            if (Application.isPlaying || escena.path != ScenePath || escena.isDirty)
                throw new InvalidOperationException("Abre Sandbox fuera de Play y guarda tus cambios antes de instalar el ensayo.");
            var mundo = GameObject.Find("Mundo").transform;
            if (mundo.Find(NombreEnsayo))
            {
                MovimientoDeEnsayo();
                AssetDatabase.SaveAssets();
                return;
            }
            var gato = Object.FindAnyObjectByType<CatMotor>();
            var director = Object.FindAnyObjectByType<CameraDirector>();
            ConstruirEnsayoConservador(mundo, gato.gameObject, director);
            EditorSceneManager.MarkSceneDirty(escena);
            if (!EditorSceneManager.SaveScene(escena)) throw new InvalidOperationException("No se pudo guardar Sandbox.");
        }

        static void ConstruirEnsayoConservador(Transform mundo, GameObject gato, CameraDirector director)
        {
            var modelo = AssetDatabase.LoadAssetAtPath<GameObject>(ModeloConservador);
            var textura = AssetDatabase.LoadAssetAtPath<Texture2D>(Root + "/Art/Textures/Personajes/conservador_sandbox_color.jpg");
            if (!modelo || !textura) throw new InvalidOperationException("Falta la figura o la textura del Conservador.");
            var controlador = MovimientoDeEnsayo();
            var piel = MaterialDeEnsayo("Conservador", Color.white, textura);
            var aviso = MaterialDeEnsayo("Aviso de raíces", new Color(1f, 0.63f, 0.12f));
            var piedra = MaterialCorazonEnsayo("adoquín de la arena");
            var borde = MaterialCorazonEnsayo("piedra oscura de las ruinas");
            var metal = MaterialCorazonEnsayo("bronce claro");

            var raiz = Group(NombreEnsayo, mundo);
            Transform entradaPortal = null;
            try
            {
                raiz.position = new Vector3(52f, 0f, -8f);
                var ensayo = raiz.gameObject.AddComponent<EnsayoConservador>();
                var baseArena = Box("Base de la arena", raiz, Vector3.down * 0.34f, new Vector3(26, 0.60f, 26), borde);
                var suelo = Primitive(PrimitiveType.Cylinder, "Anillo de adoquines", raiz, Vector3.down * 0.057f, new Vector3(21, 0.056f, 21), piedra);
                Object.DestroyImmediate(suelo.GetComponent<Collider>());
                baseArena.GetComponent<BoxCollider>().size = new Vector3(1f, 1.13f, 1f);
                for (int i = 0; i < 20; i++)
                {
                    float angulo = i * 18f;
                    var pos = Quaternion.Euler(0f, angulo, 0f) * Vector3.forward * 9.7f;
                    var bloque = Box("Dovela", raiz, pos + Vector3.up * 0.045f, new Vector3(2.9f, 0.09f, 0.34f), metal, angulo);
                    Object.DestroyImmediate(bloque.GetComponent<Collider>());
                }
                // La vegetación y las ruinas enmarcan el borde. La superficie de los avisos queda despejada.
                PiezaDeSoporte("Arco_Raices", raiz, new Vector3(0,0,9.3f), 0f).transform.localScale = Vector3.one * 0.75f;
                for (int i = 0; i < 8; i++)
                {
                    float angulo = i * 45f + 18f;
                    Vector3 orilla = Quaternion.Euler(0, angulo, 0) * Vector3.forward * 9.2f;
                    PiezaDeSoporte(i % 2 == 0 ? "Roca_Musgo_A" : "Mata_B", raiz, orilla, angulo);
                }
                var inicio = Group("Punto de reintento", raiz);
                inicio.localPosition = new Vector3(0f, 0.07f, -3.6f);
                var cuerpo = Group("El Conservador", raiz);
                cuerpo.localPosition = new Vector3(0f, 0f, 2.5f);
                var figura = Object.Instantiate(modelo, cuerpo, false);
                figura.name = "Figura";
                figura.transform.SetLocalPositionAndRotation(Vector3.zero, Quaternion.Euler(0, 180, 0));
                var animator = figura.GetComponent<Animator>() ?? figura.AddComponent<Animator>();
                animator.runtimeAnimatorController = controlador;
                animator.applyRootMotion = false;
                foreach (var mesh in figura.GetComponentsInChildren<SkinnedMeshRenderer>()) mesh.sharedMaterial = piel;
                var cuerpoSolido = cuerpo.gameObject.AddComponent<CapsuleCollider>();
                cuerpoSolido.radius = 0.55f;
                cuerpoSolido.height = 2.8f;
                cuerpoSolido.center = Vector3.up * 1.4f;
                var ataques = cuerpo.gameObject.AddComponent<AtaquesConservador>();
                ataques.Configurar(gato.GetComponent<Health>(), MaterialCorazonEnsayo("corteza parda"), aviso);
                var soportes = new[] {
                    CrearSoporteConservador(raiz, raiz.position + new Vector3(-4.3f,0,0), raiz.position, "Soporte del nombre"),
                    CrearSoporteConservador(raiz, raiz.position + new Vector3(4.3f,0,0), raiz.position, "Soporte del regreso"),
                    CrearSoporteConservador(raiz, raiz.position + new Vector3(0,0,6.3f), raiz.position, "Soporte del testigo")
                };
                SetRef(ensayo, "gato", gato.GetComponent<CatMotor>());
                SetRef(ensayo, "camara", director);
                SetRef(ensayo, "inicio", inicio);
                SetRef(ensayo, "figura", animator);
                SetRef(ensayo, "raices", ataques);
                Set(ensayo, "soportes", p => {
                    p.arraySize = soportes.Length;
                    for (int i = 0; i < soportes.Length; i++) p.GetArrayElementAtIndex(i).objectReferenceValue = soportes[i];
                });
                CrearSelloEnsayo(raiz, new Vector3(0f, 0f, -5.6f), ensayo, true, borde);
                entradaPortal = CrearSelloEnsayo(mundo, SpawnPoint + new Vector3(0.30f,0,0.90f), ensayo, false, borde);
                AssetDatabase.SaveAssets();
            }
            catch
            {
                if (entradaPortal) Object.DestroyImmediate(entradaPortal.gameObject);
                Object.DestroyImmediate(raiz.gameObject);
                throw;
            }
        }

        static Transform CrearSelloEnsayo(Transform padre, Vector3 posicion, EnsayoConservador ensayo, bool salida, Material piedra)
        {
            var sello = Group(salida ? "Sello de retorno" : "Sello del Conservador", padre);
            sello.localPosition = posicion;
            var baseSello = Primitive(PrimitiveType.Cylinder, "Peana", sello, Vector3.up * 0.055f, new Vector3(0.78f,0.055f,0.78f), piedra);
            Object.DestroyImmediate(baseSello.GetComponent<Collider>());
            var cristal = PiezaDeSoporte("Soporte_Cristal", sello, Vector3.up * 0.08f, 20f);
            cristal.transform.localScale = Vector3.one * 0.55f;
            var portal = sello.gameObject.AddComponent<SelloEnsayoConservador>();
            SetRef(portal, "ensayo", ensayo);
            SetInt(portal, "priority", 4);
            Set(portal, "salida", p => p.boolValue = salida);
            return sello;
        }

        static Material MaterialCorazonEnsayo(string nombre) =>
            AssetDatabase.LoadAssetAtPath<Material>($"{CorazonMaterialFolder}/Corazon {nombre}.mat")
            ?? throw new InvalidOperationException($"Falta el material del Corazón «{nombre}».");

        static Material MaterialDeEnsayo(string nombre, Color color, Texture textura = null)
        {
            string ruta = $"{MaterialFolder}/{nombre}.mat";
            var mat = AssetDatabase.LoadAssetAtPath<Material>(ruta);
            if (!mat)
            {
                mat = new Material(Shader.Find(textura ? "ElBosque/DibujoPersonaje" : "ElBosque/Dibujo"));
                AssetDatabase.CreateAsset(mat, ruta);
            }
            mat.SetColor("_BaseColor", color);
            mat.SetTexture("_BaseMap", textura);
            if (textura) mat.SetFloat("_TexelsPerMeter", textura.width * 0.144f);
            EditorUtility.SetDirty(mat);
            return mat;
        }

        static AnimatorController MovimientoDeEnsayo()
        {
            string ruta = $"{CarpetaEnsayo}/ConservadorSandbox.controller";
            var clips = AssetDatabase.LoadAllAssetsAtPath(ModeloConservador).OfType<AnimationClip>()
                .Where(c => !c.name.StartsWith("__preview")).ToArray();
            var deslizamiento = AssetDatabase.LoadAllAssetsAtPath(ImportarConservadorSandbox.Deslizamiento)
                .OfType<AnimationClip>().FirstOrDefault(c => c.name == "Embate");
            if (!deslizamiento) throw new InvalidOperationException("Falta el gesto de deslizamiento del Conservador.");
            var nombres = new[] { "Reposo", "Irrupcion", "Barrido", "Cerco", "Embate", "Despertar", "Cesion" };
            var movimientos = nombres.Select(n => n == "Embate" ? deslizamiento : clips.FirstOrDefault(c => c.name.EndsWith(n, StringComparison.Ordinal)) ??
                throw new InvalidOperationException($"Falta el clip {n} del Conservador.")).ToArray();
            var controlador = AssetDatabase.LoadAssetAtPath<AnimatorController>(ruta);
            if (!controlador) controlador = AnimatorController.CreateAnimatorControllerAtPath(ruta);
            var maquina = controlador.layers[0].stateMachine;
            if (!controlador.parameters.Any(p => p.name == "Ritmo"))
                controlador.AddParameter(new AnimatorControllerParameter { name = "Ritmo", type = AnimatorControllerParameterType.Float, defaultFloat = 1f });
            const string reloj = "TiempoEmbate";
            if (!controlador.parameters.Any(p => p.name == reloj))
                controlador.AddParameter(reloj, AnimatorControllerParameterType.Float);
            foreach (var anterior in maquina.states)
                if (anterior.state.name == "Orden") maquina.RemoveState(anterior.state);
            var estados = nombres.Select((n, i) => {
                var estado = maquina.states.Select(s => s.state).FirstOrDefault(s => s.name == n) ?? maquina.AddState(n);
                estado.motion = movimientos[i];
                estado.speedParameter = "Ritmo";
                estado.speedParameterActive = n != "Embate";
                if (n == "Embate")
                {
                    estado.timeParameter = reloj;
                    estado.timeParameterActive = true;
                }
                EditorUtility.SetDirty(estado);
                return estado;
            }).ToArray();
            maquina.defaultState = estados[0];
            foreach (var estado in estados.Where(e => e.name != "Reposo" && e.name != "Cesion"))
            {
                if (estado.name == "Embate")
                {
                    var fin = estado.transitions.FirstOrDefault(t => t.destinationState == estados[0]) ?? estado.AddTransition(estados[0]);
                    fin.hasExitTime = false;
                    fin.hasFixedDuration = true;
                    fin.duration = .08f;
                    foreach (var condicion in fin.conditions) fin.RemoveCondition(condicion);
                    fin.AddCondition(AnimatorConditionMode.Greater, .999f, reloj);
                    EditorUtility.SetDirty(fin);
                    continue;
                }
                if (estado.transitions.Any(t => t.destinationState == estados[0])) continue;
                var retorno = estado.AddTransition(estados[0]);
                retorno.hasExitTime = true;
                retorno.exitTime = 0.92f;
                retorno.duration = 0.1f;
            }
            EditorUtility.SetDirty(controlador);
            return controlador;
        }
    }
}
