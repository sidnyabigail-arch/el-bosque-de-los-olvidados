using System.Collections.Generic;
using UnityEngine;

namespace ElBosque.Mission
{
    // CasaDeBrumo monta la casa del solar en Start. La vajilla de Pip sigue al comedor plegable.
    [DefaultExecutionOrder(800)]
    public sealed class AjuarDeValdara : MonoBehaviour
    {
        enum Tinte { Nogal, Roble, Miel, Marfil, Salvia, Azul, Lacre, TablaMolino, VigaMolino, Muela, Hierro }
        readonly List<Object> propios = new List<Object>();
        readonly Dictionary<Tinte,Material> tintes = new Dictionary<Tinte,Material>();
        readonly Dictionary<Tinte,List<CombineInstance>> lotes = new Dictionary<Tinte,List<CombineInstance>>();
        static readonly string[] pigmentos = {"55392F","996443","DBA558","EDD2A5","77958A","406773","B86550","946748","624434","A99F8E","514E50"};
        Mesh cubo, esfera, cilindro;
        Matrix4x4 espacio=Matrix4x4.identity;
        readonly Dictionary<Mesh,Matrix4x4> medidas = new Dictionary<Mesh,Matrix4x4>();

        void Medir(Mesh mesh,Vector3 caja)
        {
            Bounds b=mesh.bounds;
            medidas[mesh]=Matrix4x4.Scale(new Vector3(caja.x/b.size.x,caja.y/b.size.y,caja.z/b.size.z))
                         *Matrix4x4.Translate(-b.center);
        }

        void Start()
        {
            cubo = Resources.GetBuiltinResource<Mesh>("Cube.fbx");
            esfera = Resources.GetBuiltinResource<Mesh>("Sphere.fbx");
            cilindro = Resources.GetBuiltinResource<Mesh>("Cylinder.fbx");
            if (!cubo || !esfera || !cilindro) return;
            // Las mallas crudas de los recursos internos tienen otra escala que los objetos CreatePrimitive.
            Medir(cubo,Vector3.one);
            Medir(esfera,Vector3.one);
            Medir(cilindro,new Vector3(1f,2f,1f));
            var altillo=transform.Find("Los testimonios de la ciudad archivada/Recorrido de campaña/Alojamiento provisional de Pip y Elio/Altillo de huéspedes");
            if(altillo)
            {
                AltilloDeLaFamilia();
                Montar(altillo,"Herbario de Pip y ramos de Elio");
            }
            var comedor = transform.Find("Sector de Pip/Casa de Pip/Casa (visual)/El comedor del eco (C02.04)");
            if (comedor)
            {
                Platero();
                Montar(comedor, "Platero de loza de la familia de Pip");
            }
            var casa = transform.Find("Aldea/Solar del refugio/Casa de viajeros");
            if (casa)
            {
                casa.gameObject.AddComponent<TablonesDelSolar>();
                CuartoDeViajeros();
                Montar(casa, "Ajuar de la casa de viajeros");
            }
            var molino=transform.Find("Molino");
            if(molino) GuarnecerMolino(molino);
        }

        void OnDestroy()
        {
            foreach (var pieza in propios) if (pieza) Destroy(pieza);
        }

        void Pieza(Mesh m,Tinte tinte,Vector3 p,Vector3 escala,Quaternion giro)
        {
            if (!lotes.TryGetValue(tinte,out var lista)) lotes[tinte] = lista = new List<CombineInstance>();
            lista.Add(new CombineInstance {mesh=m, transform=espacio*Matrix4x4.TRS(p,giro,escala)*medidas[m]});
        }

        void Tabla(Tinte t,float x,float y,float z,float ancho,float alto,float fondo,float giro=0f)
        {
            Pieza(cubo,t,new Vector3(x,y,z),new Vector3(ancho,alto,fondo),Quaternion.Euler(0,0,giro));
        }

        void Ovalo(Tinte t,Vector3 p,Vector3 escala,float giro=0f)
        {
            Pieza(esfera,t,p,escala,Quaternion.Euler(0,0,giro));
        }

        void Disco(Tinte t,float x,float y,float z,float radio,float grueso)
        {
            Pieza(cilindro,t,new Vector3(x,y,z),new Vector3(radio*2,grueso*.5f,radio*2),Quaternion.Euler(90,0,0));
        }

