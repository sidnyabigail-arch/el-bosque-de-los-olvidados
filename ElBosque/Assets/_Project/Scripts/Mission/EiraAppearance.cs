using UnityEngine;

namespace ElBosque.Mission
{
    /// <summary>Las dos habitantes comparten cuerpo y tienen ropa distinta en el Pantano y en Valdara.</summary>
    public sealed class EiraAppearance : ScriptableObject
    {
        [SerializeField] GameObject body, juncoBody;
        [SerializeField] RuntimeAnimatorController idle;
        [SerializeField] Material[] fabrics;

        [SerializeField] Mesh box, sheet, block;
        [SerializeField] Material[] boxPaint;
        [SerializeField] Material pages, chalk;

        internal static GameObject Supplies(Transform parent, bool ledger)
        {
            var kit = Resources.Load<EiraAppearance>("HabitantesDeLaEstacion");
            var crate = Piece(parent, ledger ? "Atril del libro de guardias" : "Caja de aceite y provisiones", kit.box, kit.boxPaint);
            if (ledger)
            {
                var book = Piece(crate.transform, "Libro de la sanadora", kit.sheet, new[] { kit.pages });
                book.transform.localPosition = Vector3.up * (kit.box.bounds.max.y + .015f);
                book.transform.localRotation = Quaternion.Euler(90, -8, 0);
                book.transform.localScale = new Vector3(.47f,.32f,1f);
            }
            return crate;
        }

        internal static void Notches(Transform post, float height)
        {
            var kit = Resources.Load<EiraAppearance>("HabitantesDeLaEstacion");
            for (int i = 0; i < 2; i++)
            {
                var notch = Piece(post, "Muesca de Eira " + (i+1), kit.block, new[] { kit.chalk });
                notch.transform.localPosition = Vector3.up * (height * .44f + i * .095f);
                notch.transform.localRotation = Quaternion.Euler(0,0,-12);
                notch.transform.localScale = new Vector3(.19f,.030f,.12f);
            }
        }

        static GameObject Piece(Transform parent, string label, Mesh mesh, Material[] colours)
        {
            var go = new GameObject(label);
            go.transform.SetParent(parent,false);
            go.AddComponent<MeshFilter>().sharedMesh = mesh;
            go.AddComponent<MeshRenderer>().sharedMaterials = colours;
            return go;
        }

        public static GameObject Spawn(Transform parent, bool junco = false)
        {
            var kit = Resources.Load<EiraAppearance>("HabitantesDeLaEstacion");
            var person = Instantiate(junco ? kit.juncoBody : kit.body, parent, false);
            person.name = junco ? "Junco" : "Eira";
            person.transform.SetLocalPositionAndRotation(Vector3.zero, Quaternion.identity);
            var skeleton = person.transform.Find("Mora");
            if (skeleton) skeleton.name = "Esqueleto";
            var animator = person.GetComponent<Animator>();
            if (!animator) animator = person.AddComponent<Animator>();
            animator.avatar = null;
            animator.runtimeAnimatorController = kit.idle;
            animator.applyRootMotion = false;
            var dye = new MaterialPropertyBlock();
            foreach (var renderer in person.GetComponentsInChildren<Renderer>())
            {
                var slots = renderer.sharedMaterials;
                for (int i = 0; i < slots.Length; i++)
                {
                    if (!slots[i]) continue;
                    string part = slots[i].name;
                    var painted = System.Array.Find(kit.fabrics, fabric => fabric.name == "Mora " + part);
                    if (painted) slots[i] = painted;
                    if (part == "Panuelo" || part == "Chaleco")
                    {
                        dye.SetColor("_BaseColor", junco ? new Color(.22f,.57f,.54f) : new Color(.65f,.33f,.20f));
                        renderer.SetPropertyBlock(dye, i);
                    }
                }
                renderer.sharedMaterials = slots;
            }
            return person;
        }
    }
}
