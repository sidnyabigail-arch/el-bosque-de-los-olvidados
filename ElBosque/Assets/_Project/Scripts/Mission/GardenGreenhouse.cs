using System.Collections;
using ElBosque.Audio;
using ElBosque.Cameras;
using ElBosque.Core;
using ElBosque.Interaction;
using ElBosque.Player;
using ElBosque.UI;
using UnityEngine;

namespace ElBosque.Mission
{
    /// <summary>Dos espejos desvían la luz del rosetón hacia el selector estacional.</summary>
    public sealed class GardenGreenhouse : MonoBehaviour
    {
        public const string Entrance = "jardin.invernadero.entrada";
        public const string Exit = "jardin.invernadero.salida";
        public const string West = "jardin.invernadero.espejo_oeste";
        public const string East = "jardin.invernadero.espejo_este";
        public const string Selector = "jardin.invernadero.selector";
        public const string Wear = "jardin.invernadero.desgaste";
        public const string Lit = "jardin_invernadero_circuito_abierto";
        public const string Record = "jardin.invernadero.conversacion";
        public const string Altar = "jardin.invernadero.altar";
        public const string Zone = "jardin.invernadero.antesala";
        public static bool Available => GameState.Reached(GardenFawnInvestigation.Conduit);
        public static bool Open => GameState.Reached(Record);
        public static bool Finished => GameState.Reached(Altar);

        [SerializeField] Transform room, entryLanding, exitLanding, westMirror, eastMirror, pointer, gate;
        [SerializeField] LineRenderer incoming, reflectedWest, reflectedEast;
        [SerializeField] GameObject receiverLight, archiveLamp;
        [SerializeField] CameraDirector director;
        [SerializeField] CatMotor cat;
        [SerializeField] SaveSystem saves;
        static GardenGreenhouse active;
        float westAngle, eastAngle, indexAngle, gateHeight;
        bool crossing;
        LineRenderer westIndex, eastIndex, receiverIndex, wallSpot, toSelector, seasonRing, travelling;
        string sending;
        float travelled;
        static readonly Color LightInk = new Color(1f,.91f,.52f);
        static readonly Color Etched = new Color(.16f,.075f,.036f);
        internal static Transform ExteriorLanding => active ? active.exitLanding : null;
        public bool Crossing => crossing;
        public bool ArchiveLit => archiveLamp && archiveLamp.activeSelf;
        public bool Inside => Mathf.Abs(room.InverseTransformPoint(cat.transform.position).x) < 4.1f;
        public static int PositionOf(string id) => Mathf.Clamp(Mathf.RoundToInt(GameState.GetValue(id,0)),0,2);
        static readonly string[] Seasons = { "primavera", "otoño", "invierno" };
        public static string Season => Seasons[PositionOf(Selector)];
        static bool BeamAtSelector => PositionOf(West) == 1 && PositionOf(East) == 2;
        static bool InspectWear => BeamAtSelector && !GameState.Reached(Wear);
        public static string GuideTarget
        {
            get
            {
                if (!active || !active.Inside)
                {
                    if (!Finished) return Entrance;
                    if (GameState.HasFlag(GardenGuardian.Change)) return GardenPassage.Sign;
                    return GameState.HasFlag(GardenGuardian.Consent) ? GardenGuardian.Shrine : GardenGuardian.Stag;
                }
                if (Finished) return Exit;
                if (Open) return Altar;
                if (GameState.Reached(Lit)) return Record;
                if (InspectWear) return Wear;
                if (BeamAtSelector && PositionOf(Selector) != 1) return Selector;
                return null; // La luz y los objetos ofrecen varias acciones válidas.
            }
        }
        public static string GuideText
        {
            get
            {
                if (!active || !active.Inside)
                {
                    if (Finished) return GardenGuardian.CurrentObjective;
                    const string direction = "Baja de la terraza y sigue el sendero al oeste de la fuente. Sube los peldaños y entra en el invernadero.";
                    return GameState.Reached(GardenFawnInvestigation.ToldLira) ? direction :
                        direction + " También puedes contarle el hallazgo a Lira.";
                }
                if (Finished)
                    return GameState.HasFlag(GardenGuardian.Change) ? "Vuelve al Jardín por la puerta del invernadero." :
                        "Vuelve por la puerta del invernadero. La Guardiana está en la terraza.";
                if (Open) return "La reja del fondo se ha levantado. Examina el sello que hay en el altar.";
                if (GameState.Reached(Lit)) return "Se ha encendido la lámpara del archivo. Acércate para escuchar el cilindro.";
                if (InspectWear) return "La luz llega al selector. Examina la placa de desgaste junto a su manecilla.";
                if (BeamAtSelector && PositionOf(Selector) != 1) return "Gira el selector hasta la estación que reconociste en la placa.";
                return "¿Adónde llevaba la luz del rosetón? Las monturas y el selector aún conservan marcas de uso.";
            }
        }

