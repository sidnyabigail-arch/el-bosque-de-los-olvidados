using System.Collections.Generic;
using ElBosque.UI;
using UnityEngine;
using UnityEngine.UIElements;

namespace ElBosque.Regions.Archive
{
    /// <summary>
    /// Croquis de cartógrafa del mercado del Subbosque (C11.01): tinta crema y miel sobre papel oscuro, dibujado con
    /// <see cref="Painter2D"/>, rótulos y una viñeta opcional del puesto de frutos. Solo pinta lo que
    /// <see cref="SubbosquePlano"/> da por visible, de modo que un sector o un trayecto que la partida aún no conoce no
    /// deja ni su rótulo ni su línea.
    /// <para>
    /// Nada depende del color: cada sector tiene un símbolo de forma propia y su rótulo; cada tipo de camino, un trazo
    /// propio (calle continua y gruesa, escalera con travesaños, pasarela de doble línea, atajo discontinuo con flechas
    /// en ambos extremos). Las medidas están en píxeles del panel con su escala de referencia 1920×1080: símbolos de
    /// 44 px, rótulos de 24 px y leyenda de 22 px.
    /// </para>
    /// </summary>
    public sealed class SubbosquePlanoDibujo : VisualElement
    {
        // ---------- paleta (HUD.uss / PauseMenuView) ----------
        static readonly Color Papel = new Color(0.125f, 0.105f, 0.125f, 1f);
        static readonly Color Crema = new Color(0.953f, 0.918f, 0.843f, 1f);   // #F3EAD7
        static readonly Color Miel = new Color(0.949f, 0.722f, 0.294f, 1f);    // #F2B84B
        static readonly Color MielOscura = new Color(0.227f, 0.165f, 0.063f, 1f); // #3A2A10
        static readonly Color Apagado = new Color(0.663f, 0.624f, 0.565f, 1f); // #A99F90

        // ---------- medidas (px de referencia) ----------
        const float Semi = 22f;            // medio lado del símbolo: 44 px
        const float Halo = 28f;            // disco de papel bajo el símbolo, corta los caminos
        const float HaloAqui = 38f;
        const float TamRotulo = 24f;
        const float TamLeyenda = 22f;
        const float AnchoRotulo = 280f;
        const float AnchoLado = 190f;

        sealed class SectorVista
        {
            public SubbosquePlano.Sector Sector;
            public bool Aqui, Mercado;
        }

        sealed class CaminoVista
        {
            public SubbosquePlano.Camino Camino;
            public SubbosquePlano.Sector A, B;
            public int Semilla;
        }

        readonly List<SectorVista> sectores = new List<SectorVista>();
        readonly List<CaminoVista> caminos = new List<CaminoVista>();
        bool comprobado;
        Vector2 minimo, maximo;
        void Incluir(Vector2 pos)
        {
            minimo = Vector2.Min(minimo, pos);
            maximo = Vector2.Max(maximo, pos);
        }
        Vector2 tamanoPrevio = new Vector2(-1f, -1f);

        readonly string ubicacion;
        readonly Texture2D vinetaMercado = Resources.Load<Texture2D>("PlanoMercadoVineta");

        public SubbosquePlanoDibujo(string ubicacion = SubbosquePlano.Pozo)
        {
            this.ubicacion = ubicacion;
            name = "subbosque-plano-dibujo";
            pickingMode = PickingMode.Ignore;
            style.flexGrow = 1f;
            style.minHeight = 380f;
            generateVisualContent += Pintar;
            RegisterCallback<GeometryChangedEvent>(AlCambiarGeometria);
            Refrescar();
        }

        /// <summary>Vuelve a leer qué sectores y trayectos son visibles y redibuja.</summary>
        public void Refrescar()
        {
            minimo = Vector2.positiveInfinity;
            maximo = Vector2.negativeInfinity;
            sectores.Clear();
            caminos.Clear();
            comprobado = SubbosquePlano.AtajoComprobado;
            var todos = SubbosquePlano.Sectores;
            for (int i = 0; todos != null && i < todos.Count; i++)
            {
                var s = todos[i];
                if (s == null || !s.Visible) continue;
                Incluir(s.Posicion);
                sectores.Add(new SectorVista { Sector = s, Aqui = s.Id == ubicacion, Mercado = s.Id == SubbosquePlano.Mercado });
            }
            var vias = SubbosquePlano.Caminos;
            for (int i = 0; vias != null && i < vias.Count; i++)
            {
                var c = vias[i];
                if (c == null || !c.Visible) continue;
                // Un trayecto solo se dibuja si sus dos extremos también son visibles: nada de líneas hacia lo oculto.
                var a = Visible(c.Desde);
                var b = Visible(c.Hasta);
                if (a == null || b == null) continue;
                int semilla = i * 31;
                foreach (char ch in c.Desde + c.Hasta) semilla += ch;
                if (c.Codos != null) foreach (var codo in c.Codos) Incluir(codo);
                caminos.Add(new CaminoVista { Camino = c, A = a, B = b, Semilla = semilla });
            }
            Reconstruir();
        }

