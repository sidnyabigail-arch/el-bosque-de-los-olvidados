#if UNITY_EDITOR || DEBUG
using System.Collections;
using System.IO;
using ElBosque.Cameras;
using ElBosque.Combat;
using ElBosque.Core;
using ElBosque.Interaction;
using ElBosque.Resonance;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.InputSystem.LowLevel;

namespace ElBosque.DevTools
{
    /// <summary>
    /// Transiciones del molino de Valdara (R1, ronda 2): entrar y salir por la puerta (ISO ↔ TER) cruzando el umbral en los
    /// dos sentidos, cargar partida dentro del vestíbulo (también con la caja ya desplazada) y dentro del cuarto, accionar la
    /// palanca desde la caja, cruzar la compuerta, y el pulso de la campanilla (permitido solo en el cuarto, tras cargar y al
    /// entrar por ambos lados). Además comprueba que la pista de la palanca no brilla al llegar, sube tras la espera y se
    /// apaga al salir. La partida del jugador se copia al empezar y se restaura al acabar. Uso en Play con Valdara recién
    /// abierta: <c>ElBosque.DevTools.MolinoTransicionTest.Run();</c>
    /// </summary>
    public class MolinoTransicionTest : SandboxSelfTest
    {
        CameraDirector director;
        SaveSystem saves;
        Transform mill;
        string backup;

        protected override string Title => "Molino: transiciones";

        public static void Run() => Launch<MolinoTransicionTest>();

        protected override IEnumerator Checks()
        {
            Bind();
            backup = saves.FilePath + ".respaldo-molino";
            if (saves.HasSave) File.Copy(saves.FilePath, backup, true);
            else backup = null;
            // La bienvenida y sus cortos no son parte de esta prueba.
            GameState.TryConsume("bienvenida_valdara");
            foreach (var cutscene in FindObjectsByType<ElBosque.Mission.Cutscene>(FindObjectsInactive.Include))
                if (cutscene.PlayWhen == "bienvenida_valdara") cutscene.Resolve();
            try
            {
                yield return Entrada();
                yield return DentroDelVestibulo();
                yield return Palanca();
                yield return Cuarto();
            }
            finally
            {
                if (backup != null)
                {
                    File.Copy(backup, saves.FilePath, true);
                    File.Delete(backup);
                }
                else saves.DeleteSave();
            }
        }

        void Bind()
        {
            Rebind();
            director = FindAnyObjectByType<CameraDirector>();
            saves = FindAnyObjectByType<SaveSystem>();
            mill = GameObject.Find("Mundo/Molino").transform;
        }

        Vector3 En(float x, float z, float y = 0f) => mill.TransformPoint(new Vector3(x, y, z));
        float Dentro => mill.InverseTransformPoint(Motor.transform.position).z;
        string Zona => director.Zone ? director.Zone.ZoneId : "(sin zona)";

        IEnumerator Llevar(float x, float z, float yaw, float y = 0f)
        {
            Teleport(En(x, z, y), yaw);
            yield return Frames(3);
            yield return Wait(.8f);
        }

        IEnumerator Caminar(Vector3 direccion, float segundos, System.Func<bool> llegada = null)
        {
            for (float t = 0f; t < segundos && (llegada == null || !llegada()); t += Time.deltaTime)
            {
                InputSystem.QueueStateEvent(Pad, new GamepadState { leftStick = StickFor(direccion) });
                yield return null;
            }
            InputSystem.QueueStateEvent(Pad, new GamepadState());
            yield return Frames(3);
        }

        IEnumerator Camara(CameraDirector.Mode modo) =>
            WaitFor(() => director.Target == modo && director.IsCameraSafe, 3f);