        // Una vajilla heredada: perfil escalonado de barro, ala vidriada y trébol de cuatro hojas.
        void Plato(float x,float y,float radio,Tinte esmalte)
        {
            Disco(Tinte.Nogal,x,y,.843f,radio*1.02f,.022f);
            Disco(Tinte.Marfil,x,y,.827f,radio,.014f);
            Disco(esmalte,x,y,.818f,radio*.93f,.008f);
            Disco(Tinte.Marfil,x,y,.811f,radio*.73f,.009f);
            for(int i=0;i<4;i++)
            {
                float a=(i*90f+45f)*Mathf.Deg2Rad;
                Ovalo(esmalte,new Vector3(x+radio*.27f*Mathf.Cos(a),y+radio*.27f*Mathf.Sin(a),.802f),
                    new Vector3(radio*.49f,radio*.20f,.009f),a*Mathf.Rad2Deg);
            }
            Disco(Tinte.Miel,x,y,.798f,radio*.13f,.008f);
        }

        void Platero()
        {
            // Z positivo es la pared detrás de la mesa. Las ménsulas dejan libre la silueta del eco.
            Tabla(Tinte.Roble,.395f,.72f,.869f,.76f,.31f,.035f);
            for(int i=0;i<7;i++) Tabla(i%2==0?Tinte.Nogal:Tinte.Miel,.074f+i*.107f,.72f,.849f,.009f,.28f,.009f);
            Tabla(Tinte.Nogal,.395f,.578f,.805f,.80f,.036f,.14f);
            Tabla(Tinte.Miel,.395f,.59f,.731f,.81f,.012f,.013f);
            foreach(float x in new[]{.075f,.709f})
            {
                Tabla(Tinte.Roble,x,.53f,.839f,.04f,.102f,.075f);
                Tabla(Tinte.Nogal,x,.9f,.849f,.035f,.13f,.045f);
            }
            Tabla(Tinte.Roble,.395f,.94f,.84f,.72f,.046f,.06f);
            Tabla(Tinte.Miel,.395f,.957f,.806f,.72f,.009f,.015f);
            Plato(.15f,.696f,.096f,Tinte.Salvia);
            Plato(.385f,.745f,.146f,Tinte.Azul);
            Plato(.636f,.703f,.106f,Tinte.Lacre);
            Tabla(Tinte.Miel,.395f,.617f,.762f,.78f,.014f,.018f);
            // Montantes del revestimiento rodean el estante de botes y el platero.
            for(int i=-3;i<=3;i++) Tabla(Tinte.Roble,i*.32f,.31f,.878f,.028f,.57f,.026f);
            Tabla(Tinte.Roble,0,.058f,.874f,2.07f,.073f,.045f);
            Tabla(Tinte.Miel,0,.58f,.879f,2.07f,.013f,.018f);
        }

        void AltilloDeLaFamilia()
        {
            // Sobre los lechos queda el muestrario que Pip salvó del puesto de flores.
            Tabla(Tinte.Nogal,-.85f,1.44f,1.61f,1.68f,.87f,.058f);
            Tabla(Tinte.Miel,-.85f,1.44f,1.574f,1.60f,.81f,.023f);
            Tabla(Tinte.Marfil,-.85f,1.44f,1.557f,1.54f,.75f,.018f);
            for(int i=0;i<3;i++)
            {
                float x=-1.37f+i*.52f;
                Tabla(Tinte.Salvia,x,1.35f,1.529f,.017f,.34f,.016f,-4+i*3);
                foreach(int lado in new[]{-1,1})
                    Ovalo(Tinte.Salvia,new Vector3(x+lado*.055f,1.33f+i*.012f,1.518f),new Vector3(.132f,.052f,.020f),lado*38);
                for(int k=0;k<5;k++)
                {
                    float a=k*72f*Mathf.Deg2Rad;
                    Ovalo(i==1?Tinte.Lacre:Tinte.Azul,new Vector3(x+.068f*Mathf.Cos(a),1.535f+.068f*Mathf.Sin(a),1.51f),
                        new Vector3(.12f,.072f,.023f),a*Mathf.Rad2Deg);
                }
                Disco(Tinte.Miel,x,1.535f,1.487f,.033f,.014f);
                Tabla(Tinte.Nogal,x,1.16f,1.536f,.14f,.012f,.013f);
            }

            // Un listón sostiene los ramos boca abajo. El paso entre ambos lechos y la mesa queda libre.
            Tabla(Tinte.Roble,1.02f,1.81f,1.577f,1.19f,.054f,.073f);
            for(int ramo=0;ramo<3;ramo++)
            {
                float x=.59f+ramo*.40f;
                Tabla(Tinte.Miel,x,1.715f,1.526f,.016f,.15f,.016f);
                for(int i=-1;i<=1;i++)
                {
                    float h=.22f+.047f*(i+1);
                    Tabla(Tinte.Salvia,x+i*.028f,1.57f,1.506f,.015f,h,.015f,i*16);
                    Ovalo(ramo==1?Tinte.Miel:Tinte.Lacre,new Vector3(x+i*.056f,1.57f-h*.46f,1.50f),
                        new Vector3(.078f,.104f,.069f),i*16);
                }
                Ovalo(Tinte.Salvia,new Vector3(x-.058f,1.54f,1.486f),new Vector3(.13f,.039f,.02f),40f);
                Ovalo(Tinte.Salvia,new Vector3(x+.060f,1.51f,1.481f),new Vector3(.14f,.041f,.02f),-39f);
                Tabla(Tinte.Marfil,x,1.65f,1.485f,.073f,.022f,.023f);
            }
            // Un tapete al pie de las camas. El centro conserva el acceso al diálogo y a la escalera.
            Tabla(Tinte.Azul,-.89f,.050f,-.52f,1.74f,.014f,.61f);
            foreach(float x in new[]{-1.66f,-1.59f,-.19f,-.12f})
                Tabla(Tinte.Miel,x,.060f,-.52f,.028f,.007f,.60f);
            for(int i=0;i<5;i++)
                Pieza(cubo,Tinte.Marfil,new Vector3(-1.38f+i*.245f,.061f,-.52f),new Vector3(.10f,.008f,.10f),Quaternion.Euler(0,45,0));
        }