        static SubbosquePlano.Sector Visible(string id)
        {
            var s = SubbosquePlano.Buscar(id);
            return s != null && s.Visible ? s : null;
        }

        void AlCambiarGeometria(GeometryChangedEvent evento)
        {
            var r = contentRect;
            if (Mathf.Abs(r.width - tamanoPrevio.x) < 0.5f && Mathf.Abs(r.height - tamanoPrevio.y) < 0.5f) return;
            Reconstruir();
        }

        // ---------- composición ----------

        Vector2 Punto(Vector2 pos, Rect r)
        {
            // Primer descenso: encuadra la única calle conocida y proyecta sus dos extremos y su codo
            // con los mismos metros por píxel. Al aparecer más caminos se recupera el mapa regional.
            if (sectores.Count == 2 && caminos.Count == 1 && caminos[0].Camino.Tipo == SubbosquePlano.Tipo.Calle)
            {
                var camino = caminos[0];
                var medio = (camino.A.Posicion + camino.B.Posicion) * .5f;
                var metros = new Vector2(SubbosquePlano.AnchoMetros, SubbosquePlano.AltoMetros);
                var tramo = Vector2.Scale(camino.B.Posicion - camino.A.Posicion, metros);
                float margenTexto = Mathf.Min(AnchoLado, r.width * .32f);
                float anchoLocal = Mathf.Max(1, r.width - margenTexto - 2 * (HaloAqui + 14f));
                float altoLocal = Mathf.Max(1, r.height - 2 * HaloAqui - TamRotulo * 2f - 26f);
                float escala = Mathf.Min(85f, anchoLocal / Mathf.Max(.01f, Mathf.Abs(tramo.x)),
                                              altoLocal / Mathf.Max(.01f, Mathf.Abs(tramo.y)));
                var centro = r.center + new Vector2(margenTexto * .38f, -TamRotulo * .5f);
                var desplazamiento = Vector2.Scale(pos - medio, metros);
                return centro + new Vector2(desplazamiento.x, -desplazamiento.y) * escala;
            }
            // Con más hitos, encuadra la extensión descubierta, incluidos los recodos de los
            // caminos. Los nombres quedan en las bandas laterales y las distancias conservan su razón.
            var medida = new Vector2(SubbosquePlano.AnchoMetros, SubbosquePlano.AltoMetros);
            var extension = Vector2.Scale(maximo - minimo, medida);
            float bordeSuperior = Mathf.Min(52f, r.height * .15f);
            float bordeInferior = Mathf.Min(88f, r.height * .22f);
            float altoUtil = Mathf.Max(1f, r.height - bordeSuperior - bordeInferior);
            float pxPorMetro = Mathf.Min(r.width * .48f / Mathf.Max(1f, extension.x),
                                         altoUtil / Mathf.Max(1f, extension.y));
            var centroUtil = new Vector2(r.center.x, r.yMin + bordeSuperior + altoUtil * .5f);
            var delta = Vector2.Scale(pos - (minimo + maximo) * .5f, medida);
            return centroUtil + new Vector2(delta.x, -delta.y) * pxPorMetro;
        }

        float EscalaSimbolo(SectorVista sector, Rect area)
        {
            if (sectores.Count <= 2) return 1f;
            var centro = Punto(sector.Sector.Posicion, area);
            float escala = 1f;
            foreach (var vecino in sectores)
            {
                if (vecino == sector) continue;
                float distancia = Vector2.Distance(centro, Punto(vecino.Sector.Posicion, area));
                float radios = (sector.Aqui ? HaloAqui : Halo) + (vecino.Aqui ? HaloAqui : Halo);
                escala = Mathf.Min(escala, (distancia - 6f) / radios);
            }
            return Mathf.Clamp(escala, .48f, 1f);
        }

        // La casa, el archivo y las calles están muy cerca en el terreno. Sus llamadas
        // conservan la coordenada del símbolo y separan los nombres por fuera del trazado.
        static bool Llamada(string id, Rect r, out Vector2 extremo, out bool izquierda)
        {
            izquierda = id == SubbosquePlano.CasaFoto || id == SubbosquePlano.CalleOeste || id == SubbosquePlano.Archivo;
            float nivel = id switch
            {
                SubbosquePlano.Taller => .14f, SubbosquePlano.Archivo => .19f,
                SubbosquePlano.Refugio => .31f, SubbosquePlano.CasaFoto => .36f,
                SubbosquePlano.CalleMedia => .48f, SubbosquePlano.CalleOeste => .53f,
                SubbosquePlano.Lector => .66f, _ => -1f
            };
            extremo = new Vector2(r.xMin + r.width * (izquierda ? .31f : .69f), r.yMin + nivel*r.height);
            return nivel >= 0;
        }

