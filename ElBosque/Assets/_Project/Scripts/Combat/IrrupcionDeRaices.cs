using UnityEngine;

namespace ElBosque.Combat
{
    /// <summary>Las siete bocas del modelo de Blender comparten el frente de avance del golpe.</summary>
    public sealed class IrrupcionDeRaices : MonoBehaviour
    {
        [SerializeField] SkinnedMeshRenderer falla;
        [SerializeField] Transform[] bocas;
        [SerializeField] float[] alturas;
        [SerializeField] Material polvoDePiedra, luzDeFractura;
        [SerializeField] SkinnedMeshRenderer[] lascas;

        [SerializeField] Vector3 centroPalmaEnMano, palmaPlantadaEnFigura;
        internal Vector3 CentroPalmaEnMano => centroPalmaEnMano;
        internal Vector3 Origen { get; private set; }

        internal const float FraccionPalma = .46f;
        const float LargoDelModelo = 5.8f, Permanencia = 1.8f, Retirada = .56f;
        SkinnedMeshRenderer[] madera;
        Vector3[] bocasMundo;
        int[,] oleajes;
        HuellaRaicesConservador huella;
        LumbreDeInvocacion lumbre;
        Vector3 objetivo, rumboInicial;
        Color tono;
        float tiempo, aviso, avance, brote, longitud, alcanceMaximo, instanteDeContacto;
        bool anclada, impactoIntentado;
        Vector3[] asientos;
        Quaternion[] orientaciones;
        int[] claves;
        int estallar, caer, rebote, asentar, vetaSuelo, nerviosSuelo;
        int[] vetas;
        static readonly int EdadBrote = Shader.PropertyToID("_EdadBrote");
        static readonly int Frente = Shader.PropertyToID("_Frente");
        static readonly int Rescoldo = Shader.PropertyToID("_Rescoldo");
        static readonly int Pulso = Shader.PropertyToID("_Pulso");
        MaterialPropertyBlock savia, nervios;

        internal void Preparar(Material materialAviso, HuellaRaicesConservador zona)
        {
            huella = zona;
            madera = new SkinnedMeshRenderer[bocas.Length];
            vetas = new int[bocas.Length];
            oleajes = new int[bocas.Length, 4];
            bocasMundo = new Vector3[bocas.Length];
            savia = new MaterialPropertyBlock();
            nervios = new MaterialPropertyBlock();
            asientos = new Vector3[bocas.Length];
            orientaciones = new Quaternion[bocas.Length];
            claves = new int[bocas.Length];
            for (int i = 0; i < bocas.Length; i++)
            {
                madera[i] = bocas[i].GetComponentInChildren<SkinnedMeshRenderer>(true);
                for (int j = 0; j < 4; j++)
                    oleajes[i,j] = madera[i].sharedMesh.GetBlendShapeIndex("Oleaje0" + (j+1));
                vetas[i] = System.Array.FindIndex(madera[i].sharedMaterials, m => m && m.name == "VenaDeSavia");
                asientos[i] = bocas[i].localPosition;
                orientaciones[i] = bocas[i].localRotation;
                claves[i] = falla.sharedMesh.GetBlendShapeIndex("Abrir" + (i + 1).ToString("00"));
            }
            var fragmentos = lascas[0].sharedMesh;
            estallar = fragmentos.GetBlendShapeIndex("Estallar");
            caer = fragmentos.GetBlendShapeIndex("Caer");
            rebote = fragmentos.GetBlendShapeIndex("Rebote");
            asentar = fragmentos.GetBlendShapeIndex("Asentar");
            nerviosSuelo = System.Array.FindIndex(falla.sharedMaterials, m => m && m.name == "Savia");
            vetaSuelo = System.Array.IndexOf(falla.sharedMaterials, luzDeFractura);
            TenirSavia(materialAviso);
            lumbre = new LumbreDeInvocacion(transform, polvoDePiedra, luzDeFractura);
        }

        internal void TenirSavia(Material aviso)
        {
            Color tono = aviso.GetColor("_BaseColor");
            savia.SetColor("_Color", tono);
            savia.SetColor("_BaseColor", tono);
            savia.SetColor("_EmissionColor", tono.linear * 1.45f);
            foreach (var pieza in GetComponentsInChildren<Renderer>(true))
            {
                var materiales = pieza.sharedMaterials;
                for (int i = 0; i < materiales.Length; i++)
                {
                    string nombre = materiales[i].name;
                    if (nombre == "Savia" || nombre == "VenaDeSavia" || nombre == "Lumbre")
                        pieza.SetPropertyBlock(savia, i);
                }
            }
        }