        void CuartoDeViajeros()
        {
            // Tarima de la habitación; la rampa de la otra variante sigue naciendo al ras de su umbral.
            for(int i=0;i<13;i++)
                Tabla(i%3==0?Tinte.Nogal:Tinte.Roble,-1.51f+i*.251f,.018f,.24f,.246f,.026f,2.38f);
            // Un respaldo de tablas de diferente ancho cierra el extremo del cobertizo y da apoyo al tapiz.
            for(int i=0;i<15;i++)
            {
                float x=-1.57f+i*.225f;
                Tabla(i%4==0?Tinte.Nogal:Tinte.Roble,x,.87f,1.47f,.219f,1.68f,.075f);
            }
            Tabla(Tinte.Nogal,0,1.66f,1.40f,3.42f,.105f,.111f);
            Tabla(Tinte.Miel,0,.60f,1.41f,3.40f,.059f,.07f);
            // El travesaño, el colchón acolchado y los dos extremos toman las medidas del catre interactivo.
            foreach(float x in new[]{.74f,1.42f})
            {
                foreach(float z in new[]{-.102f,1.104f})
                {
                    Tabla(Tinte.Roble,x,.23f,z,.086f,.46f,.086f);
                    Ovalo(Tinte.Miel,new Vector3(x,.466f,z),new Vector3(.104f,.079f,.104f));
                }
                Tabla(Tinte.Nogal,x,.234f,.5f,.086f,.123f,1.31f);
                Tabla(Tinte.Miel,x,.259f,.5f,.096f,.017f,1.29f);
            }
            foreach(float z in new[]{-.101f,1.103f}) Tabla(Tinte.Roble,1.08f,.24f,z,.72f,.117f,.078f);
            Ovalo(Tinte.Marfil,new Vector3(1.08f,.411f,.913f),new Vector3(.57f,.139f,.32f),-4);
            // La colcha cae por el lado del pasillo y las bandas doblan con el borde.
            Tabla(Tinte.Azul,1.074f,.386f,.234f,.748f,.047f,.72f);
            Tabla(Tinte.Azul,.709f,.303f,.234f,.030f,.19f,.72f);
            foreach(float z in new[]{-.072f,-.020f,.454f,.504f})
            {
                Tabla(Tinte.Miel,1.074f,.413f,z,.75f,.009f,.018f);
                Tabla(Tinte.Miel,.689f,.303f,z,.010f,.19f,.018f);
            }
            for(int i=0;i<5;i++)
            {
                float x=.79f+i*.14f;
                Pieza(cubo,Tinte.Salvia,new Vector3(x,.415f,.226f),new Vector3(.09f,.010f,.09f),Quaternion.Euler(0,45,0));
            }
            // Tapiz de viaje: dos montañas, luna de barro y flecos pareados junto a la cabecera.
            Tabla(Tinte.Roble,.91f,1.51f,1.318f,1.09f,.060f,.078f);
            Tabla(Tinte.Salvia,.91f,1.151f,1.323f,.89f,.68f,.035f);
            foreach(float x in new[]{.495f,1.325f}) Tabla(Tinte.Marfil,x,1.151f,1.300f,.025f,.68f,.013f);
            Tabla(Tinte.Azul,.91f,.879f,1.297f,.81f,.076f,.018f);
            Disco(Tinte.Miel,1.128f,1.333f,1.292f,.075f,.012f);
            Tabla(Tinte.Marfil,.666f,1.143f,1.287f,.039f,.23f,.012f,-37f);
            Tabla(Tinte.Marfil,.823f,1.129f,1.287f,.039f,.274f,.012f,37f);
            Tabla(Tinte.Azul,.997f,1.083f,1.278f,.046f,.22f,.016f,-46f);
            Tabla(Tinte.Azul,1.156f,1.083f,1.278f,.046f,.22f,.016f,46f);
            for(int i=0;i<13;i++) Tabla(i%3==0?Tinte.Miel:Tinte.Marfil,.512f+i*.066f,.775f,1.318f,.025f,.085f,.023f);
            // Repisa corta en la otra crujía; la escuadra familiar conserva espacio propio.
            Tabla(Tinte.Roble,-.72f,1.08f,1.334f,.74f,.060f,.28f);
            foreach(float x in new[]{-.99f,-.442f}) Tabla(Tinte.Nogal,x,.979f,1.37f,.058f,.16f,.126f);
            foreach(float x in new[]{-.87f,-.59f})
            {
                Ovalo(Tinte.Lacre,new Vector3(x,1.20f,1.317f),new Vector3(.188f,.2f,.175f));
                Pieza(cilindro,Tinte.Miel,new Vector3(x,1.30f,1.317f),new Vector3(.124f,.018f,.124f),Quaternion.identity);
            }
        }