        void AgregarVineta(Rect area)
        {
            if (vinetaMercado == null || Visible(SubbosquePlano.Mercado) == null) return;

            // Reserva una franja a la izquierda incluso si cambia la proyección o el sector de consulta.
            float limite = area.center.x;
            foreach (var vista in sectores)
            {
                float x = Punto(vista.Sector.Posicion, area).x;
                float reserva = AnchoRotulo * .5f;
                if (vista.Mercado || vista.Aqui) reserva = HaloAqui + 8f + AnchoLado;
                limite = Mathf.Min(limite, x - reserva);
                if (Llamada(vista.Sector.Id, area, out var extremo, out bool izquierda) && izquierda)
                    limite = Mathf.Min(limite, extremo.x - AnchoLado);
            }
            foreach (var via in caminos)
                if (via.Camino.Codos != null)
                    foreach (var codo in via.Camino.Codos)
                        limite = Mathf.Min(limite, Punto(codo, area).x - 18f);

            const float margen = 32f;
            float franja = limite - area.xMin - margen * 2f;
            float ancho = Mathf.Min(360f, Mathf.Min(franja, (area.height - margen * 2f) * 1.5f));
            if (ancho < 156f) return;

            var imagen = new Image { name = "vineta-mercado", image = vinetaMercado,
                scaleMode = ScaleMode.ScaleToFit, pickingMode = PickingMode.Ignore };
            imagen.style.position = Position.Absolute;
            imagen.style.left = area.xMin + margen + (franja - ancho) * .5f;
            imagen.style.top = area.center.y - ancho / 3f;
            imagen.style.width = ancho;
            imagen.style.height = ancho * (2f / 3f);
            imagen.style.opacity = .68f;
            Add(imagen);
        }

        void Reconstruir()
        {
            Clear();
            var r = contentRect;
            tamanoPrevio = new Vector2(r.width, r.height);
            if (r.width <= 1f || r.height <= 1f) { MarkDirtyRepaint(); return; }

            var assets = PauseMenuAssets.Load();
            Font fuenteTexto = assets != null ? assets.textFont : null;
            Font fuenteClave = assets != null ? assets.keyFont : null;

            AgregarVineta(r);

            // Rosa del norte: una sola flecha y una N.
            var norte = Rotulo(r.xMax - 52f, r.yMin + 82f, 60f);
            norte.Add(Texto("N", fuenteClave, TamRotulo, Apagado));
            Add(norte);

            foreach (var v in sectores)
            {
                Vector2 c = Punto(v.Sector.Posicion, r);
                float halo = (v.Aqui ? HaloAqui : Halo) * EscalaSimbolo(v, r);
                if (Llamada(v.Sector.Id, r, out var extremo, out bool izquierda))
                {
                    var nombre = Rotulo(extremo.x + (izquierda ? -1 : 1) * AnchoLado * .5f, extremo.y-17f, AnchoLado);
                    nombre.style.alignItems = izquierda ? Align.FlexEnd : Align.FlexStart;
                    nombre.Add(Texto(v.Sector.Nombre, fuenteTexto, TamRotulo, Crema));
                    Add(nombre);
                    continue;
                }
                if (v.Mercado)
                {
                    // El rótulo del mercado va a su izquierda: debajo caería sobre el pozo, que está muy cerca.
                    var lado = Rotulo(c.x - halo - 8f - AnchoLado * 0.5f, c.y - (v.Aqui ? 38f : 14f), AnchoLado);
                    lado.style.alignItems = Align.FlexEnd;
                    lado.Add(Texto(v.Sector.Nombre, fuenteTexto, TamRotulo, Crema));
                    if (v.Aqui) lado.Add(Texto("Estás aquí", fuenteClave, TamRotulo, Miel));
                    Add(lado);
                    continue;
                }
                var caja = Rotulo(c.x, c.y + halo + 4f, AnchoRotulo);
                caja.Add(Texto(v.Sector.Nombre, fuenteTexto, TamRotulo, v.Aqui ? Miel : Crema));
                Add(caja);

                if (v.Aqui)
                {
                    // «Estás aquí»: la placa de regreso está en el desembarco del pozo. Va a su izquierda, pegado al aro.
                    var aqui = Rotulo(c.x - halo - 8f - AnchoLado * 0.5f, c.y - 14f, AnchoLado);
                    aqui.style.alignItems = Align.FlexEnd;
                    aqui.Add(Texto("Estás aquí", fuenteClave, TamRotulo, Miel));
                    Add(aqui);
                }
            }
            MarkDirtyRepaint();
        }

        /// <summary>Contenedor absoluto de ancho fijo y contenido centrado (cada rótulo se ajusta a su texto).</summary>
        static VisualElement Rotulo(float centroX, float arriba, float ancho)
        {
            var caja = new VisualElement { pickingMode = PickingMode.Ignore };
            caja.style.position = Position.Absolute;
            caja.style.left = centroX - ancho * 0.5f;
            caja.style.top = arriba;
            caja.style.width = ancho;
            caja.style.flexDirection = FlexDirection.Column;
            caja.style.alignItems = Align.Center;
            return caja;
        }

