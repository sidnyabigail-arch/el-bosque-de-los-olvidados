using ElBosque.Audio;
using ElBosque.Core;
using UnityEngine;

namespace ElBosque.Interaction
{
    /// <summary>El tañido precede al recorrido de izquierda a derecha; cada ficha cambia al contacto.</summary>
    public sealed class ArchivePulse : MonoBehaviour
    {
        [SerializeField] TextMesh[] labels;
        [SerializeField] Transform glow, marker, ribbon;
        [SerializeField] LineRenderer litRoot;
        [SerializeField] Transform[] cardsOnTable;
        static readonly string[] Original = { "Aceite", "Víveres", "Bronce" };
        static readonly string[] Revised = { "Lámparas", "Sin destino", "Repuesto" };
        static readonly float[] Stations = { -.98f, -.19f, .59f };
        const float StartX = -1.32f, EndX = 1.30f, Wait = 4.5f, Warning = 1.1f, Travel = 3.6f;
        float time;
        bool alternate;
        Camera view;

        public static Vector3 RootPoint(float x)
        {
            return new Vector3(x, 1.058f + .019f * Mathf.Sin(8f*x) + .011f * Mathf.Sin(16f*x+.4f), -.461f);
        }

        void Update()
        {
            bool active = GameState.Reached(ArchiveDrawer.Mission);
            Visible(ribbon, active && !GameState.Reached(ArchiveDrawer.Sealed));
            for (int i = 0; i < cardsOnTable.Length; i++)
                Visible(cardsOnTable[i], active && GameState.Reached(ArchiveDrawer.Card(i)) && !GameState.Reached(ArchiveDrawer.Sealed));
            Visible(marker, active && GameState.Reached(ArchiveDrawer.Marked));
            if (!view) view = Camera.main;
            bool nearby = view && (view.transform.position - transform.position).sqrMagnitude < 100f;
            bool running = active && nearby && !GameState.Reached(ArchiveDrawer.Sealed);
            Visible(glow, running && time >= Wait);
            litRoot.enabled = running && time >= Wait + Warning;
            if (!active) return;
            float old = time;
            if (running && Time.timeScale > 0)
            {
                time += Time.deltaTime;
                if (old < Wait && time >= Wait)
                    GameAudio.PlayAt(SoundKeys.BellRing, transform.position, 0, .38f);
                if (time >= Wait + Warning + Travel)
                {
                    time = 0;
                    alternate = !alternate;
                }
            }
            float progress = Mathf.Clamp01((time - Wait - Warning) / Travel);
            float x = Mathf.Lerp(StartX, EndX, progress);
            glow.localPosition = RootPoint(x);
            if (litRoot.enabled)
                for (int i = 0; i < litRoot.positionCount; i++)
                {
                    float section = (float)i / (litRoot.positionCount - 1);
                    var point = RootPoint(Mathf.Max(StartX, x - .36f * (1 - section)));
                    litRoot.SetPosition(i, point + Vector3.back * .008f);
                }
            glow.localScale = Vector3.one * (time < Wait + Warning ? .055f : .082f);
            for (int i = 0; i < labels.Length; i++)
            {
                bool revised = alternate ^ (x >= Stations[i]);
                string value = revised ? Revised[i] : Original[i];
                if (labels[i].text != value) labels[i].text = value;
            }
        }

        static void Visible(Transform target, bool visible)
        {
            if (target.gameObject.activeSelf != visible) target.gameObject.SetActive(visible);
        }
    }
}
