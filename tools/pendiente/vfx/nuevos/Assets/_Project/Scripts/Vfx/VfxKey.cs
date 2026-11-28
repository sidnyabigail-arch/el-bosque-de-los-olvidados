namespace ElBosque.Vfx
{
    /// <summary>
    /// Los efectos de partículas del juego. Contrato con el código de juego: se pueden añadir claves AL FINAL, pero no quitar,
    /// renombrar ni reordenar las que hay (el número de cada una indexa las reservas).
    /// Cada clave dice qué punto espera (position) y hacia dónde (forward). Los tamaños ya están pensados para la cámara de juego
    /// (9,5 m de alto visibles, gato de 0,85 m): scale = 1 es el tamaño de diseño.
    /// </summary>
    public enum VfxKey
    {
        /// <summary>Impacto de los golpes 1 y 2 del gato sobre madera o raíz. position = el punto del golpe (en la superficie golpeada).</summary>
        GolpeLigero,
        /// <summary>Impacto del tercer golpe (remate). position = el punto del golpe.</summary>
        GolpeRemate,
        /// <summary>
        /// Arco del zarpazo 1 (de izquierda a derecha). position = el centro del gato a la altura de la pata (~0,45 m), SIN
        /// adelantarlo: el arco ya va de 0,48 a 0,78 m por delante. forward = hacia donde golpea. Vale con Attach al gato.
        /// </summary>
        EstelaGolpe1,
        /// <summary>Arco del zarpazo 2 (de derecha a izquierda). Como <see cref="EstelaGolpe1"/>.</summary>
        EstelaGolpe2,
        /// <summary>Arco del remate, más ancho, con eco y motas. Como <see cref="EstelaGolpe1"/> (llega a 0,95 m).</summary>
        EstelaRemate,
        /// <summary>Polvo de un paso al andar. position = el pie que pisa (en el suelo), forward = hacia donde anda.</summary>
        PolvoPaso,
        /// <summary>Polvo de un paso al correr. position = el pie que pisa, forward = hacia donde corre.</summary>
        PolvoCarrera,
        /// <summary>Polvo al frenar o girar en seco. position = los pies, forward = hacia donde iba (el polvo sale por delante).</summary>
        PolvoFrenada,
        /// <summary>Polvo de la esquiva. position = los pies al empezar, forward = sentido de la esquiva (el polvo queda detrás).</summary>
        PolvoEsquiva,
        /// <summary>Polvo al caer al suelo (aro bajo que se abre). position = los pies.</summary>
        PolvoAterrizaje,
        /// <summary>
        /// Anillo dorado de la campanilla. position = los pies del gato. A scale 1 el aro llega a 2,5 m en 0,35 s (el radio y el
        /// tiempo de ResonancePulse): scale = radio / 2,5.
        /// </summary>
        PulsoResonancia,
        /// <summary>Marca dorada sobre el enemigo cuyo ataque interrumpe el pulso. position = el centro de su cuerpo (~0,6 m); dura 0,8 s.</summary>
        PulsoInterrumpe,
        /// <summary>El gato recibe un golpe. position = su pecho (~0,45 m).</summary>
        GatoHerido,
        /// <summary>Recoger una pieza o un objeto. position = donde estaba (en el suelo o sobre él).</summary>
        Recoger,
        /// <summary>
        /// Aviso en el suelo del ataque de raíces de la Corteza (franja de 1,6 × 0,9 m de Corteza.cs). position = el CENTRO de la
        /// franja en el suelo (unos 0,8–0,9 m por delante de sus pies), forward = el frente de la Corteza. El golpe cae a los
        /// 0,8 s (con Play(..., seconds) se ajusta a otra ventana). Para el barrido, <see cref="CortezaAvisoBarrido"/>.
        /// </summary>
        CortezaAviso,
        /// <summary>Las raíces rompen el suelo (al golpear). position = el centro de la franja, forward = el frente de la Corteza.</summary>
        CortezaRaizSale,
        /// <summary>Astillas de corteza al recibir un golpe. position = el punto del golpe, forward = sentido del golpe (del gato hacia ella).</summary>
        CortezaAstillas,
        /// <summary>
        /// La Corteza vencida: el sello que parpadea y se apaga (0,9 s), placas que caen mientras se desmonta y polvo de la base,
        /// también al hundirse (4,2 s). position = el centro de su cuerpo (0,6 m sobre los pies), forward = su frente.
        /// </summary>
        CortezaDerrota,
        /// <summary>
        /// Aviso del barrido de las Cortezas de la noche: abanico de ±112° y 1,48 m alrededor de ella. position = sus pies,
        /// forward = su frente; el golpe cae a los 0,9 s. Añadida por la biblioteca; no estaba en el contrato inicial.
        /// </summary>
        CortezaAvisoBarrido,
    }
}