        static Label Texto(string texto, Font fuente, float tam, Color color)
        {
            var l = new Label(texto) { pickingMode = PickingMode.Ignore };
            l.style.fontSize = tam;
            l.style.color = color;
            l.style.unityTextAlign = TextAnchor.UpperCenter;
            l.style.whiteSpace = WhiteSpace.Normal;
            l.style.marginLeft = 0f; l.style.marginRight = 0f; l.style.marginTop = 0f; l.style.marginBottom = 0f;
            l.style.paddingLeft = 8f; l.style.paddingRight = 8f; l.style.paddingTop = 0f; l.style.paddingBottom = 0f;
            // Un velo de papel detrás del texto evita que un camino lo atraviese.
            l.style.backgroundColor = new Color(Papel.r, Papel.g, Papel.b, 0.88f);
            l.style.borderTopLeftRadius = 6f; l.style.borderTopRightRadius = 6f;
            l.style.borderBottomLeftRadius = 6f; l.style.borderBottomRightRadius = 6f;
            if (fuente != null) l.style.unityFontDefinition = FontDefinition.FromFont(fuente);
            return l;
        }

        // ---------- pintura ----------

        void Pintar(MeshGenerationContext contexto)
        {
            var r = contentRect;
            if (r.width <= 1f || r.height <= 1f) return;
            var p = contexto.painter2D;
            p.lineJoin = LineJoin.Round;
            p.lineCap = LineCap.Round;

            Lamina(p, r);
            Flecha(p, new Vector2(r.xMax - 52f, r.yMin + 74f), new Vector2(0f, -1f), Apagado, 1.1f, 20f);

            foreach (var cv in caminos) Via(p, cv, r);
            foreach (var sv in sectores)
            {
                if (!Llamada(sv.Sector.Id, r, out var extremo, out _)) continue;
                var centro = Punto(sv.Sector.Posicion, r);
                p.strokeColor = Apagado; p.lineWidth = 1.5f;
                p.BeginPath(); p.MoveTo(centro); p.LineTo(extremo); p.Stroke();
            }
            foreach (var sv in sectores)
            {
                Vector2 c = Punto(sv.Sector.Posicion, r);
                float escala = EscalaSimbolo(sv, r);
                if (sv.Aqui)
                {
                    Disco(p, c, HaloAqui * escala, Papel);
                    p.strokeColor = Miel; p.lineWidth = 3f;
                    Circulo(p, c, 33f * escala);
                    p.Stroke();
                }
                else Disco(p, c, Halo * escala, Papel);
                DibujarSimbolo(p, sv.Sector.Simbolo, c, escala, sv.Aqui);
            }
        }

        static void Lamina(Painter2D p, Rect r)
        {
            // Marco de plano a pulso: línea gruesa y otra fina por dentro.
            var exterior = new List<Vector2>(Rectangulo(r, 10f));
            p.strokeColor = new Color(Apagado.r, Apagado.g, Apagado.b, 0.55f); p.lineWidth = 2.5f;
            Trazo(p, Ondular(exterior, 11, 1.2f, 40f));
            var interior = new List<Vector2>(Rectangulo(r, 18f));
            p.strokeColor = new Color(Apagado.r, Apagado.g, Apagado.b, 0.28f); p.lineWidth = 1.5f;
            Trazo(p, Ondular(interior, 23, 1.0f, 40f));
        }

        static Vector2[] Rectangulo(Rect r, float margen)
        {
            var a = new Vector2(r.xMin + margen, r.yMin + margen);
            var b = new Vector2(r.xMax - margen, r.yMin + margen);
            var c = new Vector2(r.xMax - margen, r.yMax - margen);
            var d = new Vector2(r.xMin + margen, r.yMax - margen);
            return new[] { a, b, c, d, a };
        }

        // ---------- caminos ----------

        void Via(Painter2D p, CaminoVista cv, Rect r)
        {
            var bruta = new List<Vector2> { Punto(cv.A.Posicion, r) };
            var codos = cv.Camino.Codos;
            if (codos != null) foreach (var k in codos) bruta.Add(Punto(k, r));
            bruta.Add(Punto(cv.B.Posicion, r));

            switch (cv.Camino.Tipo)
            {
                case SubbosquePlano.Tipo.Calle:
                    // Línea continua y gruesa.
                    p.strokeColor = Crema; p.lineWidth = 7f;
                    Trazo(p, Ondular(bruta, cv.Semilla, 1.5f, 34f));
                    break;

                case SubbosquePlano.Tipo.Escalera:
                {
                    // Línea media con travesaños cada 16 px.
                    var linea = Ondular(bruta, cv.Semilla, 1.2f, 34f);
                    p.strokeColor = Crema; p.lineWidth = 3f;
                    Trazo(p, linea);
                    p.lineWidth = 2.5f;
                    float largo = Largo(linea);
                    for (float s = Halo + 6f; s < largo - Halo - 4f; s += 16f)
                    {
                        En(linea, s, out Vector2 q, out Vector2 d);
                        Vector2 n = Perp(d) * 10f;
                        p.BeginPath(); p.MoveTo(q - n); p.LineTo(q + n); p.Stroke();
                    }
                    break;
                }

                case SubbosquePlano.Tipo.Pasarela:
                    // Doble línea fina, sin travesaños.
                    p.strokeColor = Crema; p.lineWidth = 2.2f;
                    Trazo(p, Ondular(Desplazar(bruta, 5f), cv.Semilla, 0.9f, 34f));
                    Trazo(p, Ondular(Desplazar(bruta, -5f), cv.Semilla + 7, 0.9f, 34f));
                    break;

                default:
                {
                    // Atajo: miel, discontinuo y con una flecha cerca de cada extremo mirando hacia ese extremo.
                    var linea = Ondular(bruta, cv.Semilla, 1.3f, 34f);
                    p.strokeColor = Miel; p.lineWidth = 4f;
                    Discontinuo(p, linea, 14f, 10f);
                    float largo = Largo(linea);
                    float desde = Mathf.Min(HaloAqui + 18f, largo * 0.28f);
                    p.fillColor = Miel;
                    En(linea, desde, out Vector2 q1, out Vector2 d1);
                    Flecha(p, q1, -d1, Miel, 1f, 14f);
                    En(linea, largo - desde, out Vector2 q2, out Vector2 d2);
                    Flecha(p, q2, d2, Miel, 1f, 14f);
                    if (comprobado) Tic(p, bruta);
                    break;
                }
            }
        }

