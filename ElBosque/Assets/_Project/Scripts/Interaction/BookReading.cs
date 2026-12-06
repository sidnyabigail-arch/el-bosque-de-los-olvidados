using ElBosque.Audio;
using ElBosque.Core;
using ElBosque.Player;
using UnityEngine;
using UnityEngine.Rendering;

namespace ElBosque.Interaction
{
    /// <summary>El texto, los renglones señalados y el reverso se imprimen en la misma hoja que se curva.</summary>
    [DisallowMultipleComponent]
    public sealed class BookReading : MonoBehaviour
    {
        [SerializeField]
        Texture2D[] folios; // Recto y verso visibles de cada pliego, de izquierda a derecha.
        [SerializeField]
        Shader paperShader;
        [SerializeField]
        Transform desk;
        [SerializeField, Tooltip("Folios que descansan sobre esta mesa hasta que el gato los levanta.")]
        GameObject foliosEnMesa;
        bool foliosRetirados;
        [SerializeField]
        int[] differingRows;
        [SerializeField]
        string[] discoveries;
        [SerializeField]
        string completeFlag;

        // Al cotejar dos muestras de la misma mano se buscan coincidencias y queda una prueba de autoría.
        [SerializeField] EvidenceDefinition matchingEvidence;
        [SerializeField] Texture2D[] shippingFolios;
        bool shipping;
        public bool ShippingReady => shippingFolios != null && shippingFolios.Length == 6 && GameState.Reached(ArchiveDrawer.Mission)
            && ArchiveDrawer.AllCards && !GameState.Reached(ArchiveDrawer.Sealed);
        Texture2D[] Pages => shipping ? shippingFolios : folios;

        public int Spread { get; private set; }
        public int SpreadCount => Pages.Length / 2;
        public bool Comparing => !shipping && differingRows != null && differingRows.Length > 0;
        public bool ReadyToRecord => Comparing ? GameState.Reached(completeFlag) : readLast;
        public bool Settled => binding != null && opened >= 1 && turn == 0 && !closing;
        bool readLast, closing;
        float opened, turn, lastPageTime;
        int from, step, row, navigation;
        string feedback, displayedControls, previousFeedback, previousConfirm, previousCancel;
        bool previousClosing;
        GameObject binding;
        Sheet left, right, leaf, pairedLeaf, coverLeft, coverRight;
        Camera view;

        public string Controls(PlayerInputReader input)
        {
            string confirm = input.ConfirmGlyph, cancel = input.CancelGlyph;
            if (displayedControls != null && previousFeedback == feedback && previousConfirm == confirm &&
                previousCancel == cancel && previousClosing == closing)
                return displayedControls;
            previousClosing = closing;
            previousFeedback = feedback;
            previousConfirm = confirm;
            previousCancel = cancel;
            string close = cancel + " Cerrar";
            displayedControls = closing     ? ""
                                : shipping ? (feedback ?? "Contrasta el sello y el cierre") + "  ·  ← → Ficha  ·  " + (GameState.Reached(ArchiveDrawer.Marked) ? "" : confirm + " Elegir  ·  ") + close
                                : Comparing ? (feedback ?? (matchingEvidence ? "Señala el trazo que coincide" : "Señala el renglón que cambió")) +
                                                  "  ·  ↕ Renglón  ·  ← → Folio  ·  " + confirm + " Marcar  ·  " + close
                                : SpreadCount == 1 ? close
                                                   : "← → Pasar hoja  ·  " + close;
            return displayedControls;
        }

