#if UNITY_EDITOR
using System.Collections;
using System.IO;
using System.Linq;
using ElBosque.Core;
using ElBosque.Interaction;
using ElBosque.Mission;
using ElBosque.Resonance;
using UnityEditor;
using UnityEngine;
using UnityEngine.InputSystem.LowLevel;

namespace ElBosque.DevTools
{
    /// <summary>Comprueba C02.01 con el mando virtual. El guardado de prueba queda en la carpeta de capturas.</summary>
    public class GuestCabinTest : SandboxSelfTest
    {
        static string folder;
        Transform cabin, room;
        GuestShutters shutters;
        BedspreadChoice samples;
        RestPoint bed;
        SkinnedMeshRenderer blanket;
        SaveSystem saves;
        protected override string Title => "Cabaña de huéspedes";

        public static void Run(string output)
        {
            folder = Path.GetFullPath(output);
            Directory.CreateDirectory(folder);
            Launch<GuestCabinTest>();
        }

        void Bind()
        {
            Rebind();
            cabin = GameObject.Find("Mundo/Cabaña de Brumo").transform;
            room = cabin.Find("Ajuar de la cabaña de huéspedes");
            shutters = cabin.GetComponentInChildren<GuestShutters>();
            samples = cabin.GetComponentInChildren<BedspreadChoice>();
            bed = cabin.GetComponentInChildren<RestPoint>();
            blanket = room.Find("Manta").GetComponent<SkinnedMeshRenderer>();
            saves = FindAnyObjectByType<SaveSystem>();
            var serialized = new SerializedObject(saves);
            serialized.FindProperty("fileName").stringValue = Path.Combine(folder, "partida-cabana.json");
            serialized.ApplyModifiedPropertiesWithoutUndo();
        }

        IEnumerator Focus(Interactable target, Vector3 approach)
        {
            Vector3 point = target.InteractionPoint;
            Vector3 feet = point - approach * .65f;
            feet.y = cabin.position.y + .055f;
            Teleport(feet, YawTowards(feet, point));
            yield return WaitFor(() => Reader.IsGameplay && Same(Interactor.Current, target), 3.2f);
            yield return Wait(.35f);
            Expect(Same(Interactor.Current, target), $"Enfoque de {target.name} con el mando: {Describe(Interactor.Current)}");
        }

        IEnumerator Photograph(string name, Vector3 from, Vector3 at, float field = 47f)
        {
            // Una vista fija del objeto permite comparar visualmente las dos hojas y el paño entre pulsaciones.
            var cam = new GameObject("Cámara de control del ajuar").AddComponent<Camera>();
            try
            {
                cam.CopyFrom(View);
                cam.depth = View.depth + 3;
                cam.orthographic = false;
                cam.fieldOfView = field;
                cam.nearClipPlane = .045f;
                cam.transform.position = cabin.TransformPoint(from);
                cam.transform.LookAt(cabin.TransformPoint(at));
                cam.ResetProjectionMatrix();
                yield return Frames(3);
                ScreenCapture.CaptureScreenshot(Path.Combine(folder, name + ".png"));
                yield return Frames(3);
            }
            finally { Destroy(cam.gameObject); }
        }

        IEnumerator WindowPhoto(string name) => Photograph(name, new Vector3(.62f, 1.42f, -1.25f), new Vector3(2.04f, .94f, -.55f));
        IEnumerator ClothPhoto(string name) => Photograph(name, new Vector3(.12f, 1.27f, .16f), new Vector3(-1.40f, .39f, -.85f));

        float LeafAngle() => Quaternion.Angle(Quaternion.identity, shutters.transform.Find("Postigo").localRotation);
        Color Dye()
        {
            var block = new MaterialPropertyBlock();
            blanket.GetPropertyBlock(block);
            return block.GetColor("_BaseColor");
        }