        /// <summary>Marca de «comprobado»: una ✓ dibujada dentro de un círculo, a un lado del atajo.</summary>
        static void Tic(Painter2D p, List<Vector2> bruta)
        {
            En(bruta, Largo(bruta) * 0.5f, out Vector2 q, out Vector2 d);
            Vector2 n = Perp(d);
            if (n.y > 0.01f || (Mathf.Abs(n.y) <= 0.01f && n.x < 0f)) n = -n; // hacia arriba en pantalla
            Vector2 c = q + n * 30f;
            Disco(p, c, 16f, Papel);
            p.strokeColor = Miel; p.lineWidth = 2.5f;
            Circulo(p, c, 16f); p.Stroke();
            p.lineWidth = 3.5f;
            p.BeginPath();
            p.MoveTo(c + new Vector2(-7f, 0f)); p.LineTo(c + new Vector2(-2f, 6f)); p.LineTo(c + new Vector2(8f, -6f));
            p.Stroke();
        }

        static void Flecha(Painter2D p, Vector2 pos, Vector2 dir, Color color, float escala, float largo)
        {
            if (dir.sqrMagnitude < 1e-6f) return;
            dir.Normalize();
            Vector2 n = Perp(dir);
            float l = largo * escala;
            p.fillColor = color;
            p.BeginPath();
            p.MoveTo(pos + dir * l * 0.6f);
            p.LineTo(pos - dir * l * 0.4f + n * l * 0.5f);
            p.LineTo(pos - dir * l * 0.4f - n * l * 0.5f);
            p.ClosePath();
            p.Fill();
        }

        // ---------- símbolos ----------

        /// <summary>
        /// Símbolo de un sector centrado en <paramref name="c"/>; <paramref name="e"/> = 1 mide 44 px.
        /// <paramref name="destacado"/> solo cambia el pozo (el regreso: miel con el fondo del pozo relleno).
        /// </summary>
        static void DibujarSimbolo(Painter2D p, SubbosquePlano.Simbolo simbolo, Vector2 c, float e, bool destacado)
        {
            Color tinta = destacado ? Miel : Crema;
            p.strokeColor = tinta;
            p.fillColor = MielOscura;
            p.lineWidth = 3f * Mathf.Max(0.8f, e);
            switch (simbolo)
            {
                case SubbosquePlano.Simbolo.Pozo:
                    if (destacado) { Disco(p, c, 19f * e, MielOscura); p.strokeColor = tinta; }
                    Circulo(p, c, 19f * e); p.Stroke();
                    Circulo(p, c, 9f * e); p.Stroke();
                    break;

                case SubbosquePlano.Simbolo.Mercado:
                    // Farol: rombo con su asa y la llama dentro.
                    Poligono(p, c, e, true, 0, -21, 17, 0, 0, 21, -17, 0);
                    Linea(p, c, e, 0, -21, 0, -26);
                    Disco(p, c, 5f * e, Miel);
                    break;

                case SubbosquePlano.Simbolo.Calle:
                    // Rectángulo bajo y ancho con la raya del centro.
                    Poligono(p, c, e, true, -22, -9, 22, -9, 22, 9, -22, 9);
                    Linea(p, c, e, -13, 0, -4, 0);
                    Linea(p, c, e, 4, 0, 13, 0);
                    break;

                case SubbosquePlano.Simbolo.Refugio:
                    // Casa con tejado y puerta.
                    Poligono(p, c, e, false, -15, -1, -15, 18, 15, 18, 15, -1);
                    Poligono(p, c, e, false, -22, 0, 0, -20, 22, 0);
                    Poligono(p, c, e, false, -4, 18, -4, 8, 4, 8, 4, 18);
                    break;

                case SubbosquePlano.Simbolo.Casa:
                    // Marco de fotografía: doble recuadro, clavo y un destello.
                    Poligono(p, c, e, true, -18, -15, 18, -15, 18, 17, -18, 17);
                    Poligono(p, c, e, true, -11, -8, 11, -8, 11, 10, -11, 10);
                    Linea(p, c, e, 0, -15, 0, -21);
                    Linea(p, c, e, 3, -4, 7, -1);
                    break;

                case SubbosquePlano.Simbolo.Taller:
                    // Campana: bóveda, borde acampanado, asa y badajo.
                    p.BeginPath();
                    p.MoveTo(c + new Vector2(-16f, 12f) * e);
                    p.BezierCurveTo(c + new Vector2(-16f, 0f) * e, c + new Vector2(-11f, -16f) * e, c + new Vector2(0f, -16f) * e);
                    p.BezierCurveTo(c + new Vector2(11f, -16f) * e, c + new Vector2(16f, 0f) * e, c + new Vector2(16f, 12f) * e);
                    p.LineTo(c + new Vector2(21f, 16f) * e);
                    p.LineTo(c + new Vector2(-21f, 16f) * e);
                    p.ClosePath();
                    p.Stroke();
                    Circulo(p, c + new Vector2(0f, -19f) * e, 3f * e); p.Stroke();
                    Disco(p, c + new Vector2(0f, 21f) * e, 3.5f * e, tinta);
                    break;

                case SubbosquePlano.Simbolo.Lector:
                    // Libro abierto sobre su atril.
                    Poligono(p, c, e, true, -22, -12, -1, -7, -1, 13, -22, 8);
                    Poligono(p, c, e, true, 22, -12, 1, -7, 1, 13, 22, 8);
                    Linea(p, c, e, -17, -4, -7, -1);
                    Linea(p, c, e, -17, 2, -7, 5);
                    Linea(p, c, e, 17, -4, 7, -1);
                    Linea(p, c, e, 17, 2, 7, 5);
                    Linea(p, c, e, 0, 13, 0, 20);
                    Linea(p, c, e, -9, 20, 9, 20);
                    break;

                case SubbosquePlano.Simbolo.Umbral:
                    // Arco de piedra con su hueco y el suelo.
                    Arco(p, c, e, 15f, 20f);
                    Arco(p, c, e, 8f, 20f);
                    Linea(p, c, e, -22, 20, 22, 20);
                    break;
            }
        }