        IEnumerator Entrada()
        {
            GameState.SetFlag("amanecer");
            GameState.SetFlag("brumo_mapa");
            // P07 prueba el encuentro completo. Aquí partimos del patio ya resuelto.
            GameState.SetFlag("valdara.molino.raiz_del_canal");
            // La victoria es un evento consumido. EncounterController lo lee al cargar
            // la escena para desarmar la Corteza y dejar libre la cámara del umbral.
            GameState.TryConsume("valdara.molino.defensa");
            const string patio = "molino-patio-resuelto";
            saves.RequestSave(patio);
            yield return WaitFor(() => !saves.SavePending, 4f);
            bool cargado = saves.LastLabel == patio && saves.Load();
            Expect(cargado, "Se carga el estado posterior a la defensa del canal");
            if (!cargado) yield break;
            yield return Frames(8);
            Bind();
            var defensa = System.Array.Find(FindObjectsByType<EncounterController>(FindObjectsInactive.Include),
                e => e.PersistentId == "valdara.molino.defensa");
            Expect(defensa && defensa.Current == EncounterController.State.Completed,
                "La defensa del canal ya ha terminado al llegar a la puerta");
            Door puerta = null;
            foreach (Door d in FindObjectsByType<Door>())
                if (d.PersistentId == "valdara.molino.puerta") puerta = d;
            Expect(puerta != null, "La puerta del molino existe");
            yield return Llevar(0f, -.75f, mill.eulerAngles.y);
            yield return Camara(CameraDirector.Mode.Iso);
            Expect(Same(Interactor.Current, puerta) && Interactor.CurrentAvailability == Availability.Ready,
                $"El patio resuelto permite abrir la puerta ({Interactor.BlockedReason ?? Describe(Interactor.Current)})");
            yield return Press(GamepadButton.South);
            yield return Wait(.7f);
            Expect(puerta.IsOpen, $"La puerta se abre desde el patio ({Describe(Interactor.Current)})");

            // Entrar y salir dos veces, cruzando el sillar del umbral andando.
            for (int vez = 1; vez <= 2; vez++)
            {
                yield return Caminar(mill.forward, 1.6f);
                yield return Camara(CameraDirector.Mode.Ter);
                Expect(Dentro > .5f && director.Target == CameraDirector.Mode.Ter && Zona == "valdara.molino.vestibulo",
                    $"Entrada {vez}: cruza el umbral y la cámara pasa a TER (z = {Dentro:0.00}, zona {Zona})");
                Expect(Motor.transform.position.y > -.05f && Motor.transform.position.y < .2f,
                    $"Entrada {vez}: el gato sigue a ras de suelo (y = {Motor.transform.position.y:0.00})");
                yield return Caminar(-mill.forward, 2.4f, () => Dentro <= -.85f);
                yield return Camara(CameraDirector.Mode.Iso);
                Expect(Dentro < -.3f && director.Target == CameraDirector.Mode.Iso,
                    $"Salida {vez}: vuelve a cruzar el umbral hacia fuera y la cámara vuelve a ISO (z = {Dentro:0.00})");
            }
        }

        IEnumerator GuardarYCargar(string etiqueta)
        {
            saves.RequestSave(etiqueta);
            yield return WaitFor(() => !saves.SavePending, 3f);
            Vector3 antes = Motor.transform.position;
            Teleport(En(0f, -3f), 0f);
            yield return Wait(.5f);
            Expect(saves.Load(), "Carga: " + etiqueta);
            yield return Wait(2f);
            Bind();
            yield return Camara(CameraDirector.Mode.Ter);
            Expect(Vector3.Distance(antes, Motor.transform.position) < .6f,
                $"{etiqueta}: reaparece donde se guardó ({mill.InverseTransformPoint(Motor.transform.position).ToString("0.0")})");
            Expect(director.Target == CameraDirector.Mode.Ter && director.IsCameraSafe,
                $"{etiqueta}: cámara TER estable (mira hacia {(Vector3.Dot(View.transform.forward, mill.forward) > 0f ? "el fondo" : "la puerta")})");
        }

        IEnumerator Pulso(string etiqueta, bool debeSonar)
        {
            var pulso = FindAnyObjectByType<ResonancePulse>();
            yield return WaitFor(() => pulso.CooldownRemaining <= 0f, 6f);
            int antes = pulso.PulsesFired;
            yield return Press(GamepadButton.North);
            yield return Wait(.4f);
            Expect((pulso.PulsesFired > antes) == debeSonar,
                $"{etiqueta}: la campanilla {(debeSonar ? "suena" : "no suena")} (zona {Zona}, pulsos {pulso.PulsesFired - antes})");
        }

