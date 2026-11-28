using ElBosque.Core;
using UnityEngine;

namespace ElBosque.Regiones.Cumbres
{
    // Sólo vive en la pieza móvil. Marco, pretil, suelo y muro conservan sus transformaciones.
    public sealed class CumbresCierre : MonoBehaviour
    {
        [SerializeField] string clave;
        [SerializeField] Vector3 desplazamiento, bisagra;
        [SerializeField] float giro;
        Vector3 posInicial;
        Quaternion rotInicial;
        float avance;

        public void Configurar(string id, Vector3 traslacion, Vector3 eje, float grados)
        {
            clave = id; desplazamiento = traslacion; bisagra = eje; giro = grados;
        }
        void Awake()
        {
            posInicial = transform.localPosition; rotInicial = transform.localRotation;
            avance = GameState.HasFlag(clave) ? 1f : 0f;
            Colocar(avance);
        }
        void Update()
        {
            if (avance >= 1f || !GameState.HasFlag(clave)) return;
            avance = Mathf.MoveTowards(avance,1f,Time.deltaTime/.75f);
            Colocar(Mathf.SmoothStep(0f,1f,avance));
        }
        void Colocar(float t) => AplicarPose(posInicial,rotInicial,t);

        public void AplicarPose(Vector3 baseLocal,Quaternion rotLocal,float t)
        {
            t=Mathf.Clamp01(t);
            Quaternion rot = Quaternion.AngleAxis(t*giro,Vector3.up);
            // La bisagra está en metros locales del objeto; para un pivote de hoja real se usa cero.
            Vector3 escala = transform.localScale;
            Vector3 correccion = Vector3.Scale(bisagra,escala);
            transform.localPosition = baseLocal + rotLocal*(correccion - rot*correccion + t*desplazamiento);
            transform.localRotation = rotLocal * rot;
        }
    }
}