        public void Open(Camera camera, bool reduced)
        {
            Release();
            view = camera;
            shipping = ShippingReady;
            displayedControls = null;
            Spread = row = navigation = 0;
            if (shipping && ArchiveDrawer.Selected >= 0) Spread = Mathf.Clamp(ArchiveDrawer.Selected, 0, 2);
            opened = reduced ? 1 : 0;
            turn = lastPageTime = 0;
            closing = readLast = false;
            feedback = shipping && GameState.Reached(ArchiveDrawer.Marked) ? "Estante marcado · lleva la ficha a la caja" : null;
            binding = new GameObject("Libro en las manos");
            foliosRetirados = foliosEnMesa && foliosEnMesa.activeSelf;
            if (foliosRetirados) foliosEnMesa.SetActive(false);
            coverLeft = new Sheet(binding.transform, paperShader, 3800, "Guarda izquierda");
            coverRight = new Sheet(binding.transform, paperShader, 3800, "Guarda derecha");
            left = new Sheet(binding.transform, paperShader, 3801, "Folio izquierdo");
            right = new Sheet(binding.transform, paperShader, 3801, "Folio derecho");
            leaf = new Sheet(binding.transform, paperShader, 3802, "Hoja móvil");
            if (Comparing)
            {
                pairedLeaf = new Sheet(binding.transform, paperShader, 3802, "Hoja móvil de la copia");
                // Dos lomos separados, cada uno con la cubierta propia de su registro.
                left.Offset(-.045f);
                coverLeft.Offset(-.045f);
                leaf.Offset(-.045f);
                right.Offset(.045f);
                coverRight.Offset(.045f);
                pairedLeaf.Offset(.045f);
                coverLeft.ArchiveCover();
            }
            GameAudio.Play(SoundKeys.NotebookOpen);
            Draw(true);
        }

        public bool Tick(float dt, PlayerInputReader input, bool reduced)
        {
            if (!binding || input.IsPaused)
                return false;
            if (input.CancelPressedThisFrame && !closing)
            {
                closing = true;
                GameAudio.Play(SoundKeys.NotebookClose);
            }
            float oldOpen = opened;
            opened = Mathf.MoveTowards(opened, closing ? 0 : 1, reduced ? 1 : dt / (closing ? .27f : .48f));
            if (closing && opened == 0)
                return true;
            bool redraw = oldOpen != opened;
            if (turn > 0)
            {
                turn = Mathf.Min(1, turn + (reduced ? 1 : dt / .46f));
                if (turn >= 1)
                {
                    Spread = from + step;
                    turn = 0;
                    lastPageTime = 0;
                }
                redraw = true;
            }
            else if (Settled)
            {
                if (Spread == SpreadCount - 1 && (lastPageTime += dt) >= .30f)
                    readLast = true;
                Vector2 movement = input.Navigate;
                int heading = Mathf.Abs(movement.x) > .52f   ? (movement.x > 0 ? 1 : -1)
                              : Mathf.Abs(movement.y) > .52f ? (movement.y > 0 ? 2 : -2)
                                                             : 0;
                if (heading != 0 && heading != navigation)
                {
                    if (Mathf.Abs(heading) == 1)
                        redraw |= BeginTurn(heading);
                    else if (Comparing)
                    {
                        row = heading > 0 ? 0 : 1;
                        feedback = null;
                        redraw = true;
                    }
                }
                navigation = heading;
                if (input.ConfirmPressedThisFrame && turn == 0)
                {
                    if (shipping)
                    {
                        if (!GameState.Reached(ArchiveDrawer.Marked))
                        {
                            ArchiveDrawer.Select(Spread);
                            feedback = "Ficha elegida · marca su estante";
                            GameAudio.Play(SoundKeys.NotebookPage);
                        }
                    }
                    else if (Comparing)
                    {
                        MarkRow();
                        redraw = true;
                    }
                    else
                        redraw |= BeginTurn(1);
                }
            }
            Draw(redraw);
            return false;
        }

        bool BeginTurn(int direction)
        {
            int next = Spread + direction;
            if (next < 0 || next >= SpreadCount)
                return false;
            from = Spread;
            step = direction;
            turn = .001f;
            feedback = null;
            row = 0;
            GameAudio.Play(SoundKeys.NotebookPage);
            return true;
        }