        void GuarnecerMolino(Transform molino)
        {
            // Las mismas vetas y sillares que el kit original. El ocúltado de cada paño tiene su propio grupo.
            var nombres=new Dictionary<string,Tinte> {{"Molino Tabla",Tinte.TablaMolino},{"Molino Viga",Tinte.VigaMolino},
                {"Molino Piedra",Tinte.Muela},{"Molino Hierro",Tinte.Hierro}};
            foreach(var r in molino.GetComponentsInChildren<MeshRenderer>(true))
                foreach(var mat in r.sharedMaterials)
                    if(mat && nombres.TryGetValue(mat.name,out var t)) tintes[t]=mat;

            for(int lado=-1;lado<=1;lado+=2)
            {
                var muro=molino.Find(lado<0?"Muro oeste":"Muro este");
                if(!muro) continue;
                for(int nave=0;nave<2;nave++)
                {
                    bool alta=nave==1;
                    float centro=alta?10.84f:3.87f;
                    float ancho=alta?6.09f:7.26f;
                    float alto=alta?4.43f:3.07f;
                    Matrix4x4 marco=Matrix4x4.TRS(new Vector3(lado*3.73f,0,centro),Quaternion.Euler(0,lado*90,0),Vector3.one);
                    espacio=marco;
                    Entramado(ancho,alto);
                    if (alta && lado<0) ExpositorDePiedras();
                    if (!alta && lado>0) Cedazos();
                    if (alta && lado>0) RepuestosDeAspas();
                    var raiz=Montar(muro,alta?"Carpintería de la nave alta":"Carpintería del granero");
                    raiz.gameObject.AddComponent<ElBosque.Cameras.IsoOccluder>();
                }
            }
            espacio=Matrix4x4.identity;
        }

        void Entramado(float ancho,float alto)
        {
            float dintel=alto-.12f;
            Tabla(Tinte.VigaMolino,0,dintel,0,ancho,.18f,.17f);
            Tabla(Tinte.TablaMolino,0,1.19f,-.012f,ancho,.084f,.12f);
            for(int i=-1;i<=1;i++)
            {
                float x=i*(ancho*.5f-.11f);
                Tabla(Tinte.VigaMolino,x,alto*.50f,.0f,.15f,alto,.18f);
                foreach(int signo in new[]{-1,1})
                {
                    if(i*signo>0) continue;
                    Tabla(Tinte.TablaMolino,x+signo*.27f,dintel-.27f,-.006f,.094f,.79f,.131f,-signo*45f);
                }
            }
        }