        static void Arco(Painter2D p, Vector2 c, float e, float radio, float suelo)
        {
            Vector2 centro = c + new Vector2(0f, -2f) * e;
            p.BeginPath();
            p.MoveTo(c + new Vector2(-radio, suelo) * e);
            p.LineTo(centro + new Vector2(-radio, 0f) * e);
            p.Arc(centro, radio * e, 180f, 360f);
            p.LineTo(c + new Vector2(radio, suelo) * e);
            p.Stroke();
        }

        /// <summary>Polígono (o poligonal abierta) con los vértices en unidades de símbolo; lo traza con el color vigente.</summary>
        static void Poligono(Painter2D p, Vector2 c, float e, bool cerrado, params float[] xy)
        {
            p.BeginPath();
            for (int i = 0; i + 1 < xy.Length; i += 2)
            {
                Vector2 q = c + new Vector2(xy[i], xy[i + 1]) * e;
                if (i == 0) p.MoveTo(q); else p.LineTo(q);
            }
            if (cerrado) p.ClosePath();
            p.Stroke();
        }

        static void Linea(Painter2D p, Vector2 c, float e, float x0, float y0, float x1, float y1)
        {
            p.BeginPath();
            p.MoveTo(c + new Vector2(x0, y0) * e);
            p.LineTo(c + new Vector2(x1, y1) * e);
            p.Stroke();
        }

        static void Circulo(Painter2D p, Vector2 c, float radio)
        {
            p.BeginPath();
            p.Arc(c, radio, 0f, 360f);
            p.ClosePath();
        }

        static void Disco(Painter2D p, Vector2 c, float radio, Color relleno)
        {
            p.fillColor = relleno;
            Circulo(p, c, radio);
            p.Fill();
        }

        // ---------- geometría de polilíneas ----------

        static Vector2 Perp(Vector2 d) => new Vector2(-d.y, d.x);

        static void Trazo(Painter2D p, IList<Vector2> pts)
        {
            if (pts.Count < 2) return;
            p.BeginPath();
            p.MoveTo(pts[0]);
            for (int i = 1; i < pts.Count; i++) p.LineTo(pts[i]);
            p.Stroke();
        }

        static float Largo(IList<Vector2> pts)
        {
            float l = 0f;
            for (int i = 1; i < pts.Count; i++) l += (pts[i] - pts[i - 1]).magnitude;
            return l;
        }

        /// <summary>Punto y dirección unitaria a <paramref name="s"/> px del inicio.</summary>
        static void En(IList<Vector2> pts, float s, out Vector2 pos, out Vector2 dir)
        {
            pos = pts[0]; dir = Vector2.right;
            for (int i = 1; i < pts.Count; i++)
            {
                Vector2 d = pts[i] - pts[i - 1];
                float l = d.magnitude;
                if (l < 1e-4f) continue;
                dir = d / l;
                if (s <= l || i == pts.Count - 1) { pos = pts[i - 1] + dir * Mathf.Min(s, l); return; }
                s -= l;
            }
        }

