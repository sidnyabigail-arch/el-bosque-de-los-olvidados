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
        const float ChargeRadius = .72f;
        static GardenGuardian active;
        LineRenderer chargeArea;
        GardenRootWarnings roots;
        bool otherSide;
        public int BindingsLeft => bindings.Length - released;
        internal bool MarkedByRoot(Vector3 point) => roots != null && roots.Contains(point);
        public bool InEncounter => running;
        public bool Window => released == 0 || timer >= Anticipation + Charge;
        public CatMotor Cat => cat;
        public bool AllFree => released == 3;
        public static string CurrentObjective => GameState.HasFlag(Change) ? "Tienes el testimonio de Cambio. Vuelve a Valdara por el poste junto al arco de entrada." :
            GameState.HasFlag(Consent) ? "¿Qué principio protege el sello de los cristales? La Guardiana te ha pedido terminar la espera." :
            active && active.AllFree ? "Las tres raíces se han soltado. Acércate a escuchar a la Guardiana." :
            active && active.released == 2 ? "Queda una sujeción. Cuando las astas descansen, haz sonar la campanilla junto al relieve descubierto." :
            active && active.released == 1 ? "Quedan dos sujeciones. Busca los nudos de las otras dos estelas." :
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
            if (active == this) active = null;
            if (health) health.Died -= Fall;
            if (running && director && lane && surge && stagBody && antlers) Leave();
            else if (running && director) director.CombatActive = false;
            roots?.Hide();
        }
        void OnEnable()
        {
            active = this;
            if (health) health.Died += Fall;
        }
        void OnDestroy()
        {
            roots?.Dispose();
            if (chargeArea) Destroy(chargeArea.gameObject);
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
                    "Evita el surco y las dos hojas encendidas.");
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
            if (chargeArea) chargeArea.enabled = lane.enabled;
            surge.gameObject.SetActive(moving);
            if (warning) Pose(.38f * Mathf.SmoothStep(0,1,timer / Anticipation));
            if (moving || (timer >= Anticipation + Charge && !wasWindow))
            {
                // Incluye el último tramo aunque un fotograma caiga ya en la pausa.
                float t = Mathf.Clamp01((timer - Anticipation) / Charge);
                float last = Mathf.Clamp01((timer - Anticipation - Time.deltaTime) / Charge);
                Vector3 p = Vector3.Lerp(from,to,t);
                surge.position = p;
                Pose(1 - t);
                Vector3 tail = Vector3.Lerp(from,to,last);
                Vector3 step = p-tail;
                float ratio = step.sqrMagnitude > .00001f ? Mathf.Clamp01(Vector3.Dot(pos-tail,step)/step.sqrMagnitude) : 0;
                Vector3 delta = pos - (tail + step*ratio);
                bool inLane = delta.x*delta.x + delta.z*delta.z < ChargeRadius*ChargeRadius;
                if (!struck && (inLane || MarkedByRoot(pos)))
                {
                    struck = true;
                    if (released >= 2)
                    {
                        Vector3 push = inLane ? to-from : Vector3.ProjectOnPlane(pos-GardenRootWarnings.Center,Vector3.up);
                        health.TakeHit(new Hit { Source = gameObject, Direction = push.normalized, Amount = 1 });
                        if (!running) return; // Fall ya devolvió al gato a la escalinata.
                    }
                }
            }
            if (wasWindow != Window) { wasWindow = Window; DrawBindings(); }
            if (Window) { roots?.Hide(); Pose(0); }
        }
        void BeginCharge()
        {
            struck = false;
            wasWindow = false;
            from = new Vector3(5.8f, .66f, 14.8f);
            Vector3 direction = Vector3.ProjectOnPlane(cat.transform.position-from,Vector3.up).normalized;
            if (direction == Vector3.zero) direction = (GardenRootWarnings.Center-from).normalized;
            // Limita tanto el surco como la embestida a la terraza, antes de la escalinata.
            Vector3 local = from - GardenRootWarnings.Center;
            Vector2 o = new Vector2(local.x / 5.25f, local.z / 3.70f);
            Vector2 d = new Vector2(direction.x / 5.25f, direction.z / 3.70f);
            float b = Vector2.Dot(o,d);
            float exit = (Mathf.Sqrt(b*b + d.sqrMagnitude*(1-o.sqrMagnitude))-b)/d.sqrMagnitude;
            to = from + direction * Mathf.Min(8f,exit);
            if (released == 2)
            {
                roots ??= new GardenRootWarnings(transform);
                foreach (var binding in bindings)
                    if (!binding.Freed) { roots.Show(binding.transform.position, otherSide); break; }
                otherSide = !otherSide;
            }
            lane.SetPosition(0,from);
            lane.SetPosition(1,to);
            if (!chargeArea)
            {
                // El hilo central conserva el material del santuario. La huella de
                // abajo ocupa el ancho real del paso, con ambos extremos redondos.
                chargeArea = new GameObject("Huella de la embestida").AddComponent<LineRenderer>();
                chargeArea.transform.SetParent(transform,false);
                chargeArea.transform.rotation = Quaternion.Euler(90,0,0);
                chargeArea.alignment = LineAlignment.TransformZ;
                chargeArea.useWorldSpace = true;
                chargeArea.positionCount = 2;
                chargeArea.numCapVertices = 12;
                chargeArea.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
                chargeArea.receiveShadows = false;
                chargeArea.widthMultiplier = ChargeRadius*2;
                chargeArea.sharedMaterial = ElBosque.Vfx.VfxAssets.Shared.Material;
                var block = new MaterialPropertyBlock();
                block.SetTexture("_MainTex",Texture2D.whiteTexture);
                chargeArea.SetPropertyBlock(block);
                chargeArea.startColor = chargeArea.endColor = new Color(.92f,.31f,.08f,.44f);
            }
            chargeArea.SetPosition(0,from);
            chargeArea.SetPosition(1,to);
            chargeArea.enabled = lane.enabled = true;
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
        void ShowLane(bool show)
        {
            lane.enabled = show;
            if (chargeArea) chargeArea.enabled = show;
            surge.gameObject.SetActive(show);
        }
        void Leave()
        {
            running = false;
            director.CombatActive = false;
            ShowLane(false);
            roots?.Hide();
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

    // Dos hojas del mosaico señalan la raíz aún sujeta y el lado que va a ocupar.
    // El dibujo y el contacto comparten las mismas secciones, incluso en las puntas.
    sealed class GardenRootWarnings
    {
        internal static readonly Vector3 Center = new Vector3(2.6f, .66f, 13.2f);
        const int Steps = 16;
        internal const float BranchAngle = 66f;
        const float Inner = .43f, Outer = 3.38f;
        readonly float[] width = new float[Steps+1];
        readonly Transform[] leaves = new Transform[2];
        readonly Mesh mesh;

        internal GardenRootWarnings(Transform parent)
        {
            var block = new MaterialPropertyBlock();
            block.SetTexture("_MainTex", Texture2D.whiteTexture);
            mesh = BuildLeaf();
            for (int i=0; i<leaves.Length; i++)
            {
                var obj = new GameObject("Raíz en el mosaico",typeof(MeshFilter),typeof(MeshRenderer));
                obj.GetComponent<MeshFilter>().sharedMesh = mesh;
                var renderer = obj.GetComponent<MeshRenderer>();
                renderer.sharedMaterial = ElBosque.Vfx.VfxAssets.Shared.Material;
                renderer.SetPropertyBlock(block);
                renderer.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
                renderer.receiveShadows = false;
                obj.transform.position = Center;
                obj.transform.SetParent(parent,true);
                leaves[i] = obj.transform;
            }
        }
        Mesh BuildLeaf()
        {
            float[] columns = { -1, -.87f, -.82f, -.06f, 0, .06f, .82f, .87f, 1 };
            int cols = columns.Length;
            var vertices = new Vector3[(Steps+1)*cols];
            var colors = new Color32[vertices.Length];
            var triangles = new int[Steps*(cols-1)*6];
            int index = 0;
            for (int row=0; row<=Steps; row++)
            {
                float t = (float)row/Steps;
                width[row] = Mathf.Max(0,1.02f*Mathf.Sin(Mathf.PI*t));
                for (int col=0; col<cols; col++)
                {
                    int k = row*cols+col;
                    vertices[k] = new Vector3(columns[col]*width[row],0,Mathf.Lerp(Inner,Outer,t));
                    colors[k] = col==0 || col==cols-1 ? new Color32(68,13,34,248) :
                        col==1 || col==cols-2 || col==4 ? new Color32(255,228,130,255) : new Color32(172,19,47,210);
                    if (row==0 || col==0) continue;
                    triangles[index++]=k-cols-1; triangles[index++]=k-1; triangles[index++]=k;
                    triangles[index++]=k-cols-1; triangles[index++]=k; triangles[index++]=k-cols;
                }
            }
            return new Mesh { name="Hoja de aviso", vertices=vertices, colors32=colors, triangles=triangles };
        }
        internal void Show(Vector3 root, bool otherSide)
        {
            var axis = Quaternion.LookRotation(Vector3.ProjectOnPlane(root-Center,Vector3.up));
            for (int i=0; i<leaves.Length; i++)
            {
                leaves[i].rotation = axis * Quaternion.Euler(0,(otherSide ? -1 : 1) * (i==0 ? 0 : BranchAngle),0);
                leaves[i].gameObject.SetActive(true);
            }
        }
        internal bool Contains(Vector3 point)
        {
            foreach (var leaf in leaves)
            {
                if (!leaf.gameObject.activeInHierarchy) continue;
                Vector3 local = leaf.InverseTransformPoint(point);
                if (local.z <= Inner || local.z >= Outer) continue;
                float t = (local.z-Inner)*Steps/(Outer-Inner);
                int row = Mathf.Min(Steps-1,(int)t);
                if (Mathf.Abs(local.x) <= Mathf.Lerp(width[row],width[row+1],t-row)) return true;
            }
            return false;
        }
        internal void Hide()
        {
            foreach (var leaf in leaves) if (leaf && leaf.gameObject.activeSelf) leaf.gameObject.SetActive(false);
        }
        internal void Dispose()
        {
            foreach (var leaf in leaves) if (leaf) Object.Destroy(leaf.gameObject);
            Object.Destroy(mesh);
        }
    }
}
