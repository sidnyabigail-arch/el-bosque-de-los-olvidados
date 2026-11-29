using System;
using System.Collections.Generic;
using ElBosque.Core;
using ElBosque.Mission;
using ElBosque.Player;
using UnityEngine;
using UnityEngine.SceneManagement;
using static ElBosque.Ambient.VidaAmbiental;

namespace ElBosque.Ambient
{
    /// <summary>Los mismos hábitats se usan al aplicar en el Editor y al cargar una región antigua
    /// que todavía no tenga la raíz guardada. Solo las siete escenas del plan participan.</summary>
    public static class VidaRegional
    {
        const string Carpeta = "Assets/_Project/Scenes/";
        public static bool Participa(Scene s) => NombreAdmitido(s.name) && s.path == Carpeta + s.name + ".unity";

        static bool NombreAdmitido(string nombre)
        {
            switch (nombre)
            {
                case "Valdara": case "JardinUltimo": case "AldeaSumergida": case "CorazonBlanco":
                case "PantanoOlvido": case "Subbosque": case "CumbresEco":
                    return true;
                default: return false;
            }
        }

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.BeforeSceneLoad)]
        static void Escuchar()
        {
            SceneManager.sceneLoaded -= AlCargar;
            SceneManager.sceneLoaded += AlCargar;
        }

        static void AlCargar(Scene s, LoadSceneMode modo)
        {
            if (!Participa(s)) return;
            foreach (var raiz in s.GetRootGameObjects())
                if (raiz.name == "Vida") return;
            Crear(s);
        }

        public static VidaAmbiental Crear(Scene s, string nombre = null)
        {
            nombre ??= s.name;
            if (!NombreAdmitido(nombre) || (!string.IsNullOrEmpty(s.path) && s.path != Carpeta + nombre + ".unity"))
                throw new ArgumentException("Región sin hábitats: " + nombre + " en " + s.path);
            var recurso = Resources.Load<Material>("VidaPintadaRegional");
            if (recurso == null) throw new InvalidOperationException("Falta el material VidaPintadaRegional.");
            var grupos = new List<Habitat>();
            var anteriores = new List<GameObject>();
            var luciernagas = new List<ParticleSystemRenderer>();
            var hojas = new List<ParticleSystemRenderer>();
            var plantas = new List<Vector3>();
            var orillas = new List<Vector3>();
            TimeOfDay dia = null;
            CatMotor gato = null;
            Light pip = null;
            var ramas = new List<Transform>();

            void Poner(Especie especie, Vector3 centro, int cantidad, float radio, float altura,
                float tamano, Horario horario = Horario.Siempre)
            {
                grupos.Add(new Habitat { especie = especie, centro = centro, cantidad = cantidad,
                    radio = radio, altura = altura, tamano = tamano, horario = horario });
            }

            foreach (GameObject raiz in s.GetRootGameObjects())
            {
                if (gato == null) gato = raiz.GetComponentInChildren<CatMotor>(true);
                if (dia == null && nombre == "Valdara") dia = raiz.GetComponentInChildren<TimeOfDay>(true);
                raiz.GetComponentsInChildren(true, ramas);
                foreach (Transform t in ramas)
                {
                    string pieza = t.name;
                    Vector3 p = t.position;
                    bool follaje = pieza == "Hojas que caen" || pieza == "Pétalos" ||
                        pieza.StartsWith("Pétalos que caen", StringComparison.Ordinal) ||
                        pieza.StartsWith("Motas ", StringComparison.Ordinal);
                    if (follaje && t.TryGetComponent(out ParticleSystemRenderer emisor) && !emisor.forceRenderingOff)
                        hojas.Add(emisor);
                    switch (nombre)
                    {
                        case "Valdara":
                            if (pieza == "Parterre_Violeta" || pieza == "Parterre_Rosa" || pieza == "Bancal")
                                plantas.Add(p);
                            if (pieza == "Nenufares" || pieza == "Juncos") orillas.Add(p);
                            if (pieza == "Luz" && t.parent != null && t.parent.parent != null &&
                                t.parent.parent.name == "Faroles")
                                Poner(Especie.Polilla, p, 4, 0.14f, 0.18f, 0.063f, Horario.Nocturno);
                            if (t.parent != null && t.parent.name == "Farol de Pip" && t.TryGetComponent(out Light luz))
                            {
                                pip = luz;
                                Poner(Especie.Polilla, p, 5, 0.14f, 0.18f, 0.072f, Horario.FarolDePip);
                            }
                            // Boca documentada en Art/scripts/valdara_kit.py, house("CasaPip").
                            if (pieza == "CasaPip_Fachada")
                                Poner(Especie.Humo, t.TransformPoint(new Vector3(0.85f, 3.68f, 0.6f)), 8,
                                    0.035f, 0f, 0.29f, Horario.CasaDePip);
                            if (pieza == "Luciérnagas" && t.TryGetComponent(out ParticleSystemRenderer luces))
                                luciernagas.Add(luces);
                            if (pieza == "Humo" && t.gameObject.activeSelf && t.TryGetComponent(out ChimneySmoke _))
                            {
                                anteriores.Add(t.gameObject);
                                // Nara permanece en su torre; la casita del epílogo y el cobertizo son solares fríos.
                                if (t.parent != null && t.parent.name != "Casita del noroeste (Nara)" &&
                                    t.parent.name != "Cobertizo del molino" && !EnRama(t, "Molino"))
                                    Poner(Especie.Humo, p, 9, 0.04f, 0f, 0.37f);
                            }
                            break;
                        case "JardinUltimo":
                            if (pieza == "Flores_Coral" || pieza == "Lupinos_Rosa") plantas.Add(p);
                            break;
                        case "AldeaSumergida":
                            if (pieza == "Nenufares_Aldea")
                            {
                                Poner(Especie.Pez, p + new Vector3(0.7f, -0.13f, 0.2f), 5, 0.27f, 0f, 0.23f);
                                Poner(Especie.Burbuja, p + Vector3.down * 0.46f, 9, 1.2f, 0.05f, 0.078f);
                                Poner(Especie.Espora, p + Vector3.down * 0.42f, 7, 1.7f, 0.10f, 0.044f);
                            }
                            break;
                        case "PantanoOlvido":
                            if (pieza == "Loto_Abierto" || pieza == "Iris_De_Agua") plantas.Add(p);
                            if (pieza == "Tocon_Astillado" || pieza == "Tocon_Hendido")
                                Poner(Especie.Fatuo, p + Vector3.up * 0.85f, 2, 0.72f, 0.28f, 0.14f);
                            break;
                        case "Subbosque":
                            if (pieza == "SetaBioluminiscente_A" || pieza == "SetaBioluminiscente_B") plantas.Add(p);
                            if (pieza == "CascadaEscalonada_A" || pieza == "Fuente_Del_Manantial")
                            {
                                Poner(Especie.Gota, p + Vector3.up * 0.22f, 7, 0.55f, 0.65f, 0.072f);
                                Poner(Especie.Luciernaga, p + Vector3.up * 0.5f, 6, 1.75f, 0.62f, 0.084f);
                            }
                            break;
                        case "CumbresEco":
                            if (pieza == "Puente_Alto" || pieza == "Puente_Bajo" || pieza == "Invernadero_De_Laton")
                                Poner(Especie.Ave, p + new Vector3(-2.7f, 5f, 4.5f), 3, 0.95f, 0.35f, 0.43f);
                            break;
                        case "CorazonBlanco":
                            if (pieza.StartsWith("Hierba_Flores_A", StringComparison.Ordinal)) plantas.Add(p);
                            break;
                    }
                }
            }

            if (nombre == "Valdara")
            {
                foreach (Vector3 p in Espaciados(plantas, 28, 2.8f))
                {
                    Poner(Especie.Mariposa, p + Vector3.up * 0.43f, 3, 0.7f, 0.34f, 0.117f, Horario.Diurno);
                    Poner(Especie.Polen, p + Vector3.up * 0.35f, 11, 2.7f, 1.55f, 0.043f, Horario.Diurno);
                }
                foreach (Vector3 p in Espaciados(orillas, 28, 3f))
                    Poner(Especie.Luciernaga, p + Vector3.up * 0.5f, 7, 1.4f, 0.65f, 0.085f, Horario.Nocturno);
                // Los tres claros del sendero se encuentran al sur de los huertos y tienen su propio suelo.
                foreach (var p in new[] { new Vector3(15f, 0.8f,-124f), new Vector3(12f,0.8f,-89f), new Vector3(8f,0.8f,-36f) })
                    Poner(Especie.Polen, p, 16, 3.1f, 1.35f, 0.049f, Horario.Diurno);
            }
            else if (nombre == "JardinUltimo")
                foreach (Vector3 p in Espaciados(plantas, 22, 2.2f))
                {
                    Poner(Especie.Mariposa, p + Vector3.up * 0.44f, 4, 0.76f, 0.32f, 0.125f);
                    Poner(Especie.Polen, p + Vector3.up * 0.43f, 12, 2.1f, 1.2f, 0.045f);
                }
            else if (nombre == "PantanoOlvido")
                foreach (Vector3 p in Espaciados(plantas, 18, 1.8f))
                    Poner(Especie.Libelula, p + Vector3.up * 0.4f, 3, 0.7f, 0.25f, 0.14f);
            else if (nombre == "Subbosque")
                foreach (Vector3 p in Espaciados(plantas, 22, 1.6f))
                    Poner(Especie.Espora, p + Vector3.up * 0.25f, 10, 0.85f, 0.75f, 0.064f);
            else if (nombre == "CorazonBlanco")
                foreach (Vector3 p in Espaciados(plantas, 15, 2.1f))
                {
                    Poner(Especie.Petalo, p + Vector3.up * 0.3f, 4, 1.45f, 0.32f, 0.095f);
                    Poner(Especie.Polen, p + Vector3.up * 0.3f, 8, 1.8f, 0.95f, 0.045f);
                }

            if (grupos.Count == 0) throw new InvalidOperationException("No hay anclas de ambiente en " + s.name);
            var objeto = new GameObject("Vida");
            objeto.SetActive(false);
            SceneManager.MoveGameObjectToScene(objeto, s);
            var vida = objeto.AddComponent<VidaAmbiental>();
            vida.Configurar(recurso.shader, grupos.ToArray(), dia, gato, pip, anteriores.ToArray(), luciernagas.ToArray(), hojas.ToArray());
            objeto.SetActive(true);
            return vida;
        }

        static bool EnRama(Transform pieza, string prefijo)
        {
            for (Transform t = pieza; t != null; t = t.parent)
                if (t.name.StartsWith(prefijo, StringComparison.Ordinal)) return true;
            return false;
        }

        // Elige una muestra estable que cubra de oeste a este y evita apilar grupos en jardineras vecinas.
        static List<Vector3> Espaciados(List<Vector3> sitios, int maximo, float distancia)
        {
            sitios.Sort((a, b) => a.x != b.x ? a.x.CompareTo(b.x) : a.z.CompareTo(b.z));
            var elegidos = new List<Vector3>();
            int candidatos = Mathf.Min(sitios.Count, maximo * 2);
            for (int vuelta = 0; vuelta < 2; vuelta++)
                for (int i = vuelta; i < candidatos && elegidos.Count < maximo; i += 2)
                {
                    Vector3 p = sitios[i * sitios.Count / candidatos];
                    bool cerca = false;
                    foreach (Vector3 otro in elegidos)
                        if ((otro - p).sqrMagnitude < distancia * distancia) { cerca = true; break; }
                    if (!cerca) elegidos.Add(p);
                }
            return elegidos;
        }
    }
}
