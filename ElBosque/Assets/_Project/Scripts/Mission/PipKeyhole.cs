using ElBosque.Cameras;
using ElBosque.Interaction;
using ElBosque.UI;
using UnityEngine;
using UnityEngine.UIElements;

namespace ElBosque.Mission
{
    /// <summary>La habitación de C02.04 existe solo mientras se mira por la ranura.
    /// No tiene diálogo ni reloj propios que puedan bloquear la salida de INS.</summary>
    [DefaultExecutionOrder(210)]
    [RequireComponent(typeof(InspectionPoint))]
    public sealed class PipKeyhole : MonoBehaviour
    {
        [SerializeField] CameraDirector director;
        [SerializeField] GameObject room;
        [SerializeField] Animator echo;
        [SerializeField] Transform arm, elbow, wrist, place;
        [SerializeField] Transform[] thighs, knees, feet;
        [SerializeField] MeshFilter flame;

        InspectionPoint point;
        Mesh flameShape;
        Image aperture;
        Texture2D wood;
        float elapsed;

        void Awake()
        {
            point = GetComponent<InspectionPoint>();
            room.SetActive(false);
        }

        void LateUpdate()
        {
            // El director se actualiza a 100. Iluminar antes de que el ojo alcance la madera
            // y conservar el comedor mientras el gato se retira, también al cancelar.
            bool watching = director.Target == CameraDirector.Mode.Ins &&
                (director.ActiveInspection == point || (!director.IsCameraSafe && director.Zone &&
                    director.Zone.ZoneId == "valdara.porche_pip"));
            ShowAperture(director.ActiveInspection == point);
            if (!watching && (director.IsCameraSafe || !room.activeSelf))
            {
                if (room.activeSelf) room.SetActive(false);
                return;
            }

            bool quiet = Vfx.Vfx.ReducedMotion;
            if (!room.activeSelf)
            {
                if (!flameShape) flame.sharedMesh = flameShape = MakeFlame();
                room.SetActive(true);
                elapsed = 0f;
                echo.Play("Hablar", 0, 0f);
                echo.Update(0f);
            }
            echo.speed = quiet ? 0f : 1f;
            if (director.ActiveInspection == point) elapsed += Time.deltaTime;

            // El banco queda detrás de la mesa. Los muslos apuntan hacia delante y
            // las pantorrillas caen a ambos lados de la traviesa.
            for (int i = 0; i < thighs.Length; i++)
            {
                Aim(thighs[i], knees[i], echo.transform.forward + Vector3.down * .11f);
                Aim(knees[i], feet[i], Vector3.down + echo.transform.forward * .18f);
            }

            // El eco vuelve al mismo punto de la tabla. En modo reducido se conserva
            // la postura final desde el primer fotograma. La vela nunca oscila.
            float t = Mathf.Repeat(elapsed, 2.8f);
            float reach = quiet ? 1f : Mathf.SmoothStep(0, 1, Mathf.InverseLerp(.08f, .62f, t)) *
                                        Mathf.SmoothStep(1, 0, Mathf.InverseLerp(1.58f, 2.26f, t));
            if (reach > 0f) TouchTable(Vector3.Lerp(wrist.position, place.position, reach));
        }

        static void Aim(Transform bone, Transform end, Vector3 direction)
        {
            bone.rotation = Quaternion.FromToRotation(end.position - bone.position, direction) * bone.rotation;
        }

        // El codo gira en su plano natural. Se mantienen las longitudes del modelo de Pip.
        void TouchTable(Vector3 target)
        {
            Vector3 delta = target - arm.position;
            float a = Vector3.Distance(arm.position, elbow.position);
            float b = Vector3.Distance(elbow.position, wrist.position);
            if (delta.sqrMagnitude < 1e-6f || Mathf.Min(a, b) < .001f) return;
            Vector3 axis = delta.normalized;
            float d = Mathf.Clamp(delta.magnitude, Mathf.Abs(a - b) + .0001f, a + b - .0001f);
            float along = (a * a - b * b + d * d) / (2f * d);
            float side = Mathf.Sign(Vector3.Dot(arm.position - echo.transform.position, echo.transform.right));
            Vector3 pole = Vector3.ProjectOnPlane(Vector3.down + echo.transform.right * (.65f * side), axis).normalized;
            Aim(arm, elbow, axis * along + pole * Mathf.Sqrt(Mathf.Max(0f, a * a - along * along)));
            Aim(elbow, wrist, arm.position + axis * d - elbow.position);
        }