        string MarkKey(int index) => completeFlag + "/folio/" + index;
        void MarkRow()
        {
            if (row != differingRows[Spread])
            {
                feedback = matchingEvidence ? "Mira la forma de las dos marcas" : "Ese renglón coincide en ambas copias";
                return;
            }
            bool newMark = GameState.TryConsume(MarkKey(Spread));
            feedback = matchingEvidence ? discoveries[Spread] : "Renglón marcado en ambas copias";
            if (newMark && !matchingEvidence)
                Notebook.NotePlace("Biblioteca · " + discoveries[Spread],
                                   "Difiere entre el registro activo y la copia aislada de Lira.");
            for (int i = 0; i < SpreadCount; i++)
                if (!GameState.Reached(MarkKey(i)))
                    return;
            GameState.SetFlag(completeFlag);
            if (matchingEvidence)
            {
                Notebook.Record(matchingEvidence, "Carta traída de casa y nota del armario de Lira");
                feedback = "Letra y firma coinciden · vuelve con Lira";
            }
            else feedback = "Tres diferencias anotadas · habla con Lira";
        }

        void Draw(bool paperChanged)
        {
            // La presentación parte del libro que el gato acaba de mirar y regresa a su mesa al cerrar.
            float ease = Mathf.SmoothStep(0, 1, opened);
            Transform camera = view.transform;
            float depth = Mathf.Max(.38f, view.nearClipPlane * 2.8f);
            float halfHeight = depth * Mathf.Tan(.5f * view.fieldOfView * Mathf.Deg2Rad);
            float scale = halfHeight * Mathf.Min(1.31f, view.aspect * .85f);
            Vector3 center = camera.TransformPoint(0, halfHeight * .04f, depth);
            binding.transform.SetPositionAndRotation(
                Vector3.Lerp(desk.position, center, ease),
                camera.rotation * Quaternion.Euler(Mathf.Lerp(43f, 4f, ease), 0, Mathf.Lerp(-9f, -1f, ease)));
            binding.transform.localScale = Vector3.one * Mathf.Lerp(scale * .42f, scale, ease);
            if (!paperChanged)
                return;
            float fold = (1 - ease) * 1.24f;
            coverLeft.Paint(-1, fold, 1.045f, 1.035f, null, null, true);
            coverRight.Paint(1, fold, 1.045f, 1.035f, null, null, true);
            int leftSpread = Spread, rightSpread = Spread;
            if (turn > 0)
            {
                if (Comparing)
                    leftSpread = rightSpread = step > 0 ? from + 1 : from;
                else if (step > 0)
                    rightSpread = from + 1;
                else
                    leftSpread = from - 1;
            }
            left.Paint(-1, fold, 1, 1, Pages[leftSpread * 2], null);
            right.Paint(1, fold, 1, 1, Pages[rightSpread * 2 + 1], null);
            left.Mark(Comparing && turn == 0 ? row : -1,
                      Comparing && GameState.Reached(MarkKey(leftSpread)) ? differingRows[leftSpread] : -1);
            right.Mark(Comparing && turn == 0 ? row : -1,
                       Comparing && GameState.Reached(MarkKey(rightSpread)) ? differingRows[rightSpread] : -1);
            leaf.Visible(turn > 0);
            pairedLeaf?.Visible(turn > 0);
            if (turn == 0)
                return;
            if (Comparing)
            {
                float lift = Mathf.SmoothStep(0, 1, step > 0 ? turn : 1 - turn);
                float width = 1 - Mathf.SmoothStep(0, 1, Mathf.InverseLerp(.65f, 1, lift));
                int visible = step > 0 ? from : from - 1;
                leaf.Paint(-1, lift * 1.58f, width, 1, Pages[visible * 2], null);
                pairedLeaf.Paint(1, lift * 1.58f, width, 1, Pages[visible * 2 + 1], null);
                return;
            }
            int top = step > 0 ? from * 2 + 1 : from * 2;
            int reverse = step > 0 ? (from + 1) * 2 : (from - 1) * 2 + 1;
            leaf.Paint(step, Mathf.PI * Mathf.SmoothStep(0, 1, turn), 1, 1, Pages[top], Pages[reverse]);
        }

