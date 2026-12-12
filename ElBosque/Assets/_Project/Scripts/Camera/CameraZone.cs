using System.Collections.Generic;
using UnityEngine;

namespace ElBosque.Cameras
{
    /// <summary>
    /// Volumen que solicita tercera persona al entrar (§11.2). Para salir hay que superar un margen
    /// mayor que el de entrada, de modo que detenerse en un umbral no alterna TER e ISO (§11.8). Puede tener huecos
    /// (<see cref="cutouts"/>) donde vuelve la isométrica, con el mismo margen.
    /// </summary>
    [RequireComponent(typeof(BoxCollider))]
    public class CameraZone : MonoBehaviour
    {
        static readonly List<CameraZone> all = new List<CameraZone>();

        [SerializeField] string zoneId;
        [Tooltip("Su eje Z es la orientación base de la mirada en TER. Vacío = este objeto.")]
        [SerializeField] Transform baseForward;
        [Tooltip("Metros que hay que alejarse del volumen para volver a ISO.")]
        [SerializeField] float exitMargin = 0.6f;
        [Tooltip("Usar un ángulo de llegada propio para encuadrar la sala.")]
        [SerializeField] bool frameEntrance;
        [Tooltip("En un corredor, mira hacia la salida opuesta al extremo por el que se entra.")]
        [SerializeField] bool encuadrarSegunUmbral;
        [SerializeField, Range(-15f,25f)] float entrancePitch;
        public float InitialPitch(float rigPitch) => frameEntrance ? entrancePitch : rigPitch;

        [Tooltip("Zona al aire libre (un bosque, un camino): la cámara gira sin tope, sigue el rumbo del gato y se aleja más.")]
        [SerializeField] bool openAir;
        [Tooltip("Permite el pulso de resonancia en TER mientras esta zona gobierna la cámara estable.")]
        [SerializeField] bool allowTerResonance;
        [Tooltip("Centros consecutivos de la senda, en el espacio de la zona y separados un metro. La cámara puede encuadrar la siguiente curva al caminar.")]
        [SerializeField] Vector2[] ejeDelSendero;
        [Tooltip("Huecos del volumen, en su espacio local, donde no hay tercera persona (el claro del mojón del sendero, que es de " +
                 "combate: allí la cámara es isométrica). Se sale al hueco con el mismo margen que al salir del volumen.")]
        [SerializeField] Bounds[] cutouts = new Bounds[0];

        BoxCollider volume;

        public static IReadOnlyList<CameraZone> All => all;
        public string ZoneId => zoneId;
        public bool OpenAir => openAir;
        public bool AllowTerResonance => allowTerResonance;
        public float BaseYaw => (baseForward != null ? baseForward : transform).eulerAngles.y;

        // El BoxCollider del interior define sus límites y la salida conserva la histéresis de TER.
        public void ConfigureInterior(string id, float pitch = 8f, Transform forward = null, bool allowResonance = false)
        {
            // Un padre inactivo retrasa Awake hasta que se abre la puerta.
            volume = GetComponent<BoxCollider>();
            volume.isTrigger = true;
            zoneId = id;
            baseForward = forward;
            frameEntrance = true;
            entrancePitch = Mathf.Clamp(pitch, -15f, 25f);
            openAir = false;
            allowTerResonance = allowResonance;
        }

        public bool ProtegerGiroDeGaleria { get; private set; }
        internal CameraZone GaleriaContigua { get; set; }

        public void ConfigurarGaleriaDelPacto()
        {
            volume = GetComponent<BoxCollider>();
            volume.size = new Vector3(2.05f, 3.2f, 8f);
            exitMargin = .08f;
            encuadrarSegunUmbral = true;
            allowTerResonance = true;
            ProtegerGiroDeGaleria = true;
        }

        public bool EntraPorElFondo(Vector3 posicion)
        {
            return encuadrarSegunUmbral && !openAir && transform.InverseTransformPoint(posicion).z > volume.center.z;
        }

        // Solo interviene sobre la tierra del camino inicial. La hierba, los claros y los
        // cruces conservan el seguimiento libre. El sentido sale de la mirada del jugador.
        public bool EncuadrarCurva(Vector3 posicion, Vector3 paso, float mirada, out float giro)
        {
            giro = 0f;
            if (ejeDelSendero == null || ejeDelSendero.Length < 5) return false;
            Vector3 local = transform.InverseTransformPoint(posicion);
            var suelo = new Vector2(local.x, local.z);
            int cercano = -1;
            float distancia = 1.1f * 1.1f;
            for (int i = 0; i < ejeDelSendero.Length; i++)
            {
                float d = (suelo - ejeDelSendero[i]).sqrMagnitude;
                if (d >= distancia) continue;
                distancia = d;
                cercano = i;
            }
            if (cercano < 1 || cercano >= ejeDelSendero.Length - 1) return false;
            Vector2 tangente = ejeDelSendero[cercano + 1] - ejeDelSendero[cercano - 1];
            Vector3 frente = Quaternion.Euler(0f, mirada, 0f) * Vector3.forward;
            Vector3 rumbo = transform.TransformDirection(new Vector3(tangente.x, 0f, tangente.y)).normalized;
            float alineacion = Vector3.Dot(frente, rumbo);
            // Al mirar fuera del camino se conserva el seguimiento ordinario. Un paso
            // lateral mientras se mira a lo largo de él no debe hacer girar la cámara.
            if (Mathf.Abs(alineacion) < .45f) return false;
            if (Vector3.Dot(paso.normalized, frente) < .50f) return true;
            int delante = Mathf.Clamp(cercano + (alineacion > 0f ? 4 : -4), 0, ejeDelSendero.Length - 1);
            Vector2 destino = ejeDelSendero[delante] - suelo;
            if (destino.sqrMagnitude < 1f) return true;
            Vector3 direccion = transform.TransformDirection(new Vector3(destino.x, 0f, destino.y));
            giro = Vector3.SignedAngle(frente, direccion, Vector3.up);
            return true;
        }

        void Awake()
        {
            volume = GetComponent<BoxCollider>();
            volume.isTrigger = true;
        }

        void OnEnable() => all.Add(this);

        void OnDisable() => all.Remove(this);

        public bool Contains(Vector3 point, bool withExitMargin)
        {
            // En el umbral compartido se cede el control a la galería. La consulta
            // física del clima (sin margen de salida) conserva el volumen real.
            if (withExitMargin && GaleriaContigua && GaleriaContigua.Contains(point, false)) return false;
            Vector3 p = transform.InverseTransformPoint(point);
            Vector3 local = p - volume.center;
            Vector3 half = volume.size * 0.5f;
            if (withExitMargin) half += Vector3.one * exitMargin;
            if (Mathf.Abs(local.x) > half.x || Mathf.Abs(local.y) > half.y || Mathf.Abs(local.z) > half.z) return false;
            if (cutouts == null) return true;
            foreach (Bounds cutout in cutouts)
            {
                // Dentro de la zona, para salir al hueco hay que entrar en él el margen de salida (no alterna en el borde).
                Vector3 inner = cutout.extents - (withExitMargin ? Vector3.one * exitMargin : Vector3.zero);
                Vector3 d = p - cutout.center;
                if (Mathf.Abs(d.x) < inner.x && Mathf.Abs(d.y) < inner.y && Mathf.Abs(d.z) < inner.z) return false;
            }
            return true;
        }
    }
}