        protected override IEnumerator Checks()
        {
            Bind();
            GameState.TryConsume("bienvenida_valdara");
            foreach (var movie in FindObjectsByType<Cutscene>(FindObjectsInactive.Include))
                if (movie.PlayWhen == "bienvenida_valdara") movie.Resolve();
            int originalCount = cabin.GetComponentsInChildren<Collider>(true).Length;
            Expect(room.GetComponentsInChildren<Collider>(true).Length == 0 && bed.transform.Find("Colchón").GetComponent<Collider>().enabled
                && cabin.Find("Suelo interior").GetComponent<Collider>().enabled, "El ajuar carece de colisiones y se usan el colchón y el suelo físicos originales.");

            yield return Focus(shutters, Vector3.right);
            yield return Photograph("00-desde-la-puerta", new Vector3(.02f, 1.25f, -1.54f), new Vector3(-.08f, .68f, .75f), 72f);
            yield return Photograph("00-desde-la-mesa", new Vector3(1.65f, 1.62f, 1.36f), new Vector3(-.94f, .67f, -.68f), 67f);
            bool offered = Same(Interactor.Current, shutters);
            Expect(offered && shutters.HoldSeconds > 0 && LeafAngle() > 130f, "El cierre averiado se ofrece y ambos postigos empiezan abiertos.");
            if (!offered) yield break;
            yield return WindowPhoto("01-ventana-abierta");
            yield return HoldState(new GamepadState().WithButton(GamepadButton.South), .96f);
            yield return Wait(.60f);
            Expect(GameState.Reached(shutters.PersistentId) && LeafAngle() < .1f && shutters.Prompt.StartsWith("Abrir"), "Mantener arregla el cierre y cierra las hojas.");
            yield return WindowPhoto("02-ventana-arreglada");
            yield return Press(GamepadButton.South);
            yield return Wait(.62f);
            Expect(LeafAngle() > 130f && shutters.Prompt.StartsWith("Cerrar"), "Reapertura mediante la acción de la ventana reparada.");
            yield return Focus(shutters, Vector3.right);
            yield return Press(GamepadButton.South);
            yield return Wait(.62f);
            Expect(LeafAngle() < .1f, "Una segunda pulsación cierra los postigos.");

            yield return Focus(samples, Vector3.forward);
            if (!Same(Interactor.Current, samples)) yield break;
            var colors = new Color[3];
            for (int i = 0; i < colors.Length; i++)
            {
                colors[i] = Dye();
                Expect(samples.Selected == i && Interactor.CurrentAvailability == Availability.Ready, $"La muestra {i + 1} se ofrece: {Describe(Interactor.Current)}");
                yield return ClothPhoto("03-pano-" + new[] { "salvia", "granada", "trigo" }[i]);
                if (i < 2) yield return Press(GamepadButton.South);
                yield return Frames(3);
            }
            Expect(colors[0] != colors[1] && colors[1] != colors[2] && colors[0] != colors[2], "Los tres colores del material sobre la cama se distinguen.");

            yield return Focus(bed, Vector3.left);
            Expect(Same(Interactor.Current, bed) && Interactor.CurrentAvailability == Availability.Blocked, "La cama conserva su interacción de descanso antes del arraigo.");

            int savesBefore = saves.SavesWritten;
            saves.RequestSave("Prueba de los postigos y el telar");
            yield return WaitFor(() => saves.SavesWritten > savesBefore, 4f);
            Expect(saves.SavesWritten > savesBefore, "La partida de control se guarda a través de SaveSystem.");
            if (saves.SavesWritten <= savesBefore) yield break;

            // Se alteran las dos elecciones antes de cargar para distinguir una restauración de una mera recarga.
            yield return Focus(shutters, Vector3.right);
            if (!Same(Interactor.Current, shutters)) yield break;
            yield return Press(GamepadButton.South);
            yield return Wait(.6f);
            yield return Focus(samples, Vector3.forward);
            if (!Same(Interactor.Current, samples)) yield break;
            yield return Press(GamepadButton.South);
            Expect(LeafAngle() > 130f && samples.Selected == 0, "Se cambian ventana y paño después del guardado.");
            bool loaded = saves.Load();
            Expect(loaded, "Se recarga la partida de control.");
            if (!loaded) yield break;
            yield return Frames(12);
            Bind();
            yield return Wait(.5f);
            Expect(GameState.Reached(shutters.PersistentId) && LeafAngle() < .1f && shutters.Prompt.StartsWith("Abrir"), "Tras cargar, la ventana está arreglada y cerrada.");
            Expect(samples.Selected == 2 && Dye() == colors[2], "Tras cargar, el paño conserva el tinte trigo en la malla.");
            Expect(cabin.GetComponentsInChildren<Collider>(true).Length == originalCount && room.GetComponentsInChildren<Collider>(true).Length == 0,
                "El número de colisiones de la cabaña sigue igual después de interactuar y cargar.");
            yield return CheckSleepBreathing();
        }

