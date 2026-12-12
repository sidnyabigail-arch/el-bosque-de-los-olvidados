using System.Collections.Generic;
using UnityEngine;

namespace ElBosque.Regions.Archive
{
    /// <summary>
    /// Plano local del mercado del Subbosque (C11.01): qué sectores comparten conexión y por qué tipo de paso.
    /// Solo hay caminos que existen en la escena Subbosque.unity o en la lógica de ArchiveExpedition.
    /// Procedencia de cada cifra: Art/Subbosque/plano-mercado/conexiones.md.
    ///
    /// Posiciones: metros de la escena (x hacia el este, z hacia el norte, la altura no cuenta) convertidos con
    /// <see cref="Normalizar"/> al rectángulo x ∈ [-19, 13], z ∈ [-24, 20]. El resultado va de 0 a 1 con x hacia el
    /// este e y hacia el norte. Para no deformar el plano, quien dibuje debe conservar la proporción
    /// <see cref="AnchoMetros"/> : <see cref="AltoMetros"/> (32 : 44).
    ///
    /// Visibilidad: cada sector y cada camino nombra la bandera que lo revela. Un camino solo se ve si también se ven
    /// sus dos extremos, de modo que nunca queda una línea apuntando a un lugar aún desconocido.
    /// </summary>
    public static class SubbosquePlano
    {
        public enum Simbolo { Pozo, Mercado, Calle, Refugio, Casa, Taller, Lector, Umbral }
        public enum Tipo { Calle, Escalera, Pasarela, Atajo }

        public const string Pozo = "pozo", Mercado = "mercado";
        public const string CalleMedia = "calle_media", Refugio = "refugio", CalleOeste = "calle_oeste",
                            CasaFoto = "casa_foto", Archivo = "archivo", Taller = "taller", Lector = "lector";

        // Rectángulo de la escena que ocupa el plano (metros).
        public const float OrigenX = -19f, AnchoMetros = 32f, OrigenZ = -24f, AltoMetros = 44f;
        /// <summary>Ancho / alto del mundo representado (32 : 44); el dibujo debe respetarla sin estirar.</summary>
        public const float Proporcion = AnchoMetros / AltoMetros;

        public sealed class Sector
        {
            public string Id;
            public string Nombre;
            /// <summary>0..1; x hacia el este, y hacia el norte.</summary>
            public Vector2 Posicion;
            public Simbolo Simbolo;
            /// <summary>Bandera de GameState que revela el sector; null = siempre.</summary>
            public string Requiere;
            public bool Visible => Requiere == null || ArchiveExpedition.Has(Requiere);
        }

        public sealed class Camino
        {
            public string Desde, Hasta;
            public Tipo Tipo;
            /// <summary>Bandera de GameState que revela el camino; null = la de sus extremos.</summary>
            public string Requiere;
            /// <summary>Puntos intermedios 0..1 en el orden Desde → Hasta. Puede ser vacío.</summary>
            public Vector2[] Codos;
            public bool Visible
            {
                get
                {
                    if (Requiere != null && !ArchiveExpedition.Has(Requiere))
                        return false;
                    var a = Buscar(Desde);
                    var b = Buscar(Hasta);
                    return a != null && b != null && a.Visible && b.Visible;
                }
            }
        }

        /// <summary>Metros de la escena (x este, z norte) a 0..1 del plano (x este, y norte).</summary>
        public static Vector2 Normalizar(float x, float z) =>
            new Vector2((x - OrigenX) / AnchoMetros, (z - OrigenZ) / AltoMetros);

        static Vector2[] Codos(params float[] xz)
        {
            var codos = new Vector2[xz.Length / 2];
            for (int i = 0; i < codos.Length; i++)
                codos[i] = Normalizar(xz[2 * i], xz[2 * i + 1]);
            return codos;
        }

        static Sector NuevoSector(string id, string nombre, float x, float z, Simbolo simbolo, string requiere) =>
            new Sector { Id = id, Nombre = nombre, Posicion = Normalizar(x, z), Simbolo = simbolo, Requiere = requiere };

        static Camino NuevoCamino(string desde, string hasta, Tipo tipo, string requiere, params float[] codos) =>
            new Camino { Desde = desde, Hasta = hasta, Tipo = tipo, Requiere = requiere, Codos = Codos(codos) };