        public void Release()
        {
            if (!binding)
                return;
            coverLeft.Dispose();
            coverRight.Dispose();
            left.Dispose();
            right.Dispose();
            leaf.Dispose();
            pairedLeaf?.Dispose();
            pairedLeaf = null;
            binding.SetActive(false);
            if (foliosRetirados && foliosEnMesa) foliosEnMesa.SetActive(true);
            foliosRetirados = false;
            Destroy(binding);
            binding = null;
        }
        void OnDisable() => Release();

        sealed class Sheet
        {
            const int Segments = 22;
            readonly GameObject obj;
            readonly Mesh mesh;
            readonly Material ink;
            readonly Vector3[] vertices = new Vector3[(Segments + 1) * 2];
            readonly Vector2[] uv = new Vector2[(Segments + 1) * 2];

            public Sheet(Transform parent, Shader shader, int queue, string name)
            {
                obj = new GameObject(name);
                obj.transform.SetParent(parent, false);
                mesh = new Mesh { name = name };
                mesh.MarkDynamic();
                var triangles = new int[Segments * 6];
                for (int i = 0; i < Segments; i++)
                {
                    int v = i * 2, t = i * 6;
                    triangles[t] = v;
                    triangles[t + 1] = v + 1;
                    triangles[t + 2] = v + 2;
                    triangles[t + 3] = v + 2;
                    triangles[t + 4] = v + 1;
                    triangles[t + 5] = v + 3;
                }
                mesh.vertices = vertices;
                mesh.triangles = triangles;
                obj.AddComponent<MeshFilter>().sharedMesh = mesh;
                ink = new Material(shader) { renderQueue = queue };
                var renderer = obj.AddComponent<MeshRenderer>();
                renderer.sharedMaterial = ink;
                renderer.allowOcclusionWhenDynamic = false;
                renderer.shadowCastingMode = ShadowCastingMode.Off;
                renderer.receiveShadows = false;
            }
            public void Offset(float x) => obj.transform.localPosition = Vector3.right * x;
            public void ArchiveCover() => ink.SetFloat("_Archive", 1);
            public void Visible(bool on) => obj.SetActive(on);
            public void Mark(int selected, int found)
            {
                ink.SetFloat("_Selected", selected);
                ink.SetFloat("_Found", found);
            }
            public void Paint(int side, float angle, float width, float height, Texture2D face, Texture2D back,
                              bool cover = false)
            {
                ink.SetTexture("_MainTex", face);
                ink.SetTexture("_Back", back ? back : face);
                ink.SetFloat("_Side", side);
                ink.SetFloat("_Cover", cover ? 1 : 0);
                ink.SetFloat("_Fold", Mathf.Sin(angle));
                // La punta de la hoja va retrasada respecto al lomo y enseña la tinta del reverso.
                for (int i = 0; i <= Segments; i++)
                {
                    float u = (float)i / Segments;
                    float a = angle - .52f * Mathf.Sin(angle) * u;
                    float x = side * width * u * Mathf.Cos(a);
                    float z = -.52f * width * u * Mathf.Sin(a) - .034f * Mathf.Sin(u * Mathf.PI);
                    float y = height * .64024f;
                    vertices[2 * i] = new Vector3(x, -y, z);
                    vertices[2 * i + 1] = new Vector3(x, y, z);
                    float s = side > 0 ? u : 1 - u;
                    uv[2 * i] = new Vector2(s, 0);
                    uv[2 * i + 1] = new Vector2(s, 1);
                }
                mesh.vertices = vertices;
                mesh.uv = uv;
                mesh.RecalculateBounds();
            }
            public void Dispose()
            {
                Destroy(mesh);
                Destroy(ink);
            }
        }
    }
}
