using System.Collections.Generic;
using ElBosque.Audio;
using UnityEngine;
using UnityEngine.Animations;
using UnityEngine.Playables;

namespace ElBosque.Mission
{
    /// <summary>Mezcla los tres clips del gato sobre el colchón sin mover su controlador físico.</summary>
    [DefaultExecutionOrder(1001)]
    public class BedPerformance : MonoBehaviour
    {
        [SerializeField] Animator actor;
        [SerializeField] Transform mattress;
        [SerializeField] AnimationClip idle, asleep, awake;
        [SerializeField] AudioClip knock;
        [SerializeField] SkinnedMeshRenderer blanket;
        [SerializeField] Texture2D closedEyes;

        struct Limb
        {
            public Transform joint, tip;
            public Vector3 tucked;
            public Quaternion animated;
        }
        Limb[] limbs;
        Renderer face;
        int faceSlot;
        MaterialPropertyBlock openFace, sleepFace;
        bool eyesShut, tucked;
        static readonly int BaseMap = Shader.PropertyToID("_BaseMap");

        Cutscene scene;
        AudioSource voice;
        PlayableGraph graph;
        AnimationMixerPlayable mixer;
        AnimationClipPlayable[] poses;
        Vector3 restPosition;
        Quaternion restRotation;
        int knocks;
        public int KnockCount => knocks;
        static readonly float[] Times = { 2.43f, 2.87f, 3.79f };

        void Awake()
        {
            scene = GetComponent<Cutscene>();
            voice = GetComponent<AudioSource>();
            var bones = new Dictionary<string, Transform>();
            foreach (Transform bone in actor.GetComponentsInChildren<Transform>(true)) bones[bone.name] = bone;
            var pose = new List<Limb>();
            foreach (var side in new[] { "Left", "Right" })
            {
                float inward = side == "Left" ? .30f : -.30f;
                void Bend(string joint, string tip, Vector3 towards)
                {
                    if (bones.TryGetValue(side + joint, out Transform a) && bones.TryGetValue(side + tip, out Transform b))
                        pose.Add(new Limb { joint = a, tip = b, tucked = towards });
                }
                Bend("UpLeg", "Leg", new Vector3(inward * .15f, -.59f, .80f));
                Bend("Leg", "Foot", new Vector3(0, -.33f, -.94f));
                Bend("Arm", "ForeArm", new Vector3(-inward, -.72f, .64f));
                Bend("ForeArm", "Hand", new Vector3(inward, .68f, .68f));
            }
            limbs = pose.ToArray();
            openFace = new MaterialPropertyBlock();
            sleepFace = new MaterialPropertyBlock();
        }

        void LateUpdate()
        {
            if (!scene.ShowingSteps) { Release(); return; }
            if (!graph.IsValid()) StartPose();
            float t = scene.CurrentTime;
            float curl = Mathf.SmoothStep(0, 1, Mathf.InverseLerp(.18f, 1.08f, t));
            float rise = Mathf.SmoothStep(0, 1, Mathf.InverseLerp(4.09f, 4.51f, t));
            float stand = Mathf.SmoothStep(0, 1, Mathf.InverseLerp(4.60f, 4.98f, t));
            mixer.SetInputWeight(0, 1f - curl + stand);
            mixer.SetInputWeight(1, curl * (1f - rise));
            mixer.SetInputWeight(2, rise * (1f - stand));
            poses[0].SetTime(t);
            poses[1].SetTime(t % asleep.length);
            poses[2].SetTime(Mathf.Clamp((t - 4.02f) * 1.35f, 0f, awake.length));
            RestoreLimbs();
            graph.Evaluate(0f);

            // La malla sube al colchón y baja al mismo lado. El punto seguro queda libre sobre el suelo.
            Transform model = actor.transform;
            // Los pies quedan hacia el borde y la cabeza junto a la almohada. El eje vertical del
            // esqueleto se tumba a lo largo del colchón y el hocico se orienta hacia la cámara.
            Quaternion onSide = Quaternion.LookRotation((mattress.right + .48f * mattress.up).normalized, -mattress.forward);
            Vector3 standingOnBed = mattress.TransformPoint(new Vector3(.03f, -.14f, -.34f));
            Vector3 pillow = model.parent.InverseTransformPoint(Vector3.Lerp(mattress.position, standingOnBed, rise));
            Quaternion sideLocal = Quaternion.Inverse(model.parent.rotation) * onSide;
            float onBed = curl * (1f - stand);
            model.localPosition = Vector3.Lerp(restPosition, pillow, onBed)
                + Vector3.up * (.16f * Mathf.Sin(onBed * Mathf.PI));
            model.localRotation = Quaternion.Slerp(restRotation, sideLocal, onBed * (1f - rise));
            float sleepWeight = curl * (1f - rise);
            float breath = .5f + .5f * Mathf.Sin(3.85f * (t - .84f));
            model.localPosition += model.parent.InverseTransformVector(mattress.up * (.009f * breath * sleepWeight));
            if (sleepWeight > .001f) CurlLimbs(sleepWeight);
            if (blanket)
            {
                float pull = Mathf.SmoothStep(0, 1, Mathf.InverseLerp(.52f, 1.31f, t));
                float push = Mathf.SmoothStep(0, 1, Mathf.InverseLerp(4.06f, 4.48f, t));
                blanket.SetBlendShapeWeight(0, (96f + 4f * breath) * pull * (1f - push));
            }
            ShutEyes(t >= .83f && t < 4.12f);
            if (knocks < Times.Length && t >= Times[knocks])
            {
                voice.pitch = .92f + knocks * .055f;
                voice.PlayOneShot(knock, GameAudio.EffectsVolume * (.55f + knocks * .12f));
                knocks++;
            }
        }