        // Posiciones: objetos de Subbosque.unity (Mundo está en el origen y sin giro).
        static readonly Sector[] sectores =
        {
            // «El umbral de vuelta al pozo» (-10,62; -19,79).
            NuevoSector(Pozo, "Pozo de regreso", -10.62f, -19.79f, Simbolo.Pozo, ArchiveExpedition.Started),
            // «Umbral iluminado del mercado» (-7,65; -15,44): la luz del mercado.
            NuevoSector(Mercado, "Mercado", -7.65f, -15.44f, Simbolo.Mercado, ArchiveExpedition.Started),
            // «Umbral de la calle media» (0,36; 1,80), junto al mosaico. El objetivo la nombra al abrir el atajo.
            NuevoSector(CalleMedia, "Calle media", 0.36f, 1.80f, Simbolo.Calle, ArchiveExpedition.ShortcutOpen),
            // «Cerrojo de la puerta oriental» está en (2,10; 8,49); el edificio Refugio_Oriental, en (2,75; 11,05).
            // El objetivo nombra la galería oriental cuando ya se cruzó en los dos sentidos (ToMarket implica ToTerrace).
            NuevoSector(Refugio, "Refugio", 2.75f, 11.05f, Simbolo.Refugio, ArchiveExpedition.ToMarket),
            // Cruce de la calle oeste entre el puente de los estandartes y la subida al archivo (-10,0; 7,8).
            NuevoSector(CalleOeste, "Calle oeste", -10.0f, 7.8f, Simbolo.Calle, ArchiveExpedition.Rescued),
            // Casa_De_La_Fotografia (-14,70; 7,40). El objetivo la nombra tras el rescate.
            NuevoSector(CasaFoto, "Casa de la foto", -14.70f, 7.40f, Simbolo.Casa, ArchiveExpedition.Rescued),
            // Centro de los tres relieves y la orden (-6,8; 10,4). Las inscripciones aparecen con Photo.
            NuevoSector(Archivo, "Archivo", -6.8f, 10.4f, Simbolo.Casa, ArchiveExpedition.Photo),
            // Taller_De_Nara (-3,80; 15,14). El objetivo manda subir al campanario cuando ya hay Order.
            NuevoSector(Taller, "Taller de Nara", -3.8f, 15.14f, Simbolo.Taller, ArchiveExpedition.Order),
            // Centro de las tres ranuras de los atriles (8,8; -7,3). El objetivo nombra el lector con Nara.
            NuevoSector(Lector, "Lector", 8.8f, -7.3f, Simbolo.Lector, ArchiveExpedition.Nara),
        };

        // Los codos siguen las líneas centrales de Art/Subbosque/referencia/terrazas.json (pasos) pasadas a metros.
        static readonly Camino[] caminos =
        {
            // Camino del desembarco al mercado: (-10,59; -19,32) → (-9,52; -17,07) → (-7,67; -15,44).
            NuevoCamino(Pozo, Mercado, Tipo.Calle, null, -9.52f, -17.07f),
            // Atajo: umbral del mercado ↔ umbral de la calle media (ArchiveStation MarketMouth / TerraceMouth).
            NuevoCamino(Mercado, CalleMedia, Tipo.Atajo, ArchiveExpedition.ShortcutOpen),
            // Puente oriental del refugio: (0,51; 2,29) → (1,60; 4,34) → (2,44; 7,62) hasta la puerta.
            NuevoCamino(CalleMedia, Refugio, Tipo.Pasarela, ArchiveExpedition.ToMarket, 1.60f, 4.34f, 2.44f, 7.62f),
            // Puente de los estandartes: dobla en (-3,72; 5,93), (-5,61; 8,22) y (-7,94; 8,69).
            NuevoCamino(CalleMedia, CalleOeste, Tipo.Pasarela, ArchiveExpedition.Rescued,
                  -3.72f, 5.93f, -5.61f, 8.22f, -7.94f, 8.69f),
            // Calle de las dos casas hasta la puerta de la fotografía (-13,0; 5,0) y la casa.
            NuevoCamino(CalleOeste, CasaFoto, Tipo.Calle, ArchiveExpedition.Rescued, -13.0f, 5.0f),
            // Subida al taller aislado: de (-10,04; 8,62) a (-6,69; 10,21) sobre peldaños (1,40 → 2,70 m).
            NuevoCamino(CalleOeste, Archivo, Tipo.Escalera, ArchiveExpedition.Photo),
            // Peldaños del campanario: dobla en (-3,72; 10,59) y sube a (-3,07; 12,26) (2,70 → 3,60 m).
            NuevoCamino(Archivo, Taller, Tipo.Escalera, ArchiveExpedition.Order, -3.72f, 10.59f, -3.07f, 12.26f),
            // Puente alto del archivo: del rellano del taller (-2,75; 12,99) al patio del refugio (3,04; 13,51).
            // Se muestra cuando ya se reparó la mordaza: el jugador ha estado en el rellano.
            NuevoCamino(Taller, Refugio, Tipo.Pasarela, ArchiveExpedition.Tool, -2.75f, 12.99f, 3.04f, 13.51f),
            // Ramal del mosaico al lector: sube de 1,40 a 2,40 m y termina en el andén (2,82; -9,31).
            NuevoCamino(CalleMedia, Lector, Tipo.Escalera, ArchiveExpedition.Nara,
                  0.03f, -2.45f, 0.43f, -3.76f, 1.41f, -5.68f, 2.16f, -7.65f, 2.82f, -9.31f),
            // Grada del canal de la biblioteca: de la plaza del abasto (5,19; -14,47) al mismo andén (3,33; -8,84).
            NuevoCamino(Mercado, Lector, Tipo.Escalera, ArchiveExpedition.Nara, 5.19f, -14.47f, 4.30f, -11.20f, 3.33f, -8.84f),
        };

        public static IReadOnlyList<Sector> Sectores => sectores;
        public static IReadOnlyList<Camino> Caminos => caminos;

        /// <summary>La partida ya conoce el atajo: el cerrojo del mercado está abierto.</summary>
        public static bool AtajoReconocido => ArchiveExpedition.Has(ArchiveExpedition.ShortcutOpen);
        /// <summary>El atajo se cruzó en los dos sentidos (mercado → calle media y vuelta).</summary>
        public static bool AtajoComprobado => ArchiveExpedition.BothCrossings;

        public static Sector Buscar(string id)
        {
            for (int i = 0; i < sectores.Length; i++)
                if (sectores[i].Id == id)
                    return sectores[i];
            return null;
        }
    }
}
