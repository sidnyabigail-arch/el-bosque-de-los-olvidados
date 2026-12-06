using ElBosque.Audio;
using ElBosque.Core;
using UnityEngine;

namespace ElBosque.Interaction
{
    /// <summary>Las tres muestras en la pared corresponden al paño tejido que cubre la cama.</summary>
    public class BedspreadChoice : PersistentInteractable
    {
        [SerializeField] Renderer blanket;
        static readonly string[] Names = { "salvia", "granada", "trigo" };
        static readonly Color32[] Dyes = { new Color32(174, 219, 190, 255), new Color32(237, 129, 127, 255), new Color32(247, 196, 124, 255) };
        static readonly int Tint = Shader.PropertyToID("_BaseColor");
        MaterialPropertyBlock dye;
        public int Selected => Mathf.Clamp(Mathf.RoundToInt(GameState.GetValue(PersistentId, 0)), 0, Names.Length - 1);
        public override string Prompt => $"Paño {Names[Selected]} · Elegir {Names[(Selected + 1) % Names.Length]}";
        void Awake() => dye = new MaterialPropertyBlock();
        void Start() => ApplyDye();

        void ApplyDye()
        {
            blanket.GetPropertyBlock(dye);
            dye.SetColor(Tint, Dyes[Selected]);
            blanket.SetPropertyBlock(dye);
        }

        public override Availability GetAvailability(Interactor interactor, out string blockedReason)
        {
            blockedReason = null;
            return Availability.Ready;
        }

        public override IInteractionSession Interact(Interactor interactor)
        {
            GameState.SetValue(PersistentId, (Selected + 1) % Names.Length);
            ApplyDye();
            GameAudio.PlayAt(SoundKeys.Place, transform.position, 0, .32f);
            return null;
        }
    }
}
