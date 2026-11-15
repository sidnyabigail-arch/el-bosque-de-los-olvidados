using UnityEngine;

namespace ElBosque.UI
{
    /// <summary>Convierte el stick o las flechas en pasos discretos con repetición al mantener.</summary>
    public sealed class PanelNavigation
    {
        const float Threshold = 0.5f;
        const float RepeatSeconds = 0.3f;

        Vector2Int last;
        float nextRepeat;

        /// <summary>Paso de este fotograma: x = −1/+1 a izquierda/derecha, y = −1/+1 arriba/abajo.</summary>
        public Vector2Int Step(Vector2 raw)
        {
            var direction = new Vector2Int(
                raw.x > Threshold ? 1 : raw.x < -Threshold ? -1 : 0,
                raw.y > Threshold ? -1 : raw.y < -Threshold ? 1 : 0);
            if (direction == Vector2Int.zero)
            {
                last = Vector2Int.zero;
                return Vector2Int.zero;
            }
            if (direction != last || Time.unscaledTime >= nextRepeat)
            {
                last = direction;
                nextRepeat = Time.unscaledTime + RepeatSeconds;
                return direction;
            }
            return Vector2Int.zero;
        }
    }
}