        static void Discontinuo(Painter2D p, IList<Vector2> pts, float raya, float hueco)
        {
            float largo = Largo(pts);
            for (float s = 0f; s < largo; s += raya + hueco)
            {
                float fin = Mathf.Min(s + raya, largo);
                p.BeginPath();
                En(pts, s, out Vector2 a, out _);
                p.MoveTo(a);
                // Sigue los codos que caen dentro de la raya.
                float acum = 0f;
                for (int i = 1; i < pts.Count; i++)
                {
                    float l = (pts[i] - pts[i - 1]).magnitude;
                    acum += l;
                    if (acum > s + 0.01f && acum < fin - 0.01f) p.LineTo(pts[i]);
                }
                En(pts, fin, out Vector2 b, out _);
                p.LineTo(b);
                p.Stroke();
            }
        }

        /// <summary>Paralela a distancia <paramref name="d"/> (con inglete en los codos).</summary>
        static List<Vector2> Desplazar(IList<Vector2> pts, float d)
        {
            var res = new List<Vector2>(pts.Count);
            for (int i = 0; i < pts.Count; i++)
            {
                Vector2 n0 = i > 0 ? Perp((pts[i] - pts[i - 1]).normalized) : Vector2.zero;
                Vector2 n1 = i < pts.Count - 1 ? Perp((pts[i + 1] - pts[i]).normalized) : Vector2.zero;
                Vector2 n = n0 + n1;
                if (n.sqrMagnitude < 1e-6f) { res.Add(pts[i]); continue; }
                n.Normalize();
                float k = 1f / Mathf.Max(0.5f, Vector2.Dot(n, i > 0 ? n0 : n1));
                res.Add(pts[i] + n * d * k);
            }
            return res;
        }

        /// <summary>
        /// Pulso de cartógrafa: parte cada tramo cada ~<paramref name="paso"/> px y desvía los puntos interiores hasta
        /// <paramref name="amp"/> px. Es determinista (misma semilla, mismo trazo), sin Random.
        /// </summary>
        static List<Vector2> Ondular(IList<Vector2> pts, int semilla, float amp, float paso)
        {
            var res = new List<Vector2>();
            for (int i = 1; i < pts.Count; i++)
            {
                Vector2 a = pts[i - 1], b = pts[i];
                Vector2 d = b - a;
                float l = d.magnitude;
                if (l < 1e-4f) continue;
                Vector2 n = Perp(d / l);
                int partes = Mathf.Max(1, Mathf.CeilToInt(l / paso));
                for (int k = 0; k < partes; k++)
                {
                    float t = k / (float)partes;
                    Vector2 q = a + d * t;
                    if (k > 0) q += n * (Ruido(semilla, i * 64 + k) * amp);
                    res.Add(q);
                }
            }
            if (pts.Count > 0) res.Add(pts[pts.Count - 1]);
            return res;
        }

        static float Ruido(int a, int b)
        {
            float v = Mathf.Sin(a * 12.9898f + b * 78.233f) * 43758.5453f;
            return (v - Mathf.Floor(v)) * 2f - 1f;
        }

        // ---------- leyenda ----------

        /// <summary>
        /// Leyenda compacta: un mini-símbolo con su texto por cada tipo de sector y de trazo que el plano muestra ahora.
        /// No lista lo que aún está oculto.
        /// </summary>
        public static VisualElement Leyenda(string ubicacion = SubbosquePlano.Pozo)
        {
            var assets = PauseMenuAssets.Load();
            Font fuente = assets != null ? (assets.noteFont != null ? assets.noteFont : assets.textFont) : null;

            var fila = new VisualElement { name = "subbosque-plano-leyenda", pickingMode = PickingMode.Ignore };
            fila.style.flexDirection = FlexDirection.Row;
            fila.style.flexWrap = Wrap.Wrap;
            fila.style.justifyContent = Justify.Center;
            fila.style.alignItems = Align.Center;

            var simbolos = new bool[8];
            var tipos = new bool[4];
            bool aqui = false, hayAtajo = false;
            var sectores = SubbosquePlano.Sectores;
            for (int i = 0; sectores != null && i < sectores.Count; i++)
            {
                var s = sectores[i];
                if (s == null || !s.Visible) continue;
                simbolos[(int)s.Simbolo] = true;
                if (s.Id == ubicacion) aqui = true;
            }
            var vias = SubbosquePlano.Caminos;
            for (int i = 0; vias != null && i < vias.Count; i++)
            {
                var c = vias[i];
                if (c == null || !c.Visible || Visible(c.Desde) == null || Visible(c.Hasta) == null) continue;
                tipos[(int)c.Tipo] = true;
                if (c.Tipo == SubbosquePlano.Tipo.Atajo) hayAtajo = true;
            }

            for (int i = 0; i < simbolos.Length; i++)
            {
                if (!simbolos[i]) continue;
                var simbolo = (SubbosquePlano.Simbolo)i;
                fila.Add(Entrada(Muestra(44f, p => DibujarSimbolo(p, simbolo, new Vector2(22f, 20f), 0.85f, simbolo == SubbosquePlano.Simbolo.Pozo)),
                                 TextoSimbolo(simbolo), fuente));
            }
            if (aqui)
                fila.Add(Entrada(Muestra(44f, p => { p.strokeColor = Miel; p.lineWidth = 3f; Circulo(p, new Vector2(22f, 20f), 15f); p.Stroke(); Disco(p, new Vector2(22f, 20f), 4f, Miel); }),
                                 "Estás aquí", fuente));
            for (int i = 0; i < tipos.Length; i++)
            {
                if (!tipos[i]) continue;
                var tipo = (SubbosquePlano.Tipo)i;
                fila.Add(Entrada(Muestra(84f, p => MuestraTrazo(p, tipo)), TextoTipo(tipo), fuente));
            }
            if (hayAtajo && SubbosquePlano.AtajoComprobado)
                fila.Add(Entrada(Muestra(44f, p =>
                {
                    Vector2 c = new Vector2(22f, 20f);
                    p.strokeColor = Miel; p.lineWidth = 2.5f; Circulo(p, c, 15f); p.Stroke();
                    p.lineWidth = 3.5f; p.BeginPath();
                    p.MoveTo(c + new Vector2(-7f, 0f)); p.LineTo(c + new Vector2(-2f, 6f)); p.LineTo(c + new Vector2(8f, -6f));
                    p.Stroke();
                }), "Atajo comprobado", fuente));
            return fila;
        }

