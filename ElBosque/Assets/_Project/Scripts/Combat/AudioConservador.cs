using ElBosque.Audio;
using UnityEngine;

namespace ElBosque.Combat
{
    /// <summary>Las órdenes salen del jefe. El golpe suena donde se abre la tierra o arranca el embate.</summary>
    public static class AudioConservador
    {
        public static void Avisar(AtaquesConservador.Patron patron, Vector3 posicion)
        {
            switch (patron)
            {
                case AtaquesConservador.Patron.Irrupcion: GameAudio.PlayAt("conservador_irrupcion_aviso", posicion); break;
                case AtaquesConservador.Patron.Barrido: GameAudio.PlayAt("conservador_barrido_aviso", posicion); break;
                case AtaquesConservador.Patron.Cerco: GameAudio.PlayAt("conservador_cerco_aviso", posicion); break;
            }
        }

        public static void Golpear(AtaquesConservador.Patron patron, Vector3 posicion)
        {
            switch (patron)
            {
                case AtaquesConservador.Patron.Irrupcion: GameAudio.PlayAt("conservador_irrupcion_golpe", posicion); break;
                case AtaquesConservador.Patron.Barrido: GameAudio.PlayAt("conservador_barrido_golpe", posicion); break;
                case AtaquesConservador.Patron.Cerco: GameAudio.PlayAt("conservador_cerco_golpe", posicion); break;
            }
        }

        public static void AvisarEmbate(Vector3 posicion) => GameAudio.PlayAt("conservador_embate_aviso", posicion);
        public static void LanzarEmbate(Vector3 posicion) => GameAudio.PlayAt("conservador_embate_salida", posicion);
    }
}