        void OnEnable() => active = this;
        void OnDisable()
        {
            if (active == this) active = null;
            StopTrace();
            if (crossing)
            {
                if (cat) cat.Unlock(this);
                if (director) director.OverlayFade = 0;
                crossing = false;
            }
        }
        void Start()
        {
            westAngle = MirrorAngle(true);
            eastAngle = MirrorAngle(false);
            indexAngle = IndexAngle();
            gateHeight = Open ? 2.1f : 0;
            SetupOptics();
            GardenMarshInteriorArt.Install(room, true);
            Pose();
        }
        static float MirrorAngle(bool west)
        {
            int position = PositionOf(west ? West : East);
            return west ? -70f + position * 25f : -95f + position * 25f;
        }
        static float IndexAngle() => -65f + 65f * PositionOf(Selector);

        void Update()
        {
            if (!Available || !Inside) { if (sending != null) StopTrace(); return; }
            bool still = StillMotion;
            float step = still ? 360f : 145f * Time.deltaTime;
            float oldWest = westAngle, oldEast = eastAngle, oldIndex = indexAngle, oldGate = gateHeight;
            westAngle = Mathf.MoveTowardsAngle(westAngle,MirrorAngle(true),step);
            eastAngle = Mathf.MoveTowardsAngle(eastAngle,MirrorAngle(false),step);
            indexAngle = Mathf.MoveTowardsAngle(indexAngle,IndexAngle(),1.7f * step);
            gateHeight = Mathf.MoveTowards(gateHeight,Open ? 2.1f : 0,1.8f * Time.deltaTime);
            if (oldWest != westAngle || oldEast != eastAngle || oldIndex != indexAngle || oldGate != gateHeight) Pose();
            if (sending != null) Trace(still);
            if (!GameState.Reached(Lit) && GameState.Reached(Wear) && BeamAtSelector && PositionOf(Selector)==1 &&
                Mathf.Abs(Mathf.DeltaAngle(westAngle,eastAngle))<.1f &&
                Mathf.Abs(Mathf.DeltaAngle(eastAngle,-45f))<.1f && Mathf.Abs(indexAngle)<.1f)
            {
                GameState.SetFlag(Lit);
                if (archiveLamp) archiveLamp.SetActive(true);
                GameAudio.PlayAt(SoundKeys.EvidenceNoted, receiverLight.transform.position);
                Notebook.NotePlace("La lámpara del invernadero", "Vi encenderse el piloto del archivo al llevar la luz del rosetón hasta el receptor. Al otro lado de la sala está el cilindro de la Guardiana.");
                Messages.Show("Se enciende la lámpara del archivo. El cilindro de la Guardiana está listo para escucharse.");
            }
        }

