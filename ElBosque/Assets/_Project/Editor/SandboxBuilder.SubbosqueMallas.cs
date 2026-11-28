using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;

namespace ElBosque.EditorTools
{
    public static partial class SandboxBuilder
    {
        // Las escenas archivadas siguen apuntando a las mallas con coordenadas antiguas.
        const string SubEditableMeshes = SubMeshes + "/Elementos editables";

        static Mesh SubSaveEditableMesh(Mesh mesh, string name)
        {
            if (!AssetDatabase.IsValidFolder(SubEditableMeshes))
                AssetDatabase.CreateFolder(SubMeshes, "Elementos editables");
            mesh.name = name;
            var path = SubEditableMeshes + "/" + name + ".asset";
            var existing = AssetDatabase.LoadAssetAtPath<Mesh>(path);
            if (!existing)
            {
                AssetDatabase.CreateAsset(mesh, path);
                return mesh;
            }
            // CopySerialized conserva el GUID. Invalida también los búferes que ya dibuja el Editor.
            existing.Clear(false);
            EditorUtility.CopySerialized(mesh, existing);
            existing.MarkModified();
            existing.UploadMeshData(false);
            EditorUtility.SetDirty(existing);
            Object.DestroyImmediate(mesh);
            return existing;
        }

        static GameObject SubMeshObject(string name, Transform parent, Vector3 at, Mesh mesh, Material[] materials)
        {
            var go = Group(name, parent).gameObject;
            go.transform.position = at;
            go.AddComponent<MeshFilter>().sharedMesh = mesh;
            go.AddComponent<MeshRenderer>().sharedMaterials = materials;
            return go;
        }

        static void SubSaveRootSection(string name, Transform parent, SubGeometry[] colors, Material[] materials)
        {
            var pieces = new CombineInstance[colors.Length];
            var bounds = colors[0].WorldBounds();
            foreach (var color in colors) bounds.Encapsulate(color.WorldBounds());
            for (int i = 0; i < colors.Length; i++)
                pieces[i].mesh = colors[i].BuildMesh(bounds.center);
            var mesh = new Mesh();
            mesh.CombineMeshes(pieces, false, false);
            foreach (var piece in pieces) Object.DestroyImmediate(piece.mesh);
            var go = SubMeshObject(name, parent, bounds.center, SubSaveEditableMesh(mesh, name), materials);
            go.GetComponent<MeshRenderer>().shadowCastingMode = ShadowCastingMode.Off;
        }
    }
}