        internal void Iniciar(Vector3 punto, Vector3 rumbo, float duracionAviso, float recorrido,
            float tiempoBrote, Color color, float alcance = 10.2f)
        {
            objetivo = punto;
            alcanceMaximo = alcance;
            rumboInicial = rumbo;
            tono = color;
            tiempo = 0f;
            aviso = duracionAviso;
            avance = recorrido;
            brote = tiempoBrote;
            anclada = impactoIntentado = false;
            falla.enabled = false;
            savia.SetFloat(Pulso, ElBosque.Vfx.Vfx.ReducedMotion ? .32f : 1f);
            for (int i = 0; i < bocas.Length; i++)
            {
                bocas[i].gameObject.SetActive(false);
                lascas[i].enabled = false;
            }
            gameObject.SetActive(true);
        }

        internal void Cancelar()
        {
            lumbre.Cancelar();
            gameObject.SetActive(false);
        }

        internal void Avanzar(float dt, Vector3 palma, float suelo, Transform figura)
        {
            tiempo += dt;
            float toque = aviso * FraccionPalma;
            bool palmaArriba = palma.y > suelo + .045f;
            if (!anclada && (tiempo < toque || (palmaArriba && tiempo < toque + .29f)))
            {
                lumbre.Cargar(palma, tiempo / toque, tono);
                return;
            }
            if (!anclada)
            {
                // Si un fotograma muy largo se saltó toda la pose, su anclaje horneado sigue
                // perteneciendo al invocador. Nunca proyectar una mano alzada sobre el pavimento.
                if (palmaArriba) palma = figura.TransformPoint(palmaPlantadaEnFigura);
                instanteDeContacto = tiempo;
                Vector3 origen = new Vector3(palma.x, suelo, palma.z);
                Vector3 rumbo = Vector3.ProjectOnPlane(objetivo - origen, Vector3.up);
                longitud = Mathf.Clamp(rumbo.magnitude + .85f, 4.3f, alcanceMaximo);
                rumbo = rumbo.sqrMagnitude < .0001f ? rumboInicial : rumbo.normalized;
                Origen = origen;
                transform.SetPositionAndRotation(origen + rumbo * (.5f * longitud), Quaternion.LookRotation(rumbo));
                // Sólo se estira la falla. La madera conserva su calibre aun al apuntar lejos.
                falla.transform.localScale = new Vector3(1f, 1f, longitud / LargoDelModelo);
                for (int i = 0; i < bocas.Length; i++)
                {
                    Vector3 asiento = Asiento(i);
                    lascas[i].transform.localPosition = asiento;
                    bocasMundo[i] = transform.TransformPoint(asiento);
                }
                falla.enabled = true;
                lumbre.Iniciar(tono, origen, bocasMundo);
                anclada = true;
            }
            float edad = tiempo - aviso;
            if (edad >= avance + Permanencia + Retirada)
            {
                Cancelar();
                return;
            }
            float retirada = Mathf.Clamp01((edad - Permanencia) / (avance + Retirada));
            float propagacion = Mathf.Clamp01((tiempo - instanteDeContacto) / Mathf.Max(.01f, aviso - instanteDeContacto));
            if (vetaSuelo >= 0)
            {
                // Primero se ilumina la junta. El rescoldo cede mientras se hunde la madera.
                float cabeza = edad < 0f ? propagacion : 1f + edad / avance;
                savia.SetFloat(Frente, cabeza * LargoDelModelo);
                savia.SetFloat(Rescoldo, (1f - retirada) * (edad < 0f ? 1f : .78f));
                falla.SetPropertyBlock(savia, vetaSuelo);
            }
            if (nerviosSuelo >= 0)
            {
                // La presión pasa del lecho a la madera y deja visibles los labios oscuros de la falla.
                float calor = 1f - .85f * Mathf.SmoothStep(0f, 1f, edad / (avance + .18f));
                nervios.SetColor("_BaseColor", Color.Lerp(new Color(.24f, .13f, .12f), tono, calor));
                nervios.SetColor("_EmissionColor", tono.linear * (calor * calor * 1.35f));
                falla.SetPropertyBlock(nervios, nerviosSuelo);
            }
            lumbre.Animar(tiempo - instanteDeContacto, edad, avance, retirada);
            Animar(edad, instanteDeContacto);
        }

        Vector3 Asiento(int i)
        {
            Vector3 punto = asientos[i];
            punto.z *= longitud / LargoDelModelo;
            return punto;
        }

