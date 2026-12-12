using System.Collections.Generic;
using System.Linq;
using ElBosque.Audio;
using ElBosque.Mission;
using UnityEngine;
using Object = UnityEngine.Object;

namespace ElBosque.EditorTools
{
    /// <summary>
    /// C03.04, la primera mitad del corto: el agua arranca en la toma, baja por el canal con la cámara detrás y llega a las
    /// palas. El agua no aparece de golpe: los tramos de la artesa cuelgan de pivotes que <see cref="CutsceneWaterFront"/> estira hasta
    /// donde ha llegado una guía que el corto mueve. La rueda, que sigue sin agua mientras tanto, toma impulso al llegar.
    /// </summary>
    public static partial class SandboxBuilder
    {
        const string FrontHeadName = "Guía del frente de agua";
        const string CrestName = "Cresta del agua";
        const string FallSoundName = "Caída del canal (sonido)";

        /// <summary>Metros que la guía arranca antes de la toma y se pasa del final, para que el primer y el último tramo queden justos.</summary>
        const float FrontOverrun = .35f;
        /// <summary>Velocidad del agua al salir y al llegar (la caída la acelera).</summary>
        const float FrontSlow = 3.2f, FrontFast = 9.6f;
        /// <summary>Segundo del corto en que el agua empieza a avanzar.</summary>
        const float FrontStarts = .6f;

        /// <summary>
        /// Deja el acueducto de la escena ya montada igual que el que construye <see cref="BuildMillRace"/>, sin rehacerlo (ni
        /// perder lo que otros hayan puesto encima): cuelga cada tira de agua de su pivote y monta el frente. Idempotente.
        /// </summary>
        static void ConvertirAguaEnTramos(Transform mill, Transform race)
        {
            Transform flow = race.Find("Agua del canal");
            var pivots = new List<Transform>();
            var lengths = new List<float>();
            const float width = .78f;
            foreach (Transform child in flow.Cast<Transform>().ToArray())
            {
                if (child.name == "Tramo de agua")
                {
                    Transform strip = child.Find("Agua");
                    pivots.Add(child);
                    lengths.Add(strip.localScale.z - width);
                    continue;
                }
                if (child.name != "Agua") continue;
                // La tira de antes: un cubo centrado en el tramo, con el largo más su ancho.
                float length = child.localScale.z - width;
                Transform reach = Group("Tramo de agua", flow);
                reach.SetPositionAndRotation(child.position - child.forward * (length / 2f), child.rotation);
                child.SetParent(reach, true);
                pivots.Add(reach);
                lengths.Add(length);
            }
            if (pivots.Count == 0) throw new System.InvalidOperationException("No encuentro las tiras de agua del canal.");
            var old = race.GetComponent<CutsceneWaterFront>();
            if (old) Object.DestroyImmediate(old);
            Remove(race, FrontHeadName);
            MontarFrenteDeAgua(race, mill, pivots, lengths, flow.Find("Caída sobre la rueda").gameObject);
        }

        /// <summary>
        /// Lo que <see cref="BuildMillRace"/> deja sobre los tramos: la guía (aparcada en el final: sin corto, todo lleno), la
        /// cresta de espuma que va delante durante el corto y el componente que estira los tramos y mueve la rueda.
        /// </summary>
        static void MontarFrenteDeAgua(Transform race, Transform mill, List<Transform> pivots, List<float> lengths, GameObject fall)
        {
            Transform last = pivots[pivots.Count - 1];
            Vector3 mouth = last.position + last.forward * lengths[lengths.Count - 1];
            Transform head = Group(FrontHeadName, race);
            head.position = mouth + last.forward * FrontOverrun;
            head.rotation = last.rotation;

            // La cresta: un lomo de agua y unos borbotones que van por delante, solo durante el corto.
            Transform crest = Group(CrestName, head);
            Material water = AguaMaterial.Get();
            Material foam = Mat("Espuma", new Color(0.86f, 0.9f, 0.92f));
            Part(PrimitiveType.Sphere, "Lomo del agua", crest, new Vector3(0f, .02f, -.34f), new Vector3(.66f, .17f, .78f), water);
            Vector3[] foamAt = { new Vector3(-.2f, .09f, -.05f), new Vector3(.17f, .1f, -.1f), new Vector3(0f, .12f, -.26f),
                                 new Vector3(-.12f, .08f, -.42f), new Vector3(.22f, .07f, -.45f), new Vector3(.04f, .06f, .09f) };
            for (int i = 0; i < foamAt.Length; i++)
                Part(PrimitiveType.Sphere, "Borbotón", crest, foamAt[i], Vector3.one * (.12f - .008f * i), foam);
            foreach (Renderer r in crest.GetComponentsInChildren<Renderer>(true))
                r.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
            crest.gameObject.SetActive(false);

            var front = race.gameObject.AddComponent<CutsceneWaterFront>();
            Transform wheel = mill.Find("Rueda");
            SetRef(front, "head", head);
            SetRefs(front, "reaches", pivots.Cast<Object>().ToArray());
            Set(front, "lengths", p =>
            {
                p.arraySize = lengths.Count;
                for (int i = 0; i < lengths.Count; i++) p.GetArrayElementAtIndex(i).floatValue = lengths[i];
            });
            SetRef(front, "fall", fall);
            SetRef(front, "wheel", wheel);
            SetRef(front, "wheelSpinner", wheel.GetComponent<Spinner>());
            Set(front, "degreesBefore", p => p.vector3Value = new Vector3(MillWheelSpin * 0.45f, 0f, 0f));
            Set(front, "degreesAfter", p => p.vector3Value = new Vector3(MillWheelSpin, 0f, 0f));
        }

