using System.Linq;
using ElBosque.Audio;
using ElBosque.Cameras;
using ElBosque.Combat;
using ElBosque.Core;
using ElBosque.Dialogue;
using ElBosque.Player;
using ElBosque.UI;
using UnityEngine;

namespace ElBosque.Mission
{
    public sealed class GardenGuardian : MonoBehaviour
    {
        public const string Stag = "jardin.guardiana.astas";
        public const string Shrine = "jardin.guardiana.santuario";
        public const string Consent = "jardin_guardiana_permiso";
        public const string Change = "testimonio_cambio";
        const string SealRead = "jardin_guardiana_inscripcion";
        const string Reserve = "jardin_reserva_resonancia";
        const float Anticipation = 1.5f, Charge = .65f, Rest = 5.8f;
        [SerializeField] CatMotor cat;
        [SerializeField] CameraDirector director;
        [SerializeField] SaveSystem saves;
        [SerializeField] Transform stagBody, antlers, shrine, retreat, surge;
        [SerializeField] LineRenderer lane;
        [SerializeField] GardenBinding[] bindings;
        [SerializeField] GameObject[] petals;
        [SerializeField] EvidenceDefinition testimony;
        [SerializeField] TimeOfDay exteriorLight;
        [SerializeField] GameObject newGrowth;
        [SerializeField] DialogueRunner dialogue;
        [SerializeField] DialogueAsset request;
        [SerializeField] Cutscene portrait, lastMemory;
        [SerializeField] GardenFountainLoop fountain;
        Vector3 fullGrowth;
        float growing=-1;
        PlayerInputReader input;
        Health health;
        Vector3 from, to, bodyRest, antlersRest;
        Quaternion bodyRotation, antlersRotation;
        float timer, held, energy = 1, consentGesture;
        bool struck, wasWindow, running, restored, toggledOn;
        int released;
        public bool InEncounter => running;
        public bool Window => released == 0 || timer >= Anticipation + Charge;
        public CatMotor Cat => cat;
        public bool AllFree => released == 3;
        public static string CurrentObjective => GameState.HasFlag(Change) ? "El Jardín vuelve a crecer. Llevas el testimonio de Cambio en el cuaderno." :
            GameState.HasFlag(Consent) ? "¿Qué principio protege el sello de los cristales? La Guardiana te ha pedido terminar la espera." :
            "Las tres estelas sujetan a la Guardiana. Las raíces alcanzan sus astas. ¿Qué ocurre cuando se aflojan?";
        void Start()
        {
            input = cat.GetComponent<PlayerInputReader>();
            health = cat.GetComponent<Health>();
            health.Died += Fall;
            bodyRest = stagBody.localPosition;
            antlersRest = antlers.localPosition;
            bodyRotation = stagBody.localRotation;
            antlersRotation = antlers.localRotation;
            energy = Mathf.Clamp01(GameState.GetValue(Reserve, 1f));
            fullGrowth=newGrowth.transform.localScale;
            released = bindings.Count(b => b.Freed);
            DrawBindings();
            ShowLane(false);
            if (GameState.HasFlag(Change)) RestoreGarden(false);
        }
        void OnDisable()
        {
            if (health != null) health.Died -= Fall;
            if (running && director) director.CombatActive = false;
        }
        public void Approach()
        {
            if (AllFree)
            {
                consentGesture = 1.8f;
                GameState.SetFlag(Consent);
                dialogue.Begin(request,"Guardiana");
                var settings=DialogueStage.Settings.Default;
                settings.turnToCat=false;
                portrait.Stage(stagBody.parent,settings);
                Notebook.NotePlace("La petición de la Guardiana","Libre de las tres raíces, me pidió que terminara la proyección en el santuario de cristales.");
                saves.RequestSave("La petición de la Guardiana");
                return;
            }
            if (!director.IsCameraSafe || director.Target != CameraDirector.Mode.Iso) return;
            running = true;
            director.CombatActive = true;
            timer = Anticipation + Charge;
            wasWindow = Window;
            DrawBindings();
            Messages.Show(released == 0 ? "Las astas se tensan sobre una raíz blanca. La coraza del nudo tiene marcas de garras." :
                "El mosaico dibuja por dónde viene la embestida. Sus bordes quedan libres.");
        }
        public void ReleasedBinding()
        {
            fullGrowth=newGrowth.transform.localScale;
            released = bindings.Count(b => b.Freed);
            Notebook.NotePlace("Las tres sujeciones", $"La campanilla ha soltado {released} de las tres estelas de la terraza.");
            if (AllFree)
            {
                Leave();
                saves.RequestSave("Las tres sujeciones abiertas");
                Messages.Show("Las astas bajan. La Guardiana respira por sí misma. Puedes acercarte a escucharla.");
            }
            else
            {
                timer = 0;
                BeginCharge();
                Messages.Show(released == 1 ? "La cuerda se tensa y marca el suelo. Puedes apartarte antes de que tire." :
                    "La segunda estela cede. La última raíz tira con fuerza por el surco marcado.");
            }
            DrawBindings();
        }
        void Update()
        {
            if (!input) return;
            if (!input.IsGameplay || !director.IsCameraSafe || Time.deltaTime <= 0)
            {
                toggledOn = false;
                held = 0;
                return;
            }
            if (running)
            {
                TickFight();
                return;
            }
            if (consentGesture > 0)
            {
                consentGesture = Mathf.Max(0, consentGesture - Time.deltaTime);
                Pose(Mathf.Sin(Mathf.PI * consentGesture / 1.8f) * .7f);
            }
            if (GameState.HasFlag(SealRead) && !GameState.HasFlag(Change)) TickSeal();
        }
        void TickFight()
        {
            Vector3 pos = cat.transform.position;
            if (pos.z < retreat.position.z || pos.z > 19 || pos.x < -4 || pos.x > 10 || director.Target != CameraDirector.Mode.Iso)
            {
                Leave();
                saves.RequestSave("Salida de la terraza");
                return;
            }
            if (released == 0) return;
            timer += Time.deltaTime;
            if (timer >= Anticipation + Charge + Rest) { timer = 0; BeginCharge(); }
            bool warning = timer < Anticipation;
            bool moving = !warning && !Window;
            lane.enabled = warning || moving;
            surge.gameObject.SetActive(moving);
            if (warning) Pose(.38f * Mathf.SmoothStep(0,1,timer / Anticipation));
            if (moving)
            {
                float t = Mathf.Clamp01((timer - Anticipation) / Charge);
                float last = Mathf.Clamp01((timer - Anticipation - Time.deltaTime) / Charge);
                Vector3 p = Vector3.Lerp(from,to,t);
                surge.position = p;
                Pose(1 - t);
                Vector3 tail = Vector3.Lerp(from,to,last);
                Vector3 step = p-tail;
                float ratio = step.sqrMagnitude > .00001f ? Mathf.Clamp01(Vector3.Dot(pos-tail,step)/step.sqrMagnitude) : 0;
                Vector3 delta = pos - (tail + step*ratio);
                if (!struck && delta.x*delta.x+delta.z*delta.z < .72f*.72f)
                {
                    struck = true;
                    if (released >= 2) health.TakeHit(new Hit { Source = gameObject, Direction = (to-from).normalized, Amount = 1 });
                }
            }
            if (wasWindow != Window) { wasWindow = Window; DrawBindings(); }
            if (Window) Pose(0);
        }
        void BeginCharge()
        {
            struck = false;
            wasWindow = false;
            from = new Vector3(5.8f, .66f, 14.8f);
            Vector3 direction = Vector3.ProjectOnPlane(cat.transform.position-from,Vector3.up).normalized;
            to = from + direction * 8f;
            lane.SetPosition(0,from);
            lane.SetPosition(1,to);
            GameAudio.PlayAt(SoundKeys.CortezaWindup, from);
            DrawBindings();
        }
        void Pose(float tilt)
        {
            float amount = ElBosque.Vfx.Vfx.ReducedMotion ? tilt * .35f : tilt;
            var offset = new Vector3(-.21f,.06f,0) * amount;
            var rotation = Quaternion.Euler(0,0,6f*amount);
            stagBody.localPosition = bodyRest + offset;
            antlers.localPosition = antlersRest + offset;
            stagBody.localRotation = rotation * bodyRotation;
            antlers.localRotation = rotation * antlersRotation;
        }
        void DrawBindings() { foreach (var binding in bindings) binding.Draw(); }
        void ShowLane(bool show) { lane.enabled = show; surge.gameObject.SetActive(show); }
        void Leave()
        {
            running = false;
            director.CombatActive = false;
            ShowLane(false);
            Pose(0);
        }
        void Fall()
        {
            if (!running) return;
            Leave();
            cat.GetComponent<CatCombat>().Cancel();
            health.Restore();
            cat.Teleport(retreat.position, retreat.rotation);
            DrawBindings();
            Messages.Show("Has vuelto a la escalinata. Las sujeciones que soltaste siguen abiertas.");
        }
        public void ReadSeal()
        {
            if (GameState.HasFlag(Change)) { Messages.Show(testimony.Description); return; }
            GameState.SetFlag(SealRead);
            Notebook.NotePlace("Inscripción de los cristales","Cambio. La marca de la primera petición encaja en este soporte. Los cristales responden mientras mantengo la campanilla.");
            string gesture = GameSettings.ToggleResonance ? "Pulsa " + input.ResonateGlyph + " para sostener la nota; otro toque la suelta." :
                "Mantén " + input.ResonateGlyph + " para sostener la nota.";
            Messages.Show("La marca de Cambio coincide. " + gesture + " Las hojas se abrirán junto al cristal.");
        }
        void TickSeal()
        {
            bool near = Vector3.Distance(cat.transform.position,shrine.position) <= 2.1f;
            if (!near || !GameSettings.ToggleResonance) toggledOn = false;
            else if (input.ResonatePressedThisFrame) toggledOn = !toggledOn;
            bool sustaining = GameSettings.ToggleResonance ? toggledOn : input.ResonateHeld;
            if (near && sustaining && !cat.IsBusy && !cat.GetComponent<CatCombat>().BlocksPulse && energy > .01f)
            {
                held += Time.deltaTime;
                energy = Mathf.Max(0, energy - Time.deltaTime * .27f);
            }
            else
            {
                held = 0;
                energy = Mathf.Min(1,energy + Time.deltaTime * .48f);
            }
            GameState.SetValue(Reserve,energy);
            for (int i=0;i<petals.Length;i++) petals[i].SetActive(held >= .55f*(i+1));
            if (held < 1.8f) return;
            GameState.SetFlag(Change);
            Notebook.Record(testimony,"Sello de los cristales, con la petición de la Guardiana y la inscripción original");
            RestoreGarden(true);
            Notebook.SetObjective(CurrentObjective);
            GameAudio.PlayAt(SoundKeys.BellAnswer, shrine.position);
            lastMemory.Play();
        }
        public void OpenLastSprout()
        {
            fountain.EndLastCycle();
            newGrowth.SetActive(true);growing=0;
            newGrowth.transform.localScale=Vector3.Scale(fullGrowth,new Vector3(.35f,.14f,.35f));
        }
        public void CompleteLastMemory()
        {
            fountain.EndLastCycle();growing=-1;
            newGrowth.SetActive(true);newGrowth.transform.localScale=fullGrowth;
            saves.RequestSave("El testimonio de Cambio");
        }
        void LateUpdate()
        {
            if(growing<0)return;
            growing=Mathf.Min(1,growing+Time.deltaTime/1.1f);
            float openness=Mathf.SmoothStep(0,1,growing);
            newGrowth.transform.localScale=Vector3.Scale(fullGrowth,
                Vector3.Lerp(new Vector3(.35f,.14f,.35f),Vector3.one,openness));
            if(growing>=1) growing=-1;
        }
        void RestoreGarden(bool blend)
        {
            if (restored) return;
            restored = true;
            foreach (var petal in petals) petal.SetActive(true);
            newGrowth.SetActive(!blend);
            if(!blend) newGrowth.transform.localScale=fullGrowth;
            var phase = NightSequence.Current >= NightSequence.Step.Dawn ? TimeOfDay.Phase.Dawn :
                NightSequence.Current >= NightSequence.Step.Night ? TimeOfDay.Phase.Night : TimeOfDay.Phase.Evening;
            exteriorLight.enabled = true;
            exteriorLight.LuzViva = true;
            if (blend) exteriorLight.TransitionTo(phase); else exteriorLight.Apply(phase);
        }
    }
}
