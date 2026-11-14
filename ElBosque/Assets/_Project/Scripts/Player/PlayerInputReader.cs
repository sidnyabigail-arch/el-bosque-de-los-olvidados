using UnityEngine;
using UnityEngine.InputSystem;

namespace ElBosque.Player
{
    /// <summary>
    /// Único punto de lectura del mapa "Player" de ElBosqueControls (§10.1).
    /// Los demás sistemas consultan aquí en vez de tocar el Input System, para que
    /// los contextos de entrada de P02 se puedan conmutar en un solo sitio.
    /// </summary>
    public class PlayerInputReader : MonoBehaviour
    {
        [SerializeField] InputActionAsset actions;

        InputActionMap playerMap;
        InputAction move;
        InputAction run;
        InputAction interact;

        public Vector2 Move => move.ReadValue<Vector2>();
        public bool RunHeld => run.IsPressed();
        public bool RunPressedThisFrame => run.WasPressedThisFrame();
        public bool InteractPressedThisFrame => interact.WasPressedThisFrame();

        void Awake()
        {
            playerMap = actions.FindActionMap("Player", throwIfNotFound: true);
            move = playerMap.FindAction("Move", throwIfNotFound: true);
            run = playerMap.FindAction("Run", throwIfNotFound: true);
            interact = playerMap.FindAction("Interact", throwIfNotFound: true);
        }

        void OnEnable() => playerMap.Enable();

        void OnDisable() => playerMap.Disable();
    }
}