        IEnumerator DentroDelVestibulo()
        {
            yield return Llevar(0f, 3f, mill.eulerAngles.y);
            yield return Camara(CameraDirector.Mode.Ter);
            yield return Pulso("Vestíbulo", false);
            yield return GuardarYCargar("molino-vestibulo");
            var palanca = GameObject.Find("Mundo/Molino/Palanca alta");
            var resalte = palanca.GetComponent<PalancaResalte>();
            var pista = palanca.GetComponent<PalancaPista>();
            Expect(resalte && pista, "La palanca tiene resalte y pista");
            yield return Wait(1f);
            Expect(pista.Intensidad == 0f && resalte.Intensidad == 0f, "Recién llegado, el pomo no brilla");
            // Medir los tiempos del componente instalado, también si se juega con movimiento reducido.
            yield return WaitFor(() => pista.Espera >= 44f, 48f);
            Expect(pista.Espera >= 44f && pista.Intensidad == 0f && resalte.Intensidad == 0f,
                "A los 44 s el pomo sigue apagado");
            yield return WaitFor(() => pista.Espera >= 51f, 9f);
            float mitad = ElBosque.Vfx.Vfx.ReducedMotion ? .6f : .3f;
            Expect(Mathf.Abs(pista.Intensidad - mitad) < .05f && Mathf.Abs(resalte.Intensidad - mitad) < .05f,
                $"A los 51 s el pomo tiene la intensidad prevista ({resalte.Intensidad:0.00}, esperada {mitad:0.00})");
            yield return WaitFor(() => pista.Espera >= 57f, 8f);
            Expect(Mathf.Abs(pista.Intensidad - .6f) < .05f && Mathf.Abs(resalte.Intensidad - .6f) < .05f,
                $"Sin avanzar, el pomo sube hasta ≈0,6 (pista {pista.Intensidad:0.00}, pomo {resalte.Intensidad:0.00})");
            yield return Llevar(0f, -2f, mill.eulerAngles.y);
            yield return Wait(.3f);
            Expect(pista.Intensidad == 0f && resalte.Intensidad == 0f, "Al salir del vestíbulo se apaga");

            // Caja ya desplazada hasta su tope: al cargar, sigue allí.
            var caja = GameObject.Find("Mundo/Molino/Caja con asas").GetComponent<RailPushable>();
            yield return Llevar(0f, 3f, mill.eulerAngles.y);
            GameState.SetValue(caja.PersistentId, 100f);
            yield return GuardarYCargar("molino-caja-desplazada");
            caja = GameObject.Find("Mundo/Molino/Caja con asas").GetComponent<RailPushable>();
            Expect(caja.AtEnd, $"La caja desplazada sigue en su tope tras cargar (recorrido {caja.Travelled:0.00})");
        }

        IEnumerator Palanca()
        {
            var caja = GameObject.Find("Mundo/Molino/Caja con asas").GetComponent<RailPushable>();
            Vector3 sobre = mill.InverseTransformPoint(caja.transform.position);
            yield return Llevar(sobre.x, sobre.z, mill.eulerAngles.y, .52f);
            var palanca = GameObject.Find("Mundo/Molino/Palanca alta").GetComponent<Lever>();
            Expect(Same(Interactor.Current, palanca), $"Desde la caja se ofrece la palanca: {Describe(Interactor.Current)}");
            yield return Press(GamepadButton.South);
            yield return Wait(1.5f);
            var compuerta = GameObject.Find("Mundo/Molino/Muro divisorio/Compuerta del cuarto").GetComponent<SlidingGate>();
            Expect(palanca.IsOn && compuerta.IsOpen, "La palanca abre la compuerta");
            var resalte = palanca.GetComponent<PalancaResalte>();
            Expect(resalte.Intensidad == 0f, "Accionada, el pomo no brilla");
        }

        IEnumerator Cuarto()
        {
            // Entrar por la compuerta desde el vestíbulo.
            yield return Llevar(-2f, 6.5f, mill.eulerAngles.y);
            yield return Camara(CameraDirector.Mode.Ter);
            yield return Caminar(mill.forward, 2.2f);
            yield return Camara(CameraDirector.Mode.Ter);
            Expect(Dentro > 8f && Zona == "valdara.molino.cuarto", $"Cruza la compuerta hasta el cuarto (z = {Dentro:0.00}, zona {Zona})");
            yield return Pulso("Cuarto, entrando desde el vestíbulo", true);
            yield return Caminar(-mill.forward, 2.4f);
            Expect(Dentro < 7.3f && Zona == "valdara.molino.vestibulo", $"Vuelve al vestíbulo por la compuerta (z = {Dentro:0.00})");
            yield return Caminar(mill.forward, 2.4f);
            Expect(Zona == "valdara.molino.cuarto", $"Entra de nuevo en el cuarto (z = {Dentro:0.00})");
            yield return Pulso("Cuarto, segunda entrada", true);

            // Cargar dentro del cuarto, al fondo, y volver a la compuerta andando desde el otro lado.
            yield return Llevar(-.5f, 11f, mill.eulerAngles.y);
            yield return GuardarYCargar("molino-cuarto");
            Expect(Zona == "valdara.molino.cuarto", $"Tras cargar, la zona sigue siendo el cuarto ({Zona})");
            var compuerta = GameObject.Find("Mundo/Molino/Muro divisorio/Compuerta del cuarto").GetComponent<SlidingGate>();
            Expect(compuerta.IsOpen, "Tras cargar, la compuerta sigue abierta");
            yield return Pulso("Cuarto, tras cargar", true);
            yield return Llevar(-2f, 9.5f, mill.eulerAngles.y + 180f);
            yield return Camara(CameraDirector.Mode.Ter);
            yield return Caminar(-mill.forward, 2.2f);
            Expect(Dentro < 7.3f, $"Desde el fondo se sale por la compuerta (z = {Dentro:0.00})");
            yield return Caminar(mill.forward, 2.4f);
            yield return Camara(CameraDirector.Mode.Ter);
            yield return Pulso("Cuarto, entrando tras salir desde el fondo", true);
        }
    }
}
#endif
