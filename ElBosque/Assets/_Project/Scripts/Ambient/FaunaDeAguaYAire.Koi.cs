using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Rendering;
using static ElBosque.Ambient.VidaAmbiental;

namespace ElBosque.Ambient
{
    public sealed partial class FaunaDeAguaYAire
    {
        static readonly string[] LibreasKoi = {
            "KohakuPintado", "SankePintado", "OgonPintado", "ShusuiPintado",
            "UtsuriPintado", "AsagiPintado", "TanchoPintado"
        };

        static readonly string[] ClavesKoi = {
            "TroncoI", "TroncoD", "PedunculoI", "PedunculoD", "CaudalI", "CaudalD",
            "PectoralI", "PectoralD", "ArcoSalto"
        };

        // Centro, longitud libre y orientación de los pasos entre muelles, orillas y pilares.
        static readonly Vector4[] Remansos = {
            new Vector4(2.60f,-15.80f,1.65f,30), new Vector4(4,-8.8f,1.65f,105),
            new Vector4(-3.5f,-10.2f,1.65f,0), new Vector4(10.6f,-11.6f,1.65f,45),
            new Vector4(-7.7f,-6.2f,1.20f,45), new Vector4(3.9f,-3.1f,1.65f,120),
            new Vector4(-10,1.4f,1.65f,0), new Vector4(-7.3f,-2.3f,.85f,120)
        };
        // Tres adultos, siete medianos y seis juveniles. El vecino del primer pez es un juvenil.
        static readonly float[] Tallas = { 1.08f,.46f,.71f,.61f,.83f,.42f,.51f,.92f,
                                           .74f,.40f,1.19f,.55f,.78f,.47f,.66f,1.03f };
        static readonly int[] Variedades = { 0,2,3,6,4,1,5,2,1,3,6,0,2,4,5,1 };
        static readonly int EdadImpacto = Shader.PropertyToID("_Edad");
        const float DuracionOndas = 1.28f;

        void CrearKoi(Habitat[] habitats, GameObject adulto, Material[] pinturas)
        {
            float lamina = 0;
            foreach (Habitat h in habitats)
                if (h.especie == Especie.Pez) { lamina = h.centro.y + .11f; break; }
            var juvenil = Resources.Load<GameObject>(Carpeta + "KoiJuvenil");
            var mariposa = Resources.Load<GameObject>(Carpeta + "KoiMariposa");
            var agua = Resources.Load<Material>(Carpeta + "Chapoteo");
            if (agua) anillos = ConstruirEspuma();
            for (int id = 0; id < Tallas.Length; id++)
            {
                int grupo = id / 2;
                bool vecino = (id & 1) != 0;
                Vector4 sitio = Remansos[grupo];
                float angulo = sitio.w * Mathf.Deg2Rad;
                float talla = Tallas[id];
                var modelo = talla <= .55f && juvenil ? juvenil :
                    (id == 4 || id == 10 || id == 14) && mariposa ? mariposa : adulto;
                var pez = Modelo(modelo, pinturas[Variedades[id]], "Koi " + (id + 1));
                pez.centro = new Vector3(sitio.x, lamina, sitio.y);
                pez.largo = sitio.z * new Vector3(Mathf.Cos(angulo), 0, Mathf.Sin(angulo));
                float ancho = sitio.z > 1.3f ? .72f : sitio.z > 1f ? .62f : .45f;
                pez.corto = ancho * new Vector3(-Mathf.Sin(angulo), 0, Mathf.Cos(angulo));
                pez.temperamento = Mathf.Repeat(.17f + .618034f * id, 1f);
                pez.fase = grupo * 1.61f + (vecino ? 1.44f + .17f*(grupo%3) : 0f);
                pez.velocidad = (grupo % 3 == 2 ? -1f : 1f) * (.39f + .027f*(grupo%4));
                pez.carril = vecino ? .70f + .08f*(grupo%3) : .98f;
                pez.escala = talla;
                pez.cuerpo.localScale = Vector3.one * talla;
                pez.nivel = (vecino ? .52f : 0f) + .048f*(grupo%3);
                if (id % 4 != 0 || !anillos) continue;
                pez.primerSalto = 4.15f + grupo * 2.04f;
                pez.periodoSalto = 23.7f + grupo * 1.89f;
                pez.agua = new MaterialPropertyBlock();
                pez.salida = CrearEstela("Apertura del agua " + (id + 1), agua);
                pez.espuma = CrearEstela("Chapoteo " + (id + 1), agua);
            }
        }

        MeshRenderer CrearEstela(string nombre, Material material)
        {
            var aro = new GameObject(nombre);
            aro.transform.SetParent(transform, false);
            aro.AddComponent<MeshFilter>().sharedMesh = anillos;
            var r = aro.AddComponent<MeshRenderer>();
            r.sharedMaterial = material;
            r.shadowCastingMode = ShadowCastingMode.Off;
            r.receiveShadows = false;
            r.enabled = false;
            return r;
        }

        static float Suave(float a, float b, float x) => Mathf.SmoothStep(0f, 1f, Mathf.InverseLerp(a,b,x));