        void CurlLimbs(float weight)
        {
            for (int i = 0; i < limbs.Length; i++)
            {
                var limb = limbs[i];
                limb.animated = limb.joint.localRotation;
                var segment = limb.tip.position - limb.joint.position;
                Quaternion turn = Quaternion.FromToRotation(segment, actor.transform.TransformDirection(limb.tucked));
                limb.joint.rotation = Quaternion.Slerp(Quaternion.identity, turn, weight) * limb.joint.rotation;
                limbs[i] = limb;
            }
            tucked = true;
        }

        void RestoreLimbs()
        {
            if (!tucked) return;
            foreach (var limb in limbs) limb.joint.localRotation = limb.animated;
            tucked = false;
        }

        void ShutEyes(bool close)
        {
            if (!face || !closedEyes || close == eyesShut) return;
            if (close)
            {
                face.GetPropertyBlock(openFace, faceSlot);
                face.GetPropertyBlock(sleepFace, faceSlot);
                sleepFace.SetTexture(BaseMap, closedEyes);
                face.SetPropertyBlock(sleepFace, faceSlot);
            }
            else face.SetPropertyBlock(openFace.isEmpty ? null : openFace, faceSlot);
            eyesShut = close;
        }

        void StartPose()
        {
            // CatLook sustituye los materiales antiguos de la escena tras Awake. Se resuelven cuando
            // empieza el corto, después de que la apariencia del gato esté definitivamente instalada.
            foreach (var skin in actor.GetComponentsInChildren<SkinnedMeshRenderer>(true))
            {
                var slots = skin.sharedMaterials;
                for (int i = 0; i < slots.Length; i++)
                    if (slots[i] && slots[i].shader.name == "ElBosque/DibujoPersonaje") { face = skin; faceSlot = i; break; }
                if (face) break;
            }
            restPosition = actor.transform.localPosition;
            restRotation = actor.transform.localRotation;
            graph = PlayableGraph.Create("Tres golpes — gato");
            graph.SetTimeUpdateMode(DirectorUpdateMode.Manual);
            mixer = AnimationMixerPlayable.Create(graph, 3);
            poses = new[] { AnimationClipPlayable.Create(graph, idle), AnimationClipPlayable.Create(graph, asleep), AnimationClipPlayable.Create(graph, awake) };
            for (int i = 0; i < poses.Length; i++) graph.Connect(poses[i], 0, mixer, i);
            AnimationPlayableOutput.Create(graph, "Cama", actor).SetSourcePlayable(mixer);
            graph.Play();
        }

        void Release()
        {
            if (!graph.IsValid()) return;
            RestoreLimbs();
            ShutEyes(false);
            if (blanket) blanket.SetBlendShapeWeight(0, 0f);
            graph.Destroy();
            if (voice != null) voice.Stop();
            if (actor != null)
            {
                actor.transform.SetLocalPositionAndRotation(restPosition, restRotation);
                actor.ResetTrigger("Despertar");
                actor.Play("Locomoción", 0, 0f);
            }
            knocks = 0;
        }

        void OnDisable() => Release();
    }
}
