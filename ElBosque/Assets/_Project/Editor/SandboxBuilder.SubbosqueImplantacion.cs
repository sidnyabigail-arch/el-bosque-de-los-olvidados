using System;
using System.Globalization;
using System.IO;
using System.Linq;
using UnityEngine;

namespace ElBosque.EditorTools
{
    public static partial class SandboxBuilder
    {
        // Cada línea lleva centro de apoyo, giro alrededor de la vertical y escala local.
        // La última columna identifica el andén de los detalles que se añaden al recorrido.
        static void SubImplantarPlano(Transform mundo)
        {
            string archivo = Path.GetFullPath(Path.Combine(Application.dataPath,
                "../../Art/Subbosque/referencia/colocaciones-medidas.tsv"));
            var filas = File.ReadLines(archivo).Skip(1).Where(linea => linea.Length > 0)
                .Select(linea => linea.Split('\t')).ToArray();
            var existentes = filas.Where(campos => campos.Length == 8 || campos[8].Length == 0)
                .ToLookup(campos => campos[0]);
            var instancias = mundo.GetComponentsInChildren<MeshFilter>(true)
                .Where(filtro => filtro.sharedMesh && existentes.Contains(filtro.sharedMesh.name))
                .ToLookup(filtro => filtro.sharedMesh.name, filtro => filtro.transform);

            foreach (var familia in existentes)
            {
                var objetos = instancias[familia.Key].ToArray();
                if (objetos.Length != familia.Count())
                    throw new InvalidDataException($"{familia.Key}: {objetos.Length} instancias para {familia.Count()} sitios medidos.");
                int indice = 0;
                foreach (var campos in familia)
                {
                    Transform pieza = objetos[indice++];
                    // Los apliques ya tienen su mecha colocada. El nuevo origen de la
                    // carpintería no altera el foco de la luz en la pared.
                    var anclajes = pieza.Cast<Transform>()
                        .Select(hijo => (hijo, pose: new Pose(hijo.position, hijo.rotation))).ToArray();
                    SubAplicarPose(pieza, campos);
                    foreach (var anclaje in anclajes)
                        anclaje.hijo.SetPositionAndRotation(anclaje.pose.position, anclaje.pose.rotation);
                }
            }

            var calles = mundo.Find("Terrazas y calles");
            foreach (var campos in filas.Where(campos => campos.Length > 8 && campos[8].Length > 0))
            {
                var terraza = calles.Find(campos[8]);
                if (!terraza || !subPieces.TryGetValue(campos[0], out var taller))
                    throw new InvalidDataException($"Falta el apoyo o la pieza de {campos[0]} en {campos[8]}.");
                var go = SubMeshObject(campos[0], terraza, Vector3.zero, taller.mesh, taller.mats);
                SubAplicarPose(go.transform, campos);
                if (campos[0] == "Cajon_De_Mercancias")
                    go.AddComponent<MeshCollider>().sharedMesh = taller.mesh;
            }
            Physics.SyncTransforms();
        }

        static void SubAplicarPose(Transform pieza, string[] campos)
        {
            float Dato(int columna) => float.Parse(campos[columna], CultureInfo.InvariantCulture);
            pieza.localScale = new Vector3(Dato(5), Dato(6), Dato(7));
            pieza.SetPositionAndRotation(new Vector3(Dato(1), Dato(3), Dato(2)), Quaternion.Euler(0f, Dato(4), 0f));
        }
    }
}
