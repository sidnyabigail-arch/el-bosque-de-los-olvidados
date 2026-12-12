using System;
using System.Linq;
using ElBosque.Interaction;
using ElBosque.Mission;
using UnityEditor;
using UnityEngine;

namespace ElBosque.EditorTools
{
    public static partial class SandboxBuilder
    {
        static void ApplyFloodedPierClimb(Transform journey)
        {
            var grip = journey.Find("Primer agarre junto a la barca");
            var floor = journey.Find("Piso del primer ascenso");
            var plaque = journey.Find("Placa sobre el embarcadero");
            if (!grip || !grip.TryGetComponent<FloodedStation>(out var climb) || climb.PersistentId != "sumergida.agarre" ||
                !floor || !floor.GetComponent<BoxCollider>() ||
                !plaque || !plaque.TryGetComponent<InspectionPoint>(out var page) || page.PersistentId != FloodedVillage.Plaque)
                throw new InvalidOperationException("Faltan el agarre, su piso o la placa de la llave.");

            // Las mallas son las del kit de pasarelas y los herrajes del relojero.
            // Leer los materiales existentes evita que una reparación local los vuelva a hornear.
            Mesh Beam(string id)
            {
                if (!HasSumergidaPiece(id)) throw new InvalidOperationException("Falta la pieza " + id);
                return sumergidaPieces[id].mesh;
            }
            Material Finish(string id)
            {
                string path = $"{SumergidaMaterialFolder}/{SumergidaMaterials[id].Name}.mat";
                var material = AssetDatabase.LoadAssetAtPath<Material>(path);
                return material ? material : throw new InvalidOperationException("Falta " + path);
            }
            var beam = Beam("Larguero");
            var cross = Beam("Travesano");
            var board = Beam("Tablon_B");
            var kit = AssetDatabase.LoadAssetAtPath<GameObject>("Assets/_Project/Art/Models/InstrumentosDelLago.fbx");
            if (!kit) throw new InvalidOperationException("Falta el kit del relojero.");
            var parts = kit.GetComponentsInChildren<MeshFilter>(true);
            var bolt = parts.Single(m => m.name == "Perno_De_Bronce").sharedMesh;
            var binding = parts.Single(m => m.name == "Nudo_De_Orden").sharedMesh;
            var dark = Finish("MaderaAldeaOscura");
            var wood = Finish("MaderaAldea");
            var light = Finish("MaderaAldeaClara");
            var brass = Finish("LatonAldea");
            var rope = Finish("CuerdaAldea");
            var ink = Finish("VentanaOscura");

            // El mismo ajuste por bounds que Timber. Solo dibujo, incluidos los travesaños
            // que caen sobre la trayectoria del ascenso y la tarima móvil inferior.
            void Fit(Transform parent, string name, Mesh mesh, Material material, Vector3 center, Vector3 size, Quaternion rotation)
            {
                var part = Group(name, parent);
                var bounds = mesh.bounds;
                var scale = new Vector3(size.x / bounds.size.x, size.y / bounds.size.y, size.z / bounds.size.z);
                part.localScale = scale;
                part.SetLocalPositionAndRotation(center - rotation * Vector3.Scale(bounds.center, scale), rotation);
                part.gameObject.AddComponent<MeshFilter>().sharedMesh = mesh;
                part.gameObject.AddComponent<MeshRenderer>().sharedMaterials = Enumerable.Repeat(material, mesh.subMeshCount).ToArray();
            }
            void Span(Transform parent, string name, Vector3 a, Vector3 b, float height, float depth, Material material)
            {
                var offset = b - a;
                Fit(parent, name, cross, material, (a + b) * .5f, new Vector3(offset.magnitude, height, depth),
                    Quaternion.FromToRotation(Vector3.right, offset));
            }
            const string ladderName = "Escala de maromas y presa de latón";
            const string supportName = "Pilotes del primer ascenso";
            const string plateName = "Placa remachada del risco";
            var ladder = Group(ladderName + " en montaje", grip);
            var supports = Group(supportName + " en montaje", floor);
            var sign = Group(plateName + " en montaje", plaque);
            try
            {
                // El nudo y el peldaño de la tercera orden quedan en el vano central.
                // Dos vigas corridas recogen las tablas y descargan en el costado del muelle.
                foreach (int side in new[] { -1, 1 })
                {
                    float z = side * .455f;
                    Fit(supports, "Viga de carga", beam, dark, new Vector3(.02f,-.125f,z),
                        new Vector3(1.39f,.135f,.14f), Quaternion.identity);
                    Span(supports, "Pilote de ribera", new Vector3(.669f,-2.12f,z),
                        new Vector3(.669f,-.04f,z), .14f,.14f,wood);
                    Span(supports, "Tornapunta", new Vector3(.669f,-.58f,z),
                        new Vector3(.29f,-.145f,z), .085f,.105f,dark);
                }
                Span(supports, "Pilote al pie de la escala",new Vector3(-.55f,-1.21f,.46f),
                    new Vector3(-.55f,-.08f,.46f),.125f,.125f,dark);
                Span(supports, "Viga bajo el borde libre", new Vector3(-.55f,-.135f,.48f),
                    new Vector3(-.55f,-.135f,-.49f),.12f,.12f,dark);

                // La primera barra atraviesa el punto de interacción existente a 35 cm.
                Vector3 Rail(float y) => new Vector3(0,y,-.39f * (y - .35f));
                foreach (int side in new[] { -1, 1 })
                {
                    var lateral = Vector3.right * (.265f * side);
                    Span(ladder, "Zanca de madera", Rail(-.03f) + lateral, Rail(1.37f) + lateral, .087f,.09f,wood);
                    Fit(ladder, "Ligadura del larguero", binding, rope, Rail(1.20f) + lateral,
                        new Vector3(.155f,.17f,.145f),Quaternion.Euler(-21f,0,0));
                }
                for (int i = 0; i < 4; i++)
                {
                    var at = Rail(.35f + i * .265f);
                    if (i == 0)
                        Fit(ladder, "Presa de latón", bolt, brass, at, new Vector3(.079f,.65f,.079f),Quaternion.Euler(0,0,90));
                    else
                        Fit(ladder, "Peldaño de fresno " + i, cross, light, at, new Vector3(.61f,.065f,.09f), Quaternion.identity);
                }

                // La cámara ISO mira desde el agua y se lee desde el rellano opuesto.
                // El relieve de dos cumbres se repite en ambas caras de la placa.
                foreach (int side in new[] { -1, 1 })
                    Span(sign, "Pie del cartel", new Vector3(side*.205f,-.045f,0),
                        new Vector3(side*.205f,.49f,0),.072f,.08f,dark);
                Fit(sign, "Respaldo de nogal", board, wood, new Vector3(0,.406f,0),
                    new Vector3(.68f,.10f,.372f),Quaternion.Euler(90,0,0));
                foreach (int side in new[] { -1, 1 })
                {
                    float face = side * .061f;
                    Fit(sign, "Placa de latón", board, brass, new Vector3(0,.41f,face),
                        new Vector3(.586f,.028f,.288f),Quaternion.Euler(90,0,0));
                    float relief = side * .082f;
                    Vector3 Peak(float x, float y) => new Vector3(x,y,relief);
                    Span(sign,"Senda del risco",Peak(-.19f,.352f),Peak(-.055f,.505f),.026f,.022f,ink);
                    Span(sign,"Ladera alta",Peak(-.055f,.505f),Peak(.064f,.352f),.026f,.022f,ink);
                    Span(sign,"Collado",Peak(.018f,.408f),Peak(.093f,.462f),.025f,.022f,ink);
                    Span(sign,"Ladera baja",Peak(.093f,.462f),Peak(.19f,.352f),.025f,.022f,ink);
                }
                foreach (int side in new[] { -1, 1 })
                    Fit(sign, "Remache pasante", bolt, dark, new Vector3(side*.245f,.412f,0),
                        new Vector3(.036f,.185f,.036f),Quaternion.Euler(90,0,0));
            }
            catch
            {
                foreach (var root in new[] { ladder, supports, sign }) UnityEngine.Object.DestroyImmediate(root.gameObject);
                throw;
            }

            // Conservar las referencias de interacción, la cámara de lectura y las tablas del piso.
            void RetireMarker(Transform marker, int cuts)
            {
                Remove(marker, "Tabla a la vista");
                for (int i = 1; i <= cuts; i++) Remove(marker, "Incisión " + i);
            }
            RetireMarker(grip, 3);
            RetireMarker(plaque, 2);
            Remove(grip, ladderName);
            Remove(floor, supportName);
            Remove(plaque, plateName);
            ladder.name = ladderName;
            supports.name = supportName;
            sign.name = plateName;
        }
    }
}