        /// <summary>
        /// Pasos del agua: la toma, el recorrido con la cámara siguiendo a la guía y la caída sobre las palas. Devuelve el segundo en
        /// que la ventana de memoria puede empezar.
        /// </summary>
        static float AddWaterRun(CutsceneScript s, Transform stage, Transform race)
        {
            var front = race.GetComponent<CutsceneWaterFront>();
            Transform head = front.Head, crest = head.Find(CrestName);
            Vector3 source = front.Source, mouth = front.Mouth;
            Vector3 flow = Vector3.ProjectOnPlane(mouth - source, Vector3.up).normalized;
            // El lado del río: por el otro la cámara se mete en el muro del molino al final del recorrido.
            Vector3 side = Vector3.Cross(flow, Vector3.up);
            Vector3 p0 = source - flow * FrontOverrun, p1 = mouth + flow * FrontOverrun;

            s.Move(0f, "La guía del agua vuelve a la toma", head, 0f, -1f, p0);
            s.Piece(FrontStarts, "La cresta asoma en la toma", crest, CutscenePieceAction.Show);
            s.Move(FrontStarts, "El agua baja por la artesa", head, FrontSlow, FrontFast, p0, p1);
            float arrives = FrontStarts + CutsceneScript.Seconds(FrontSlow, FrontFast, p0, p1);

            // La toma: desde aguas arriba, con el canal entero perdiéndose hacia la rueda.
            Vector3 eye = source - flow * 2.9f + side * 2.2f + Vector3.up * 2.1f;
            Vector3 look = source + flow * 2.4f - Vector3.up * .25f;
            var intake = s.Shot(0f, "La toma suelta el agua", CutsceneFrame.World, eye, look, 46f);
            CutsceneScript.Slide(intake, 1.5f, eye + flow * .7f - Vector3.up * .25f, look + flow * .9f, 44f);
            intake.stillWhenReduced = true;

            // Con el agua: la cámara va con la guía (ejes del mundo), de costado y algo detrás; al acercarse a la rueda, delante.
            var follow = s.Shot(1.5f, "La cámara baja con el agua", CutsceneFrame.Follow,
                side * 3.2f + Vector3.up * 2.1f - flow * 1.7f, flow * 1.5f - Vector3.up * .2f, 45f, head);
            CutsceneScript.Slide(follow, Mathf.Max(arrives - 2.4f, .8f), side * 2.7f + Vector3.up * 2.6f + flow * .2f,
                flow * 1.4f - Vector3.up * .4f, 47f);
            follow.blend = .7f;
            follow.stillWhenReduced = true;

            // La caída: el caudal pega en las palas y la rueda toma impulso.
            Vector3 hub = WheelCenter + Vector3.up * MillWheelLocal.y;
            var wheel = s.Shot(arrives - .9f, "El caudal cae sobre las palas", CutsceneFrame.World,
                hub + new Vector3(-4f, 2.25f, -6.5f), hub + Vector3.up * .6f, 41f);
            wheel.blend = .9f;
            wheel.stillWhenReduced = true;
            CutsceneScript.Slide(wheel, 3.1f, hub + new Vector3(-2f, .95f, -5.2f), hub, 43f);

            var splash = Group(FallSoundName, stage);
            splash.position = hub;
            s.Sound(Mathf.Max(arrives - 2.2f, .2f), SoundKeys.MillRaceFall, splash, 1f);
            s.Piece(arrives + .35f, "La cresta se pierde en la caída", crest, CutscenePieceAction.Hide);
            return arrives + 2.2f;
        }
    }
}