        internal bool Alcanza(Vector3 pie)
        {
            if (!gameObject.activeSelf || !anclada || impactoIntentado) return false;
            Vector3 local = transform.InverseTransformPoint(pie);
            if (local.y < -.30f || local.y > 1.35f) return false;
            local.z *= LargoDelModelo / longitud;
            if (!huella.Alcanza(local, out float t)) return false;
            float edadLocal = tiempo - aviso - avance * t;
            if (edadLocal < brote || edadLocal > Permanencia) return false;
            // La onda hiere al irrumpir. Después sólo tocan al gato los tallos que siguen fuera.
            if (edadLocal > brote + .16f)
            {
                int indice = Mathf.Clamp((int)(t * bocas.Length), 0, bocas.Length - 1);
                Vector3 distancia = Vector3.ProjectOnPlane(pie - bocasMundo[indice], Vector3.up);
                if (distancia.sqrMagnitude > .55f * .55f) return false;
            }
            impactoIntentado = true;
            return true;
        }

        void AnimarPiedra(int i, float edad)
        {
            var pieza = lascas[i];
            bool visible = edad >= 0f && edad < Permanencia + Retirada;
            pieza.enabled = visible;
            if (!visible) return;
            // Pesos relativos entre poses consecutivas. Las losas se quedan apoyadas tras el rebote.
            float subir = 1f - Mathf.Pow(1f - Mathf.Clamp01(edad / .14f), 2f);
            float caida = Mathf.Pow(Mathf.Clamp01((edad - .14f) / .18f), 2f);
            float bote = Mathf.SmoothStep(0f, 1f, (edad - .32f) / .09f);
            float apoyo = Mathf.SmoothStep(0f, 1f, (edad - .41f) / .15f);
            pieza.SetBlendShapeWeight(estallar, 100f * subir * (1f - caida));
            pieza.SetBlendShapeWeight(caer, 100f * caida * (1f - bote));
            pieza.SetBlendShapeWeight(rebote, 100f * bote * (1f - apoyo));
            pieza.SetBlendShapeWeight(asentar, 100f * apoyo);
            float cierre = Mathf.SmoothStep(0f, 1f, (edad - Permanencia) / Retirada);
            pieza.transform.localPosition = Asiento(i) - Vector3.up * (.45f * cierre);
        }

        void Animar(float edad, float toque)
        {
            for (int i = 0; i < bocas.Length; i++)
            {
                float t = (i + .5f) / bocas.Length;
                // El hilo recorre toda la orden antes del impacto. La piedra se aparta por delante de la madera.
                float fisura = Mathf.SmoothStep(0f, 1f, ((tiempo - toque) / Mathf.Max(.01f, aviso - toque) - t * .58f) / .22f);
                float local = edad - avance * t;
                float partir = Mathf.SmoothStep(0f, 1f, (local + .065f) / .080f);
                float cierre = Mathf.SmoothStep(0f, 1f, (local - Permanencia - .09f) / (Retirada - .09f));
                falla.SetBlendShapeWeight(claves[i], Mathf.Lerp(30f * fisura, 100f, partir) * (1f - cierre));

                AnimarPiedra(i, local);

                float brotar = Mathf.SmoothStep(0f, 1f, local / (brote * 1.9f));
                float hundir = Mathf.SmoothStep(0f, 1f, (local - Permanencia) / (Retirada * .84f));
                float visible = brotar * (1f - hundir);
                var boca = bocas[i];
                bool fuera = visible > .001f;
                if (boca.gameObject.activeSelf != fuera) boca.gameObject.SetActive(fuera);
                if (!fuera) continue;
                if (vetas[i] >= 0)
                {
                    savia.SetFloat(EdadBrote, local);
                    madera[i].SetPropertyBlock(savia, vetas[i]);
                }
                boca.localPosition = Asiento(i) - Vector3.up * ((1f - visible) * alturas[i]);
                float torsion = (i % 2 == 0 ? 14f : -18f) * (1f - visible);
                boca.localRotation = orientaciones[i] * Quaternion.Euler(0f, torsion, 0f);
                float fase = local * (4.8f + .19f * i) - .78f * i;
                for (int j = 0; j < 4; j++)
                {
                    float peso = Mathf.Max(0f, Mathf.Cos(fase - j * Mathf.PI * .5f));
                    madera[i].SetBlendShapeWeight(oleajes[i,j], 100f * visible * peso);
                }
            }
        }
    }
}