        // Una gota de 65 mm, abombada en la base y afinada hacia la punta.
        // Se crea una vez al mirar, sin guardar otra malla en los recursos del juego.
        static Mesh MakeFlame()
        {
            const int sides = 16;
            float[] height = { 0f, .006f, .017f, .029f, .044f, .055f, .065f };
            float[] radius = { .001f, .010f, .013f, .010f, .0055f, .0023f, 0f };
            Vector3[] vertices = new Vector3[height.Length * sides];
            int[] indices = new int[(height.Length - 1) * sides * 6];
            int index = 0;
            for (int j = 0; j < height.Length; ++j)
            for (int i = 0; i < sides; ++i)
            {
                float angle = 2 * Mathf.PI * i / sides;
                int k = j * sides + i, next = j * sides + (i + 1) % sides;
                vertices[k] = new Vector3(radius[j] * Mathf.Cos(angle) + height[j] * height[j] * 1.4f,
                                          height[j], radius[j] * Mathf.Sin(angle));
                if (j == 0) continue;
                indices[index++] = k - sides; indices[index++] = k; indices[index++] = next;
                indices[index++] = k - sides; indices[index++] = next; indices[index++] = next - sides;
            }
            var mesh = new Mesh { name = "Llama quieta", vertices = vertices, triangles = indices };
            mesh.RecalculateNormals();
            mesh.RecalculateBounds();
            return mesh;
        }

        // El ojo se apoya en la bocallave solo al terminar la aproximación. El comedor
        // sigue en el mundo y se puede mirar alrededor. El borde queda antes del texto.
        void ShowAperture(bool visible)
        {
            if (!visible)
            {
                if (aperture?.parent != null) aperture.RemoveFromHierarchy();
                return;
            }
            if (aperture?.panel != null) return;
            var hud = FindAnyObjectByType<HudView>();
            if (!hud || hud.Root == null) return;
            if (aperture == null)
            {
                wood = MakeAperture();
                aperture = new Image
                {
                    name = "bocallavePip", image = wood, pickingMode = PickingMode.Ignore,
                    scaleMode = ScaleMode.StretchToFill,
                    style = { position = Position.Absolute, left = 0, top = 0, right = 0, bottom = 0 }
                };
                aperture.RegisterCallback<GeometryChangedEvent>(evt => FitAperture(evt.newRect));
            }
            FitAperture(hud.Root.contentRect);
            hud.Root.Insert(0, aperture);
        }

        void FitAperture(Rect area)
        {
            // Recortar a ambos lados, sin aplastar el círculo en 4:3 o en ultrapanorámico.
            if (area.height <= 0f) return;
            float width = area.width / area.height * wood.height / wood.width;
            aperture.uv = new Rect((1f - width) * .5f, 0f, width, 1f);
        }

        static Texture2D MakeAperture()
        {
            const int height = 320, width = height * 3;
            var mask = new Texture2D(width, height, TextureFormat.RGBA32, false)
            {
                name = "Nogal de la bocallave", wrapMode = TextureWrapMode.Clamp, filterMode = FilterMode.Bilinear
            };
            var pixels = new Color32[width * height];
            for (int row = 0; row < height; row++)
            {
                float y = 1f - (row + .5f) / height;
                float bend = .011f * Mathf.Sin(y * 7f) + .004f * Mathf.Sin(y * 17f);
                for (int col = 0; col < width; col++)
                {
                    // Descentrar hacia la vela. Círculo y cola acampanada comparten
                    // un bisel cálido que se pierde entre las vetas fuera de foco.
                    float x = (col + .5f - width * .5f) / height + .077f;
                    float circle = Mathf.Sqrt(x * x + (y - .436f) * (y - .436f)) - .359f;
                    float stem = Mathf.Max(Mathf.Abs(x) - .112f - .80f * (y - .765f), y - .867f);
                    float d = Mathf.Min(circle, stem);
                    if (d <= -.012f) continue;
                    float grain = Mathf.Sin((x + bend) * 87f + Mathf.Sin(x * 43f + y * 3f)) +
                                  .45f * Mathf.Sin((x + bend) * 213f);
                    float edge = Mathf.Clamp01(1f - Mathf.Abs(d - .020f) * 65f);
                    float glow = Mathf.Clamp01(1f - d * 2.5f);
                    float light = (16f + 4f * grain) * glow + edge * edge * (33f - x * 31f);
                    float alpha = Mathf.SmoothStep(0f, 1f, Mathf.InverseLerp(-.012f, .012f, d));
                    pixels[row * width + col] = new Color32((byte)(12f + light), (byte)(7f + light * .56f),
                        (byte)(5f + light * .27f), (byte)(255f * alpha));
                }
            }
            mask.SetPixels32(pixels);
            mask.Apply(false, true);
            return mask;
        }

        void OnDisable()
        {
            ShowAperture(false);
            if (room) room.SetActive(false);
        }

        void OnDestroy()
        {
            if (wood) Destroy(wood);
            if (flameShape) Destroy(flameShape);
        }
    }
}