        static string TextoSimbolo(SubbosquePlano.Simbolo s)
        {
            switch (s)
            {
                case SubbosquePlano.Simbolo.Pozo: return "Pozo, regreso";
                case SubbosquePlano.Simbolo.Mercado: return "Mercado";
                case SubbosquePlano.Simbolo.Calle: return "Tramo de calle";
                case SubbosquePlano.Simbolo.Refugio: return "Refugio";
                case SubbosquePlano.Simbolo.Casa: return "Casa de la foto";
                case SubbosquePlano.Simbolo.Taller: return "Taller";
                case SubbosquePlano.Simbolo.Lector: return "Lector";
                default: return "Umbral";
            }
        }

        static string TextoTipo(SubbosquePlano.Tipo t)
        {
            switch (t)
            {
                case SubbosquePlano.Tipo.Calle: return "Calle";
                case SubbosquePlano.Tipo.Escalera: return "Escalera";
                case SubbosquePlano.Tipo.Pasarela: return "Pasarela";
                default: return "Atajo";
            }
        }

        /// <summary>Trazo de muestra de 84×40: el mismo estilo que usa el plano para cada tipo.</summary>
        static void MuestraTrazo(Painter2D p, SubbosquePlano.Tipo tipo)
        {
            var linea = new List<Vector2> { new Vector2(6f, 20f), new Vector2(78f, 20f) };
            switch (tipo)
            {
                case SubbosquePlano.Tipo.Calle:
                    p.strokeColor = Crema; p.lineWidth = 7f; Trazo(p, linea);
                    break;
                case SubbosquePlano.Tipo.Escalera:
                    p.strokeColor = Crema; p.lineWidth = 3f; Trazo(p, linea);
                    p.lineWidth = 2.5f;
                    for (float x = 12f; x < 76f; x += 16f) { p.BeginPath(); p.MoveTo(new Vector2(x, 10f)); p.LineTo(new Vector2(x, 30f)); p.Stroke(); }
                    break;
                case SubbosquePlano.Tipo.Pasarela:
                    p.strokeColor = Crema; p.lineWidth = 2.2f;
                    Trazo(p, Desplazar(linea, 5f)); Trazo(p, Desplazar(linea, -5f));
                    break;
                default:
                    p.strokeColor = Miel; p.lineWidth = 4f;
                    Discontinuo(p, new List<Vector2> { new Vector2(14f, 20f), new Vector2(70f, 20f) }, 14f, 10f);
                    Flecha(p, new Vector2(8f, 20f), new Vector2(-1f, 0f), Miel, 1f, 14f);
                    Flecha(p, new Vector2(76f, 20f), new Vector2(1f, 0f), Miel, 1f, 14f);
                    break;
            }
        }

        static VisualElement Muestra(float ancho, System.Action<Painter2D> pintar)
        {
            var v = new VisualElement { pickingMode = PickingMode.Ignore };
            v.style.width = ancho; v.style.height = 40f;
            v.style.flexShrink = 0f;
            v.generateVisualContent += contexto =>
            {
                var p = contexto.painter2D;
                p.lineJoin = LineJoin.Round;
                p.lineCap = LineCap.Round;
                pintar(p);
            };
            return v;
        }

        static VisualElement Entrada(VisualElement muestra, string texto, Font fuente)
        {
            var e = new VisualElement { pickingMode = PickingMode.Ignore };
            e.style.flexDirection = FlexDirection.Row;
            e.style.flexShrink = 0;
            e.style.alignItems = Align.Center;
            e.style.marginLeft = 10f; e.style.marginRight = 10f; e.style.marginTop = 2f; e.style.marginBottom = 2f;
            var l = new Label(texto) { pickingMode = PickingMode.Ignore };
            l.style.fontSize = TamLeyenda;
            l.style.color = Crema;
            l.style.marginLeft = 6f;
            l.style.whiteSpace = WhiteSpace.NoWrap;
            if (fuente != null) l.style.unityFontDefinition = FontDefinition.FromFont(fuente);
            e.Add(muestra);
            e.Add(l);
            return e;
        }
    }
}