        // El cristal del escenario recibe sombra y se oscurecía como una varilla de latón.
        // Reusar el shader de efectos con muestra blanca, sin tocar el atlas ni el material común.
        void SetupOptics()
        {
            var material = ElBosque.Vfx.VfxAssets.Shared.Material;
            var block = new MaterialPropertyBlock();
            block.SetTexture("_MainTex", Texture2D.whiteTexture);
            if (material.HasProperty("_BaseMap")) block.SetTexture("_BaseMap", Texture2D.whiteTexture);
            void Beam(LineRenderer line)
            {
                line.sharedMaterial = material;
                line.SetPropertyBlock(block);
                line.startColor = LightInk;
                line.endColor = new Color(1f,.69f,.26f);
                line.widthMultiplier = .031f;
            }
            Beam(incoming); Beam(reflectedWest); Beam(reflectedEast);
            LineRenderer Mark(string label, int count)
            {
                var line = new GameObject(label).AddComponent<LineRenderer>();
                line.transform.SetParent(room,false);
                line.useWorldSpace = false;
                line.receiveShadows = false;
                line.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
                line.positionCount = count;
                line.numCornerVertices = 2;
                Beam(line);
                return line;
            }
            // El saliente de cada collar señala la dirección de salida incluso sin corriente.
            LineRenderer Index(string label, float radius, bool tip)
            {
                var line = Mark(label,24);
                for (int i=0; i<24; ++i)
                {
                    float a = i * Mathf.PI / 12f;
                    Vector3 point = new Vector3(Mathf.Sin(a),0,Mathf.Cos(a)) * radius;
                    if (i==0 && tip) point += new Vector3(0,.055f,.14f);
                    line.SetPosition(i,point);
                }
                return line;
            }
            westIndex = Index("Salida del rosetón",.151f,true);
            eastIndex = Index("Salida del segundo espejo",.151f,true);
            receiverIndex = Index("Salida del receptor",.151f,true);
            seasonRing = Index("Estación señalada",.092f,false);
            wallSpot = Mark("Incidencia en el vidrio",8);
            wallSpot.loop = true;
            wallSpot.widthMultiplier = .025f;
            for (int i=0; i<8; ++i)
            {
                float a = i * Mathf.PI / 4f;
                wallSpot.SetPosition(i,new Vector3(Mathf.Cos(a),Mathf.Sin(a),0) * (i%2==0 ? .155f : .048f));
            }
            toSelector = Mark("Conducto al índice estacional",3);
            toSelector.widthMultiplier = .018f;
            travelling = Mark("Paso de la luz",2);
            travelling.startColor = new Color(1,.85f,.4f,0);
            travelling.endColor = Color.white;
            travelling.widthMultiplier = .083f;
            travelling.numCapVertices = 3;
            travelling.enabled = false;
        }

        static void Indicate(LineRenderer index, Vector3 at, Vector3 direction, bool powered)
        {
            index.transform.localPosition = at;
            index.transform.localRotation = Quaternion.LookRotation(direction,Vector3.up);
            index.loop = powered;
            index.widthMultiplier = powered ? .028f : .013f;
            index.startColor = index.endColor = powered ? LightInk : Etched;
        }

        void Pose()
        {
            westMirror.localRotation = Quaternion.Euler(0,westAngle,0);
            eastMirror.localRotation = Quaternion.Euler(0,eastAngle,0);
            pointer.localRotation = Quaternion.Euler(0,indexAngle,0);
            gate.localPosition = new Vector3(0,gateHeight,3f);
            Vector3 a = westMirror.localPosition, b = eastMirror.localPosition, lens = receiverLight.transform.localPosition;
            Segment(incoming, a - Vector3.forward * 2.55f, a);
            Vector3 first = Vector3.Reflect(Vector3.forward,westMirror.localRotation * Vector3.forward);
            Vector3 second = Vector3.Reflect(Vector3.right,eastMirror.localRotation * Vector3.forward);
            // Al volver de la última muesca a la primera el espejo cruza la central.
            // No encender fugazmente un tramo que no se ha seleccionado.
            bool hitsEast = PositionOf(West)==1 && Vector3.Angle(first,b-a)<2f;
            bool hitsReceiver = hitsEast && PositionOf(East)==2 && Vector3.Angle(second,lens-b)<2f;
            Vector3 end = hitsEast ? (hitsReceiver ? lens : Wall(b,second)) : Wall(a,first);
            Segment(reflectedWest,a,hitsEast ? b : end);
            reflectedEast.enabled = hitsEast;
            if (hitsEast) Segment(reflectedEast,b,end);
            receiverLight.SetActive(hitsReceiver);
            if (archiveLamp) archiveLamp.SetActive(GameState.Reached(Lit));

            // Una punta y un aro por peana. El último contacto muestra si se pierde el haz
            // en el vidrio o continúa hasta el relieve que señala la aguja de latón.
            Vector3 neck = Vector3.down * .54f;
            Vector3 hub = pointer.localPosition + Vector3.up * .047f;
            Vector3 selected = hub + pointer.localRotation * Vector3.forward * .252f;
            Indicate(westIndex,a+neck,first,true);
            Indicate(eastIndex,b+neck,second,hitsEast);
            Indicate(receiverIndex,lens+neck,Vector3.ProjectOnPlane(hub-lens,Vector3.up),hitsReceiver);
            Indicate(seasonRing,selected,Vector3.forward,hitsReceiver);
            wallSpot.enabled = !hitsReceiver;
            toSelector.enabled = hitsReceiver;
            if (hitsReceiver)
            {
                toSelector.SetPosition(0,lens);
                toSelector.SetPosition(1,hub);
                toSelector.SetPosition(2,selected);
            }
            else
            {
                wallSpot.transform.localPosition = end;
                wallSpot.transform.localRotation = Mathf.Abs(end.x)>3.61f ? Quaternion.Euler(0,90,0) : Quaternion.identity;
            }
        }