        static float DesdeSalto(Animal a, float t)
        {
            float primero = t - a.primerSalto;
            return primero < -.66f ? primero : Mathf.Repeat(primero + .66f, a.periodoSalto) - .66f;
        }

        // Cada pareja sigue la misma corriente. Las variaciones continuas de ancho y velocidad
        // dibujan pasadas largas y giros más cerrados sin invertir el sentido ni tocar la orilla.
        static Vector3 PosicionKoi(Animal a, float t, bool saltos)
        {
            float p = a.temperamento * 6.2831853f;
            float u = saltos ? DesdeSalto(a,t) : -10f;
            // Acelera durante el despegue y disipa el impulso en el resto de la vuelta.
            float impulso = Suave(-.65f,.63f,u) * (1f - Suave(.68f,5.2f,u));
            float corriente = .83f*a.centro.x + .28f*a.centro.z;
            float ang = a.fase + a.velocidad * (t + 1.12f*impulso + .64f*Mathf.Sin(.32f*t+corriente)
                + .78f*Mathf.Sin(.145f*t+1.1f*corriente) + .16f*Mathf.Sin(.69f*t+p));
            float s = Mathf.Sin(ang), c = Mathf.Cos(ang);
            float estrecho = .88f + .09f*Mathf.Sin(.21f*t+p);
            float largo = a.carril * (.91f + .05f*Mathf.Sin(ang*2f+.14f*t));
            float transversal = s*estrecho*(.85f + .11f*c) + .07f*Mathf.Sin(2f*ang+p);
            Vector3 pos = a.centro + a.largo*(c*largo) + a.corto*(a.carril*transversal);
            float h = .11f + .088f*a.escala + .062f*(1f+Mathf.Sin(.56f*ang+p))
                + .027f*Mathf.Sin(.47f*t+p);
            pos.y -= h;
            const float gravedad = 8.4f;
            float vuelo = .40f + .12f*a.escala;
            float v = gravedad*vuelo*.5f;
            if (u >= -.65f && u < 0f)
            {
                // Hermite enlaza profundidad y velocidad vertical con el instante de salida.
                float k = Mathf.InverseLerp(-.65f,0,u);
                pos.y = a.centro.y - h*(1f-k*k*(3f-2f*k)) + .65f*v*k*k*(k-1f);
            }
            else if (u >= 0f && u < vuelo)
                pos.y = a.centro.y + v*u - .5f*gravedad*u*u;
            else if (u >= vuelo && u < vuelo+.73f)
            {
                float k = Mathf.InverseLerp(vuelo,vuelo+.73f,u);
                pos.y = a.centro.y - h*k*k*(3f-2f*k) - .73f*v*k*(1f-k)*(1f-k);
            }
            return pos;
        }

        static void Nadar(Animal a, float t, bool reducido)
        {
            bool salta = a.espuma && !reducido;
            Vector3 p = PosicionKoi(a,t,salta);
            const float dt = .034f;
            Vector3 antes = PosicionKoi(a,t-dt,salta);
            Vector3 despues = PosicionKoi(a,t+dt,salta);
            Vector3 rumbo = (despues-antes) / (2f*dt);
            Vector3 eje = new Vector3(rumbo.x,0,rumbo.z);
            float avance = eje.magnitude;
            float viraje = Vector3.Cross(p-antes,despues-p).y /
                Mathf.Max(.000001f, (p-antes).magnitude*(despues-p).magnitude*dt);
            viraje = Mathf.Clamp(viraje,-1.6f,1.6f);
            float u = salta ? DesdeSalto(a,t) : -10f;
            float vuelo = .40f + .12f*a.escala;
            float aire = Suave(-.22f,.06f,u)*(1f-Suave(vuelo,vuelo+.32f,u));
            float cabeceo = Mathf.Clamp(rumbo.y, -avance*1.28f, avance*1.28f);
            Vector3 frente = new Vector3(eje.x,cabeceo,eje.z);
            float semilla = a.temperamento*6.2831853f;
            float empuje = .24f + .76f*Suave(-.68f,.72f,Mathf.Sin(t*1.42f + semilla
                + .53f*Mathf.Sin(.57f*t+semilla)));
            float pulso = t*(7.8f - 1.65f*a.escala) + semilla + .67f*Mathf.Sin(1.42f*t+semilla);
            float fuerza = Mathf.Lerp(.22f,.95f,empuje)*Mathf.Lerp(.71f,1f,Mathf.Clamp01(avance));
            fuerza += .17f*Suave(-.52f,-.20f,u)*(1f-Suave(-.14f,.08f,u));
            fuerza *= (reducido ? .65f : 1f)*(1f-.59f*aire);
            float sesgo = Mathf.Clamp(viraje*.18f,-.25f,.25f);
            // La cabeza estabiliza el rumbo. La onda llega más tarde y con más amplitud al pedúnculo
            // y a la horquilla de la cola. Las pectorales reman por separado al frenar o girar.
            float tronco = .51f*fuerza*Mathf.Sin(pulso) + sesgo;
            float pedunculo = .81f*fuerza*Mathf.Sin(pulso-.95f) + .63f*sesgo;
            float caudal = fuerza*Mathf.Sin(pulso-1.83f) + .28f*sesgo;
            float balanceo = -viraje*6f + (reducido ? .65f : 1.6f)*Mathf.Sin(pulso-.54f);
            a.cuerpo.SetPositionAndRotation(p, Quaternion.LookRotation(frente) * Quaternion.AngleAxis(balanceo,Vector3.forward));
            Flexion(a,0,tronco); Flexion(a,2,pedunculo); Flexion(a,4,caudal);
            float freno = (1f-empuje)*.26f;
            float aleta = (t*(3.4f+.37f*a.temperamento) + semilla);
            Poses(a,6,(.30f+freno+.20f*Mathf.Sin(aleta)+sesgo)*(1f-.6f*aire));
            Poses(a,7,(.30f+freno+.20f*Mathf.Sin(aleta+.92f)-sesgo)*(1f-.6f*aire));
            Poses(a,8, aire*(.40f + .53f*Suave(.07f,vuelo,u)));
            if (!a.espuma) return;
            OndaDeContacto(a, a.salida, t, u-.06f, .62f, salta);
            OndaDeContacto(a, a.espuma, t, u-(vuelo-.04f), 1f, salta);
        }

