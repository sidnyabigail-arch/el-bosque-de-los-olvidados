using UnityEngine;

namespace ElBosque.Vfx
{
    /// <summary>
    /// Lo único de los efectos que es un archivo: la referencia al sombreador de las partículas, en
    /// <c>Scripts/Vfx/Resources/VfxRecursos.asset</c>. Está ahí para que el sombreador entre en una compilación del juego (en el
    /// Editor bastaría con Shader.Find). Texturas, materiales y mallas se generan por código al arrancar (<see cref="VfxAssets"/>).
    /// </summary>
    public sealed class VfxRecursos : ScriptableObject
    {
        [Tooltip("ElBosque/Vfx/Dibujo (Shaders/VfxDibujo.shader).")]
        public Shader dibujo;
    }
}
