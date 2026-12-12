using System;
using System.Collections.Generic;
using System.Linq;
using ElBosque.Cameras;
using UnityEditor;
using UnityEngine;

namespace ElBosque.EditorTools
{
    public static partial class SandboxBuilder
    {
        static Transform HeartFalseKitchen(Transform world, out Transform entrance, out Transform window,
                                          out Transform cups, out Transform bell)
        {
            const string roomName = "Casa falsa del Corazón";
            Remove(world, roomName);
            Transform room = Group(roomName, world);
            room.localPosition = new Vector3(100, 0, 0);
            var workshop = ReadKit("EstanciaDeNara");
            var bellKit = ReadKit("Cumbres/Cumbres_Taller");
            var chestKit = ReadKit("Subbosque/Subbosque_Arquitectura");

            Dictionary<string, MeshFilter> ReadKit(string path)
            {
                var asset = AssetDatabase.LoadAssetAtPath<GameObject>(Root + "/Art/Models/" + path + ".fbx");
                if (!asset) throw new InvalidOperationException("Falta el modelo " + path);
                return asset.GetComponentsInChildren<MeshFilter>(true).ToDictionary(f => f.sharedMesh.name);
            }
            Material Paint(string path)
            {
                var mat = AssetDatabase.LoadAssetAtPath<Material>(Root + "/Materials/" + path + ".mat");
                if (!mat) throw new InvalidOperationException("Falta el pigmento " + path);
                return mat;
            }
            Transform Model(MeshFilter source, Transform parent, Vector3 pos, float yaw, Func<string, string> pigment)
            {
                var t = Group(source.sharedMesh.name, parent);
                t.SetLocalPositionAndRotation(pos, Quaternion.Euler(0, yaw, 0));
                t.gameObject.AddComponent<MeshFilter>().sharedMesh = source.sharedMesh;
                t.gameObject.AddComponent<MeshRenderer>().sharedMaterials = source.GetComponent<MeshRenderer>()
                    .sharedMaterials.Select(m => Paint(pigment(m.name))).ToArray();
                return t;
            }
            Transform Piece(string key, Vector3 pos, float yaw = 0) =>
                Model(workshop[key], room, pos, yaw, m => "Greybox/Torre de Nara " + m);
            Transform Point(string label, Vector3 pos)
            {
                var t = Group(label, room);
                t.localPosition = pos;
                return t;
            }
            void Wall(int x, int z, int yaw)
            {
                var t = Piece("MuroDeCanteria", new Vector3(x, 0, z), yaw);
                Blocker("Espesor de la pared", t, Vector3.up * 1.49f, new Vector3(2, 2.98f, .28f));
            }
            void Floor(int x, int z)
            {
                Piece("LosasDelTaller", new Vector3(x, 0, z));
                Blocker("Apoyo continuo", room, new Vector3(x, -.105f, z), new Vector3(2, .2f, 2));
            }
            for (int x = -2; x <= 2; x += 2)
            {
                for (int z = -2; z <= 2; z += 2) Floor(x, z);
                Wall(x, 3, 0);
                if (x != 0) Wall(x, -3, 0);
            }
            Floor(0, -4);
            for (int z = -2; z <= 2; z += 2)
            {
                Wall(-3, z, 90);
                if (z != 0) Wall(3, z, 90);
            }
            Piece("ArcoDelUmbral", Vector3.back * 3);
            entrance = Point("Umbral interior a nivel del suelo", new Vector3(0, .035f, -2.32f));
            Piece("VentanalDeNara", new Vector3(2.90f, .38f, 0), -90);
            Blocker("Muro bajo la ventana", room, new Vector3(3, 1.49f, 0), new Vector3(.20f, 2.98f, 2));
            window = Point("Cristal a la derecha", new Vector3(2.72f, .78f, 0));
            Transform fireplace = Piece("ArcoDelUmbral", new Vector3(-2.43f, 0, -1.0f), 90);
            fireplace.localScale = new Vector3(.56f, .46f, 1.15f);
            Transform chimney = Piece("MuroDeCanteria", new Vector3(-2.74f, .17f, -1.0f), 90);
            chimney.localScale = new Vector3(.56f, .75f, .9f);
            Blocker("Hogar de piedra", room, new Vector3(-2.57f, .55f, -1f), new Vector3(.72f, 1.10f, 1.45f));
            var chest = Model(chestKit["Arcon_De_Viveres"], room, new Vector3(-2.25f, 0, .95f), 90,
                              m => "Subbosque/Arquitectura " + m);
            chest.localScale = Vector3.one * .79f;
            var bounds = chest.GetComponent<MeshFilter>().sharedMesh.bounds;
            Blocker("Arcón del hogar", chest, bounds.center, bounds.size);
            Transform table = Piece("MesaDeLasDosTazas", new Vector3(.13f, 0, .4f));
            Blocker("Mesa de la cocina", table, new Vector3(0, .31f, 0), new Vector3(1.59f, .62f, .8f));
            cups = Point("Borde de las tazas", new Vector3(.08f, .88f, .30f));
            var iron = Paint("Greybox/Torre de Nara Herraje");
            var brass = Paint("Greybox/Torre de Nara Latón");
            foreach (float x in new[] {-.38f, .12f})
            {
                Transform cup = Piece("TazaDelTaller", new Vector3(x, .812f, .38f));
                // La cara delantera queda hacia el umbral interior. En cada copia, una grieta y dos grapas junto al borde.
                Hebra(cup, "Grieta", new[] { new Vector3(-.012f,.120f,-.079f), new Vector3(.002f,.104f,-.084f),
                      new Vector3(-.003f,.090f,-.082f), new Vector3(.014f,.072f,-.080f) }, .005f, iron);
                foreach (float y in new[] {.089f, .107f})
                    Hebra(cup, "Grapa de la reparación", new[] { new Vector3(-.016f,y-.004f,-.080f),
                          new Vector3(-.014f,y,-.085f), new Vector3(.014f,y,-.085f), new Vector3(.016f,y-.004f,-.080f) },
                          .0065f, brass);
            }
            bell = Model(bellKit["Campana_De_La_Torre"], room, new Vector3(.63f, .814f, .39f), 0,
                         m => "Cumbres/" + m + " Taller");
            bell.name = "Campanilla falsa sobre la mesa";
            bell.localScale = Vector3.one * .095f;
            var zone = Point("Interior de la copia", new Vector3(0, 1.55f, 0));
            var volume = zone.gameObject.AddComponent<BoxCollider>();
            volume.isTrigger = true;
            volume.size = new Vector3(6, 3.15f, 6);
            var cameraZone = zone.gameObject.AddComponent<CameraZone>();
            SetString(cameraZone, "zoneId", "corazon.casa_falsa");
            Set(cameraZone, "frameEntrance", p => p.boolValue = true);
            SetFloat(cameraZone, "entrancePitch", 8);
            // C13.02: la campanilla propia suena junto a la mesa, con la cámara TER de la casa.
            Set(cameraZone, "allowTerResonance", p => p.boolValue = true);
            var glow = Point("Luz del hogar", new Vector3(-1.96f, .9f, -.98f)).gameObject.AddComponent<Light>();
            glow.type = LightType.Point;
            glow.color = new Color(1, .68f, .40f);
            glow.range = 7;
            glow.intensity = 2;
            glow.shadows = LightShadows.None;
            return room;
        }
    }
}