        IEnumerator CheckSleepBreathing()
        {
            // Se prepara la víspera, ya probada por el recorrido S03–S07. La cama se activa con el mando.
            GameState.TryConsume("valdara.corto_caja_testigos");
            GameState.SetFlag("prueba_cinta_preservada");
            FindAnyObjectByType<NightSequence>().BeginNightForChoice();
            AnchorNetwork.TryActivate(FindObjectsByType<AnchorSite>().First(s => s.PersistentId == "valdara.ancla_deposito"));
            var acting = FindAnyObjectByType<BedPerformance>();
            var film = acting.GetComponent<Cutscene>();
            var face = Motor.GetComponentsInChildren<SkinnedMeshRenderer>(true).First(s => s.sharedMesh && s.sharedMesh.name == "Gato_Malla");
            var head = face.bones.First(bone => bone && bone.name == "Head");
            var block = new MaterialPropertyBlock();
            Texture FaceTexture()
            {
                face.GetPropertyBlock(block, 0);
                return block.GetTexture("_BaseMap") ?? face.sharedMaterial.GetTexture("_BaseMap");
            }
            Texture daytime = FaceTexture();
            float highHead = float.NegativeInfinity, lowHead = float.PositiveInfinity;
            float highCover = float.NegativeInfinity, lowCover = float.PositiveInfinity;
            bool exhale = false, inhale = false, shut = true;
            int count = 0;
            var drawn = new Mesh();
            yield return Focus(bed, Vector3.left);
            if (!Same(Interactor.Current, bed)) { Destroy(drawn); yield break; }
            yield return Press(GamepadButton.South);
            yield return WaitFor(() => film.ShowingSteps, 4f);
            Expect(film.ShowingSteps, "Se ha iniciado Tres golpes desde la cama con el mando.");
            if (!film.ShowingSteps) { Destroy(drawn); yield break; }
            try
            {
                while (film.ShowingSteps && film.CurrentTime < 3.2f)
                {
                    // Después de LateUpdate, con el cuerpo quieto y la manta ya extendida.
                    yield return new WaitForEndOfFrame();
                    float t = film.CurrentTime;
                    if (t < 1.40f || t > 3.17f) continue;
                    blanket.BakeMesh(drawn);
                    drawn.RecalculateBounds();
                    float top = blanket.transform.TransformPoint(drawn.bounds.center + Vector3.up * drawn.bounds.extents.y).y;
                    lowCover = Mathf.Min(lowCover, top); highCover = Mathf.Max(highCover, top);
                    lowHead = Mathf.Min(lowHead, head.position.y); highHead = Mathf.Max(highHead, head.position.y);
                    var current = FaceTexture();
                    shut &= current && current.name == "GatoDormido";
                    count++;
                    if (!exhale && t >= 2.05f) { ScreenCapture.CaptureScreenshot(Path.Combine(folder, "04-respiracion-exhala.png")); exhale = true; }
                    if (!inhale && t >= 2.86f) { ScreenCapture.CaptureScreenshot(Path.Combine(folder, "04-respiracion-inhala.png")); inhale = true; }
                }
            }
            finally { Destroy(drawn); }
            float headMillimetres = (highHead - lowHead) * 1000, coverMillimetres = (highCover - lowCover) * 1000;
            Expect(count >= 5 && inhale && exhale && headMillimetres > 2 && coverMillimetres > 4,
                $"Respiración sobre la cama, medidas en {count} fotogramas: cabeza {headMillimetres:F1} mm y manta {coverMillimetres:F1} mm.");
            Expect(shut && count >= 5, "El soporte de material de la cara usa la textura dormida durante el sueño.");
            yield return WaitFor(() => acting.KnockCount == 3, 3f);
            Expect(acting.KnockCount == 3 && film.CurrentTime >= 3.79f, "El tercer golpe llega antes de levantarse.");
            float minimum = float.PositiveInfinity;
            float end = Time.unscaledTime + 8f;
            int returnSamples = 0;
            while (film.IsPlaying && Time.unscaledTime < end)
            {
                yield return new WaitForEndOfFrame();
                if(film.CurrentTime < 4.95f) continue;
                minimum = Mathf.Min(minimum, Vector3.Distance(Camera.main.transform.position, head.position));
                returnSamples++;
            }
            Expect(returnSamples >= 5 && minimum > .6f,
                $"La vuelta a TER deja al menos {minimum:F2} m entre cámara y cabeza del gato en {returnSamples} fotogramas.");
            Expect(!film.IsPlaying && FaceTexture() == daytime, "El despertar restituye la textura facial de la vigilia.");
            ScreenCapture.CaptureScreenshot(Path.Combine(folder, "05-despierto-en-TER.png"));
            yield return Frames(3);
        }
    }
}
#endif