        void ExpositorDePiedras()
        {
            // Muela de repuesto levantada en su cuna; los rayones parten en haces del ojo de la piedra.
            const float x=.94f,y=2.37f;
            Tabla(Tinte.VigaMolino,x,y-.81f,-.112f,1.84f,.17f,.36f);
            foreach(int s in new[]{-1,1})
                Tabla(Tinte.TablaMolino,x+s*.65f,y-.65f,-.193f,.13f,.41f,.17f,-s*25);
            Disco(Tinte.Hierro,x,y,-.133f,.813f,.144f);
            Disco(Tinte.Muela,x,y,-.218f,.771f,.094f);
            Disco(Tinte.Hierro,x,y,-.269f,.135f,.023f);
            for(int i=0;i<9;i++)
            {
                float a=i*40f*Mathf.Deg2Rad;
                for(int j=0;j<2;j++)
                {
                    float r=.46f+j*.14f;
                    float ang=a+j*.18f;
                    Tabla(Tinte.Hierro,x+r*Mathf.Cos(ang),y+r*Mathf.Sin(ang),-.267f,
                        .41f-j*.16f,.020f,.009f,(a+.28f)*Mathf.Rad2Deg);
                }
            }
            // Piquetas del picador: mangos bajo la regleta, cabezas asimétricas hacia el tablero.
            Tabla(Tinte.TablaMolino,-1.22f,2.43f,-.065f,1.38f,.24f,.14f);
            for(int i=0;i<3;i++)
            {
                float px=-1.72f+i*.47f;
                Tabla(Tinte.Miel,px,2.28f,-.178f,.064f,.65f,.062f,-5+i*4);
                Tabla(Tinte.Hierro,px,2.56f,-.178f,.29f,.076f,.072f,-12+i*6);
            }
        }

        void Cedazos()
        {
            // Dos tamices colgados a distintas alturas, tejido en cuerda con aro de madera y crucetas.
            foreach(int i in new[]{0,1})
            {
                float x=i==0?-1.39f:-2.51f, y=i==0?1.98f:2.19f, r=i==0?.59f:.39f;
                Disco(Tinte.TablaMolino,x,y,-.117f,r,.146f);
                Disco(Tinte.Nogal,x,y,-.195f,r*.90f,.016f);
                for(int k=-4;k<=4;k++)
                {
                    float t=k*r*.185f;
                    float longitud=2*Mathf.Sqrt(r*r*.77f-t*t);
                    Tabla(Tinte.Miel,x+t,y,-.210f,.018f,longitud,.015f);
                    Tabla(Tinte.Miel,x,y+t,-.213f,longitud,.018f,.015f);
                }
                Tabla(Tinte.Hierro,x,y+r+.10f,-.055f,.049f,.22f,.064f);
            }
        }

        void RepuestosDeAspas()
        {
            Tabla(Tinte.TablaMolino,-1.28f,2.75f,-.074f,1.58f,.19f,.15f);
            for(int i=0;i<5;i++)
            {
                float x=-1.88f+i*.29f;
                Tabla(Tinte.TablaMolino,x,2.64f,-.20f,.11f,.59f,.09f,-8);
                Tabla(Tinte.Miel,x+.061f,3.03f,-.20f,.19f,.30f,.095f,-8);
            }
        }

        Transform Montar(Transform padre,string nombre)
        {
            var raiz=new GameObject(nombre).transform;
            raiz.SetParent(padre,false);
            foreach(var lote in lotes)
            {
                var tinte=lote.Key;
                if(!tintes.TryGetValue(tinte,out var mat))
                {
                    mat=new Material(Shader.Find("ElBosque/Dibujo"));
                    mat.name="Valdara · "+tinte;
                    ColorUtility.TryParseHtmlString("#"+pigmentos[(int)tinte],out var color);
                    mat.SetColor("_BaseColor",color);
                    mat.SetColor("_EmissionColor",color.linear*.16f);
                    tintes[tinte]=mat;
                    propios.Add(mat);
                }
                var m=new Mesh {name=nombre+" · "+tinte};
                m.CombineMeshes(lote.Value.ToArray(),true,true);
                propios.Add(m);
                var o=new GameObject(tinte.ToString());
                o.transform.SetParent(raiz,false);
                o.AddComponent<MeshFilter>().sharedMesh=m;
                o.AddComponent<MeshRenderer>().sharedMaterial=mat;
            }
            lotes.Clear();
            return raiz;
        }
    }

    // Los tablones originales representan el material que Brumo empleó en terminar la casa.
    sealed class TablonesDelSolar : MonoBehaviour
    {
        readonly List<Renderer> tablones=new List<Renderer>();
        void Awake()
        {
            foreach(Transform vecino in transform.parent)
                if(vecino.name=="Tablón" && vecino.TryGetComponent<MeshRenderer>(out var r) && r.enabled)
                    tablones.Add(r);
        }
        void OnEnable() { foreach(var r in tablones) if(r) r.enabled=false; }
        void OnDisable() { foreach(var r in tablones) if(r) r.enabled=true; }
    }
}
