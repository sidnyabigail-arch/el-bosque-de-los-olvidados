#if UNITY_EDITOR
using System.Collections;
using System.IO;
using ElBosque.Interaction;
using UnityEngine;
using UnityEngine.InputSystem.LowLevel;

namespace ElBosque.DevTools
{
    /// <summary>Parte exterior de la visita de C04. Solo coloca al gato en el claro inicial. Sube con su propio motor.</summary>
    public abstract class LibraryApproachTest : SandboxSelfTest
    {
        protected IEnumerator WalkLibraryEntrance(string folder, IInteractable door)
        {
            Transform library = GameObject.Find("Mundo/Aldea/Biblioteca de Lira").transform;
            Transform threshold = library.Find("Umbral de entrada");
            var start = library.TransformPoint(new Vector3(0,.09f,-8.18f));
            Teleport(start, library.eulerAngles.y);
            yield return Wait(.9f);
            yield return Overview(folder,library);
            yield return Shot(folder, "01-acceso-desde-claro");
            Vector3 destination = threshold.position - .67f*threshold.forward;
            float before = Motor.transform.position.y;
            float timeout = 9f;
            bool photographedStairs = false;
            while (timeout > 0f)
            {
                Vector3 relative = destination - Motor.transform.position;
                relative.y = 0;
                if (relative.magnitude < .15f) break;
                Vector2 stick = StickFor(relative);
                yield return Hold(stick * (relative.magnitude < .5f ? .60f : 1f), .09f, false, false);
                timeout -= .09f;
                if (!photographedStairs && Motor.transform.position.y - before > .36f)
                {
                    yield return Hold(Vector2.zero,.12f);
                    yield return Shot(folder, "02-subida-con-el-gato");
                    photographedStairs = true;
                }
            }
            yield return Hold(Vector2.zero,.4f);
            var pos = Motor.transform.position;
            Expect(photographedStairs && pos.y-before > .78f &&
                Vector3.ProjectOnPlane(destination-pos, Vector3.up).magnitude < .36f,
                $"Del claro al umbral andando, desnivel {pos.y-before:F2} m y error horizontal {Vector3.ProjectOnPlane(destination-pos,Vector3.up).magnitude:F2} m.");
            Expect(ReferenceEquals(Interactor.Current,door), "Las hojas de la biblioteca se enfocan desde el descansillo.");
            yield return Shot(folder, "03-umbral-exterior");
            if (ReferenceEquals(Interactor.Current,door)) yield return Press(GamepadButton.South);
        }

        IEnumerator Overview(string folder, Transform library)
        {
            var review = new GameObject("Cámara de revisión de la fachada").AddComponent<Camera>();
            try
            {
                review.CopyFrom(View);
                review.depth = View.depth + 5f;
                review.transform.position = library.TransformPoint(new Vector3(-5.9f,6.5f,-12.1f));
                review.transform.LookAt(library.TransformPoint(new Vector3(-.28f,2.63f,-3.05f)));
                review.orthographic = true;
                review.orthographicSize = 4.05f;
                review.nearClipPlane = .10f;
                review.farClipPlane = 60f;
                review.ResetProjectionMatrix();
                yield return Frames(5);
                yield return Shot(folder,"00-fachada-completa");
            }
            finally { Destroy(review.gameObject); }
            yield return Frames(2);
        }

        static IEnumerator Shot(string folder, string name)
        {
            Directory.CreateDirectory(folder);
            ScreenCapture.CaptureScreenshot(Path.Combine(folder,name+".png"));
            yield return Frames(2);
        }
    }
}
#endif
