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
        public bool Crossing => crossing;
        public bool ArchiveLit => archiveLamp && archiveLamp.activeSelf;
        public bool Inside => Mathf.Abs(room.InverseTransformPoint(cat.transform.position).x) < 4.1f;
        public static int PositionOf(string id) => Mathf.Clamp(Mathf.RoundToInt(GameState.GetValue(id,0)),0,2);
        static readonly string[] Seasons = { "primavera", "otoño", "invierno" };
        public static string Season => Seasons[PositionOf(Selector)];
        public static string GuideTarget
        {
            get
            {
                if (!active || !active.Inside) return Finished ? (GameState.HasFlag(GardenGuardian.Change) ? null : GameState.HasFlag(GardenGuardian.Consent) ? GardenGuardian.Shrine : GardenGuardian.Stag) : Entrance;
                if (Finished) return Exit;
                if (Open) return Altar;
                if (GameState.Reached(Lit)) return Record;
                return null; // La luz y los objetos ofrecen varias acciones válidas.
            }
        }
        public static string GuideText
        {
            get
            {
                if (!active || !active.Inside)
                    return Finished ? GardenGuardian.CurrentObjective :
                        "El conducto entra en el invernadero de vidrio al oeste de la fuente. También puedes contarle el hallazgo a Lira.";
                if (Finished) return "Vuelve por la puerta del invernadero. La Guardiana está en la terraza.";
                if (Open) return "La reja del fondo se ha levantado. Examina el sello que hay en el altar.";
                if (GameState.Reached(Lit)) return "Se ha encendido la lámpara del archivo. Acércate para escuchar el cilindro.";
                return "¿Adónde llevaba la luz del rosetón? Las monturas y el selector aún conservan marcas de uso.";
            }
        }

        void OnEnable() => active = this;
        void OnDisable()
        {
            if (active == this) active = null;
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
            if (!Available) return;
            if (!Inside) return;
            float step = 145f * Time.deltaTime;
            westAngle = Mathf.MoveTowardsAngle(westAngle,MirrorAngle(true),step);
            eastAngle = Mathf.MoveTowardsAngle(eastAngle,MirrorAngle(false),step);
            indexAngle = Mathf.MoveTowardsAngle(indexAngle,IndexAngle(),1.7f * step);
            gateHeight = Mathf.MoveTowards(gateHeight,Open ? 2.1f : 0,1.8f * Time.deltaTime);
            Pose();
            if (!GameState.Reached(Lit) && GameState.Reached(Wear) && PositionOf(West)==1 &&
                PositionOf(East)==2 && PositionOf(Selector)==1 &&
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

        void Pose()
        {
            westMirror.localRotation = Quaternion.Euler(0,westAngle,0);
            eastMirror.localRotation = Quaternion.Euler(0,eastAngle,0);
            pointer.localRotation = Quaternion.Euler(0,indexAngle,0);
            gate.localPosition = new Vector3(0,gateHeight,3f);
            Vector3 a = westMirror.localPosition, b = eastMirror.localPosition;
            Segment(incoming, a - Vector3.forward * 2.55f, a);
            Vector3 first = Vector3.Reflect(Vector3.forward,westMirror.localRotation * Vector3.forward);
            bool hitsEast = Vector3.Angle(first,b-a)<2f;
            Segment(reflectedWest,a,hitsEast ? b : Wall(a,first));
            reflectedEast.enabled = hitsEast;
            Vector3 second = Vector3.Reflect(Vector3.right,eastMirror.localRotation * Vector3.forward);
            bool hitsReceiver = hitsEast && Vector3.Angle(second,Vector3.forward)<2f;
            if (hitsEast) Segment(reflectedEast,b,hitsReceiver ? receiverLight.transform.localPosition : Wall(b,second));
            receiverLight.SetActive(hitsReceiver);
            if (archiveLamp) archiveLamp.SetActive(GameState.Reached(Lit));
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
        IEnumerator Cross(bool leave)
        {
            crossing = true;
            cat.Lock(this);
            try
            {
                for (float t=0;t<1;t+=Time.unscaledDeltaTime/.22f)
                { director.OverlayFade = Mathf.SmoothStep(0,1,t); yield return null; }
                director.OverlayFade = 1;
                var landing = leave ? exitLanding : entryLanding;
                cat.Teleport(landing.position,landing.rotation);
                yield return ElBosque.Interaction.TravelArrival.Settle(cat, director, landing, 3f);
                for (float t=0;t<1;t+=Time.unscaledDeltaTime/.24f)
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
