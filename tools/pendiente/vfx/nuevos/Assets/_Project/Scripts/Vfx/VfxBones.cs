using UnityEngine;

namespace ElBosque.Vfx
{
    /// <summary>
    /// Puntos de enganche por hueso Humanoid (<see cref="Animator.GetBoneTransform"/>), nunca por nombre de objeto: el modelo del
    /// gato se va a sustituir y el Avatar nuevo traerá sus propios nombres. Si el Animator no es Humanoid (la Corteza es Generic) o
    /// no tiene ese hueso, se usa un punto aproximado sobre el propio personaje.
    /// </summary>
    public static class VfxBones
    {
        /// <summary>El Transform del hueso, o el del Animator si no se puede (nunca null si el Animator no lo es).</summary>
        public static Transform Find(Animator character, HumanBodyBones bone)
        {
            if (character == null) return null;
            if (character.isHuman && character.avatar != null)
            {
                Transform t = character.GetBoneTransform(bone);
                if (t != null) return t;
            }
            return character.transform;
        }

        /// <summary>
        /// Posición del hueso en el mundo. Sin hueso, una altura aproximada sobre el personaje (pies en el suelo, manos a media
        /// altura, pecho y cabeza más arriba) proporcional a su escala.
        /// </summary>
        public static bool TryPosition(Animator character, HumanBodyBones bone, out Vector3 position)
        {
            position = default;
            if (character == null) return false;
            if (character.isHuman && character.avatar != null)
            {
                Transform t = character.GetBoneTransform(bone);
                if (t != null)
                {
                    position = t.position;
                    return true;
                }
            }
            Transform root = character.transform;
            position = root.position + root.up * (FallbackHeight(bone) * root.lossyScale.y);
            return true;
        }

        /// <summary>Altura aproximada (en metros, para un personaje de 0,85 m) de cada hueso, por si el modelo no es Humanoid.</summary>
        public static float FallbackHeight(HumanBodyBones bone)
        {
            switch (bone)
            {
                case HumanBodyBones.LeftFoot:
                case HumanBodyBones.RightFoot:
                case HumanBodyBones.LeftToes:
                case HumanBodyBones.RightToes:
                    return 0.03f;
                case HumanBodyBones.LeftLowerLeg:
                case HumanBodyBones.RightLowerLeg:
                    return 0.12f;
                case HumanBodyBones.Hips:
                    return 0.28f;
                case HumanBodyBones.LeftHand:
                case HumanBodyBones.RightHand:
                    return 0.32f;
                case HumanBodyBones.Spine:
                case HumanBodyBones.Chest:
                case HumanBodyBones.UpperChest:
                    return 0.40f;
                case HumanBodyBones.Neck:
                    return 0.50f;
                case HumanBodyBones.Head:
                    return 0.62f;
                default:
                    return 0.35f;
            }
        }
    }
}