        // Un único frente de luz por giro, sin repetirlo al entrar ni al cargar. Sin
        // alimentación la segunda montura sólo mueve el indicador mecánico de su peana.
        void Trace(bool still)
        {
            if (still || crossing || (sending==East && !reflectedEast.enabled)) { StopTrace(); return; }
            if (westAngle!=MirrorAngle(true) || eastAngle!=MirrorAngle(false)) return;
            float distance = travelled;
            var line = sending==West ? reflectedWest : reflectedEast;
            if (line==reflectedWest && reflectedEast.enabled)
            {
                float first = Vector3.Distance(westMirror.localPosition,eastMirror.localPosition);
                if (distance >= first) { distance -= first; line = reflectedEast; }
            }
            Vector3 from = line.GetPosition(0), ray = line.GetPosition(1)-from;
            float length = ray.magnitude;
            if (distance >= length || length < .001f) { StopTrace(); return; }
            travelling.enabled = true;
            Segment(travelling,from + ray * (Mathf.Max(0,distance-.36f)/length),from + ray * (distance/length));
            travelled += 10f * Time.deltaTime;
        }
        void StopTrace()
        {
            sending = null;
            travelled = 0;
            if (travelling) travelling.enabled = false;
        }

        static Vector3 Wall(Vector3 origin,Vector3 dir)
        {
            float x = Mathf.Abs(dir.x)<.001f ? 20f : ((dir.x>0 ? 3.62f : -3.62f)-origin.x)/dir.x;
            float z = Mathf.Abs(dir.z)<.001f ? 20f : ((dir.z>0 ? 4.25f : -4.25f)-origin.z)/dir.z;
            return origin + dir * Mathf.Min(x,z);
        }
        static void Segment(LineRenderer line,Vector3 a,Vector3 b)
        {
            line.SetPosition(0,a); line.SetPosition(1,b);
        }

        public void Turn(string id)
        {
            if (!Available || GameState.Reached(Lit)) return;
            GameState.SetValue(id,(PositionOf(id)+1)%3);
            StopTrace();
            if (!StillMotion && (id==West || id==East)) sending = id;
            GameAudio.PlayAt(SoundKeys.DialClick, id==West ? westMirror.position : id==East ? eastMirror.position : pointer.position);
            if (id==Selector) Messages.Show("El índice señala "+Season+".");
        }
        public void ReadRecord()
        {
            Notebook.NotePlace("Cilindro del invernadero","La Guardiana consintió en guardar el recuerdo. La orden de repetirlo se grabó más tarde.");
            Messages.Show("El cerrojo ha cedido. El altar del fondo está abierto.");
            saves.RequestSave("El registro del invernadero");
        }
        public void ReadAltar()
        {
            Notebook.NotePlace("Altar del invernadero","El sello original conecta con las tres sujeciones de la terraza de la Guardiana.");
            saves.RequestSave("El altar del Jardín");
        }
        public void Pass(bool leave)
        {
            if (!crossing && (leave || Available)) StartCoroutine(Cross(leave));
        }
        // El umbral de cristal es un cambio de ambiente (fuera ↔ sala): con el movimiento normal el fundido es algo más
        // largo para que se note el paso; con movimiento reducido se queda en el fundido breve de siempre.
        bool StillMotion => ElBosque.Vfx.Vfx.ReducedMotion || (director && director.ReducedTransitions);
        IEnumerator Cross(bool leave)
        {
            crossing = true;
            cat.Lock(this);
            try
            {
                float fadeOut = StillMotion ? .22f : .34f, fadeIn = StillMotion ? .24f : .40f;
                for (float t=0;t<1;t+=Time.unscaledDeltaTime/fadeOut)
                { director.OverlayFade = Mathf.SmoothStep(0,1,t); yield return null; }
                director.OverlayFade = 1;
                var landing = leave ? exitLanding : entryLanding;
                cat.Teleport(landing.position,landing.rotation);
                yield return ElBosque.Interaction.TravelArrival.Settle(cat, director, landing, 3f);
                for (float t=0;t<1;t+=Time.unscaledDeltaTime/fadeIn)
                { director.OverlayFade=1-Mathf.SmoothStep(0,1,t); yield return null; }
            }
            finally
            {
                director.OverlayFade=0;
                cat.Unlock(this);
                crossing=false;
            }
        }
    }
}