        static void Flexion(Animal a, int primera, float valor)
        {
            Poses(a,primera,Mathf.Max(0,-valor));
            Poses(a,primera+1,Mathf.Max(0,valor));
        }

        static void OndaDeContacto(Animal a, MeshRenderer dibujo, float t, float edad, float fuerza, bool activo)
        {
            bool visible = activo && edad >= 0 && edad < DuracionOndas;
            if (dibujo.enabled != visible) dibujo.enabled = visible;
            if (!visible) return;
            float contacto = t-edad;
            Vector3 centro = PosicionKoi(a,contacto,true);
            Vector3 eje = PosicionKoi(a,contacto+.03f,true)-PosicionKoi(a,contacto-.03f,true);
            eje.y = 0;
            eje.Normalize();
            // En la entrada el hocico contacta por delante del centro; en el despegue sale la cola.
            centro += eje*((fuerza > .8f ? .13f : -.14f)*a.escala);
            centro.y = a.centro.y+.012f;
            dibujo.transform.SetPositionAndRotation(centro,Quaternion.LookRotation(eje));
            dibujo.transform.localScale = Vector3.one*((.42f+.57f*a.escala)*fuerza);
            a.agua.SetFloat(EdadImpacto,edad/DuracionOndas);
            dibujo.SetPropertyBlock(a.agua);
        }

        static Mesh ConstruirEspuma()
        {
            // Una lámina para la depresión y sus ondas, y pequeñas gotas cerradas en la misma llamada.
            var puntos = new List<Vector3> { new(-.86f,0,-.86f), new(-.86f,0,.86f),
                new(.86f,0,.86f), new(.86f,0,-.86f) };
            var normales = new List<Vector3> {Vector3.up,Vector3.up,Vector3.up,Vector3.up};
            var formas = new List<Vector4> {Vector4.zero,Vector4.zero,Vector4.zero,Vector4.zero};
            var caras = new List<int> { 0,1,2,0,2,3 };
            const int lados = 6;
            for (int i = 0; i < 15; i++)
            {
                float angulo = i*2.399963f + .15f*Mathf.Sin(i*.84f);
                Vector2 salida = new Vector2(Mathf.Cos(angulo),Mathf.Sin(angulo));
                float ritmo = Mathf.Repeat(i*.7548777f+.07f,1f);
                float radio = Mathf.Lerp(.005f,.0155f,ritmo);
                int baseGota = puntos.Count;
                for (int nivel = 0; nivel <= 4; nivel++)
                for (int lado = 0; lado < lados; lado++)
                {
                    float latitud = (nivel*.25f-.5f)*Mathf.PI;
                    float azimut = lado*Mathf.PI*2f/lados;
                    Vector3 n = new Vector3(Mathf.Cos(azimut)*Mathf.Cos(latitud),Mathf.Sin(latitud),
                        Mathf.Sin(azimut)*Mathf.Cos(latitud));
                    puntos.Add(new Vector3(n.x,n.y*1.44f,n.z)*radio);
                    normales.Add(n);
                    formas.Add(new Vector4(salida.x,salida.y,ritmo,1f));
                    if (nivel == 4) continue;
                    int actual = baseGota+nivel*lados+lado;
                    int siguiente = baseGota+nivel*lados+(lado+1)%lados;
                    caras.Add(actual); caras.Add(actual+lados); caras.Add(siguiente);
                    caras.Add(siguiente); caras.Add(actual+lados); caras.Add(siguiente+lados);
                }
            }
            var m = new Mesh { name = "Ondas capilares y gotas de la carpa" };
            m.SetVertices(puntos); m.SetNormals(normales); m.SetUVs(0,formas);
            m.SetTriangles(caras,0);
            m.bounds = new Bounds(Vector3.up*.16f,new Vector3(1.86f,.88f,1.86f));
            m.UploadMeshData(true);
            return m;
        }
    }
}
