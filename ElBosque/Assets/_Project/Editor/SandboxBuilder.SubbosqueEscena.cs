using System;
using System.Collections.Generic;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;
using ElBosque.Interaction;

namespace ElBosque.EditorTools
{
    public static partial class SandboxBuilder
    {
        static void SubScenery(Transform world, bool art, SubPlan plan)
        {
            var seed=GameObject.Find("Sistemas").GetComponent<ElBosque.Core.NotebookSeed>();
            Set(seed,"placeNames",p=>{p.arraySize=1;p.GetArrayElementAtIndex(0).stringValue="Subbosque";});
            Set(seed,"placeNotes",p=>{p.arraySize=1;p.GetArrayElementAtIndex(0).stringValue="El pozo de Valdara desemboca en el mercado. Hay una luz encendida en el refugio oriental.";});
            var group=Group("Canales del archivo",world);
            var water=SubWater(SubSurface.Lago);var pool=new SubGeometry();
            pool.TopQuad(new Vector3(-40,-3.81f,-31),new Vector3(-40,-3.81f,55),
                         new Vector3(40,-3.81f,55),new Vector3(40,-3.81f,-31));
            pool.Save("Aguas subterráneas",group,water);
            SubCave(world);
            SubVaultEnvelope(world);
            SubBedrock(world);
            SubMosaic(world);
            if(art)SubStreamShelves(group);
            if(art)
            {
                var fountain=SubPlace(group,"Fuente_Del_Manantial",870,795,0);
                fountain.AddComponent<MeshCollider>().sharedMesh=fountain.GetComponent<MeshFilter>().sharedMesh;
                SubFountainJet(group,new Vector3(-1.0423f,1.1043f,-11.6896f),SubJetImpact);
                SubPlace(group,"Puente_De_Dos_Ojos",649,342,1.4f);
                SubPlace(group,"Puente_De_Dos_Ojos_Oriental",649,342,1.4f);
                SubPlace(group,"Puente_De_La_Cascada",1288,619,2.4f);
            }
            else SubFountain(group);
            var lamps=Group("Lámparas de la ciudad archivada",world);
            foreach(var q in new (int x,int y,float h)[]{(294,864,0),(476,890,0),(837,849,0),(1244,780,0),
                (1050,607,2.4f),(699,559,1.4f),(782,511,1.4f),(851,365,1.4f),(651,336,1.4f),
                (591,205,2.7f),(802,150,3.6f),(1314,170,3.6f),(1426,166,3.6f)})
            {
                var pos=SubPixel(q.x,q.y,q.h);
                bool farolDelMercado=q.x==699 && q.y==559;
                if(farolDelMercado)pos.y=.002f;
                if(art)SubPlace(lamps,"FarolPiedra_A",q.x,q.y,q.h).transform.position=pos;
                var light=Group("Luz sobre el pretil",lamps).gameObject.AddComponent<Light>();
                light.transform.position=pos+Vector3.up*(farolDelMercado?1.076f:1.25f);light.type=LightType.Point;
                light.color=SubColor("ffb969");light.range=3.1f;light.intensity=2.5f;
            }
            if(!art)return;
            var town=Group("Edificios, memorias y soportes",world);
            var objects=new (string id,int x,int y,float h)[]{
               ("Mesa_De_Comedor",634,798,0),("Banco_De_Comedor",680,819,0),
               ("Alfombra_Del_Mercado",703,816,.015f),("Barril_Aduelado",599,755,0),
               ("Arco_Roto_A",333,565,.55f),("Arco_Roto_B",134,503,.55f),
               ("Casa_Del_Mercado",698,741,0),("Toldo_De_Verduras",440,751,0),("Puesto_De_Frutas",504,760,0),
               ("Refugio_Oriental",1040,308,1.4f),("Soporte_De_Rescate",1004,315,1.4f),("Arcon_De_Viveres",935,301,1.4f),("Mesa_De_Registros",1153,301,1.4f),
               ("Lector_Del_Archivo",1345,530,2.4f),("Armilar_Del_Lector",1345,530,2.4f),
               ("Pedestal_De_Lectura_A",1278,534,2.4f),("Pedestal_De_Lectura_B",1345,518,2.4f),
               ("Pedestal_De_Lectura_C",1410,541,2.4f),("Mesa_De_Pergaminos",1119,551,2.4f),
               ("Porton_De_Raices",1379,154,3.6f),("Pozo_De_Acceso",145,715,0),
               ("Casa_De_Teja",428,294,1.4f),("Farol_Colgante",240,706,2.38f),("Casa_De_La_Fotografia",296,361,1.4f),("Casa_Eco_A",450,508,.55f),("Casa_Eco_B",885,180,2.7f),
               ("Mesa_De_La_Emulsion",322,372,1.4f),("Relieve_Evacuacion",549,235,2.7f),
               ("Relieve_Reparacion",636,225,2.7f),("Relieve_Despedida",673,218,2.7f),
               ("Orden_De_Retencion",719,219,2.7f),("Mordaza_De_Nara",726,163,3.6f),("Taller_De_Nara",748,162,3.6f),("Archivo_De_Piedra",622,211,2.7f)
            };
            foreach(var q in objects)
            {
                var go=SubPlace(town,q.id,q.x,q.y,q.h);
                // Pivotes métricos del mobiliario, con los ajustes guardados en el Editor.
                switch(q.id)
                {
                    case "Arcon_De_Viveres":
                        go.transform.SetPositionAndRotation(new Vector3(.35076f,1.4f,10.51037f),Quaternion.Euler(0,-22.30f,0));
                        break;
                    case "Mesa_De_Registros":
                        go.transform.SetPositionAndRotation(new Vector3(5.95370f,1.4f,10.48053f),Quaternion.Euler(0,-12.30f,0));
                        go.transform.localScale=new Vector3(1,.74149406f,.73732f);
                        break;
                    case "Mesa_De_Pergaminos":
                        go.transform.SetPositionAndRotation(new Vector3(4.54411f,2.4f,-7.75497f),Quaternion.Euler(0,9.85f,0));
                        break;
                    case "Arco_Roto_A":
                        go.transform.SetPositionAndRotation(new Vector3(-13.360329f,.55f,-2.4235191f),Quaternion.Euler(0,42.697f,0));
                        break;
                }
                if(q.id.StartsWith("Casa_Eco") || q.id=="Farol_Colgante" || q.id=="Armilar_Del_Lector" || q.id=="Alfombra_Del_Mercado")continue;
                go.AddComponent<MeshCollider>().sharedMesh=go.GetComponent<MeshFilter>().sharedMesh;
            }
            foreach(var site in new (int x,int y,float h,float rotation)[]{(703,363,2.55f,0),(529,352,2.5f,-22),(1215,640,3.00f,-15),(853,569,1.65f,-10)})
                SubPlace(town,"Estandarte_Del_Arbol",site.x,site.y,site.h,site.rotation);
            foreach(var hook in new (int x,int y,float h,float yaw)[]{(582,175,3.785f,0),(718,125,4.396f,72),(779,117,4.673f,-29)})
            {
                var fitting=SubPlace(town,"Farol_De_Muro",hook.x,hook.y,hook.h,hook.yaw);
                SubWick(fitting.transform,new Vector3(.266f,.37f,-.34f),2.45f,3.2f);
            }
            var candle=SubPlace(town,"Candela_De_Escritorio",1164,507,3.16f);
            candle.transform.position+=new Vector3(.48f,0,-.24f);
            SubWick(candle.transform,new Vector3(0,.28f,0),1.48f,1.8f);
            SubPlace(town,"Casa_Eco_B",51,303,.55f,-13);
            SubPlace(town,"Casa_Eco_A",115,384,.55f,12);
            SubPlace(town,"Casa_Eco_B",559,271,1.4f,2);
            SubGreenery(world,plan);
            SubPaintedLight(world);
            SubInteriorLight(town, 694,737,0,1.20f,4.1f,11.0f);
            SubInteriorLight(town, 210,793,0,.77f,3.9f,9.0f);
            SubInteriorLight(town, 468,737,0,1.20f,3f,4.5f);
            SubInteriorLight(town, 1044,303,1.4f,1.25f,3.25f,2.25f);
            SubInteriorLight(town, 1144,534,2.4f,1.3f,3.35f,3.75f);
            SubInteriorLight(town, 1365,521,2.4f,1.92f,4.25f,5.15f);
            SubInteriorLight(town, 755,165,3.6f,1.1f,2.7f,2.7f);
            SubCavernPieces(world);
            SubInspect(town,"provisiones del refugio",933,320,1.4f,"Los envoltorios están abiertos y el registro tiene fechas recientes. Alguien ha seguido repartiendo comida.");
            SubInspect(town,"soporte de la cinta",1004,324,1.4f,"Una ranura junto a la puerta conserva fibras violetas. Desde aquí se puede reparar la conexión del refugio.");
            SubInspect(town,"placa del retorno",411,899,0,"El signo de este pozo coincide con el de la plaza de Valdara. El camino de regreso está marcado.");
            SubInspect(town,"fotografía del archivo",322,388,1.4f,"La superficie de esta copia pulsa al mismo ritmo que la raíz. El retrato exterior de Alma y Nara sirve de referencia.");
            SubInspect(town,"placa de evacuación",549,251,2.7f,"La inscripción registra a las familias que el guardián condujo a un refugio durante la Noche Sin Cielo.");
            SubInspect(town,"placa de reparación",636,243,2.7f,"El guardián sostuvo el arco mientras los refugiados reconstruían el camino. El registro antiguo conserva sus nombres.");
            SubInspect(town,"placa de despedida",673,235,2.7f,"El relieve muestra a una familia cruzando la frontera. La orden antigua permitía su partida.");
            SubInspect(town,"orden reciente de retención",719,233,2.7f,"El sello todavía conserva su brillo. La orden nueva dice «retención» y «corrección». Las tres placas antiguas cuentan lo que el guardián hacía antes de esa orden.");
            SubInspect(town,"herramienta de Nara",726,175,3.6f,"Una mordaza rota interrumpe el registro del taller. La otra mitad conserva la marca de la campanera.");
            SubInspect(town,"lector de testimonios",1339,555,2.4f,"Tres atriles rodean el lector. Una segunda cerradura conserva el sello de la comunidad.");
        }

        static void SubWick(Transform parent,Vector3 wick,float range,float intensity)
        {
            var lamp=Group("Mecha",parent).gameObject.AddComponent<Light>();
            lamp.type=LightType.Point;lamp.color=SubColor("ffc282");
            lamp.range=range;lamp.intensity=intensity;lamp.transform.localPosition=wick;
        }
        static void SubInteriorLight(Transform parent,int px,int py,float floor,float above,float range,float intensity)
        {
            var lamp=Group("Lumbre del archivo",parent).gameObject.AddComponent<Light>();
            lamp.type=LightType.Point;lamp.color=SubColor("ffb76f");
            lamp.range=range;lamp.intensity=intensity;lamp.transform.position=SubPixel(px,py,floor)+Vector3.up*above+Vector3.back*.46f;
        }
        static void SubInspect(Transform parent,string name,int x,int y,float h,string text)
        {
            var marker=Group(name,parent).gameObject;marker.transform.position=SubPixel(x,y,h)+Vector3.up*.44f;
            var trigger=marker.AddComponent<SphereCollider>();trigger.radius=.13f;trigger.isTrigger=true;
            var inspect=marker.AddComponent<Examinable>();
            SetString(inspect,"persistentId",Id(name));SetString(inspect,"label",name);
            SetString(inspect,"observation",text);SetString(inspect,"placeName","Subbosque · "+name);SetString(inspect,"note",text);
        }
        enum SubSurface { Lago, Cauce, Cascada, Pilon, Espuma, Chorro }
        static readonly Vector3 SubJetImpact = new Vector3(-1.3069f,.3460f,-12.7135f);

        static Material SubWater(SubSurface surface)
        {
            string[] names={"Cauce de la caverna","Corriente de las arcadas","Agua en caída","Ondas del pilón","Espuma de los saltos","Agua clara del manantial"};
            string path=SubMaterials+"/"+names[(int)surface]+".mat";
            if(subMaterials.TryGetValue(path,out var cached))return cached;
            string shaderName=surface==SubSurface.Cauce ? "Agua" : "AguaSubbosque";
            var shader=AssetDatabase.LoadAssetAtPath<Shader>(Root+"/Shaders/"+shaderName+".shader");
            if(!shader)throw new InvalidOperationException("Falta el shader de agua "+shaderName);
            var material=AssetDatabase.LoadAssetAtPath<Material>(path);
            if(!material){material=new Material(shader);AssetDatabase.CreateAsset(material,path);}
            else material.shader=shader;
            if(surface==SubSurface.Cauce)
            {
                // El río de Valdara comparte el shader. La paleta y el caudal pertenecen a esta cueva.
                material.SetColor("_BaseColor",SubColor("386274"));
                material.SetColor("_DeepColor",SubColor("1c374b"));
                material.SetColor("_DarkColor",SubColor("132d43"));
                material.SetColor("_CrestColor",SubColor("598494"));
                material.SetColor("_FoamColor",SubColor("99bec6"));
                material.SetColor("_SkyColor",SubColor("476075"));
                material.SetColor("_ShadeColor",SubColor("9492a7"));
                material.SetFloat("_FlowSpeed",.27f);
                material.SetFloat("_CascadeSpeed",SubCurrentAcceleration);
                material.SetFloat("_BankFoam",.075f);
                material.SetFloat("_StreakAmount",.46f);
                material.SetFloat("_LightAmount",.65f);
                material.SetFloat("_Sparkle",0);
            }
            else
            {
                material.SetFloat("_Modo",(int)surface);
                material.SetFloat("_Velocidad",.42f);
                material.SetVector("_Impacto",SubJetImpact);
                material.SetColor("_Fondo",SubColor("203348"));
                material.SetColor("_Agua",SubColor("386475"));
                material.SetColor("_Luz",SubColor("79abb8"));
                material.SetColor("_Espuma",SubColor("bbd8dc"));
                if(surface==SubSurface.Chorro)
                {
                    material.SetColor("_Agua",SubColor("76b6d6"));
                    material.SetColor("_Luz",SubColor("b8dfef"));
                    material.SetColor("_Espuma",SubColor("e0ecff"));
                }
            }
            EditorUtility.SetDirty(material);
            subMaterials.Add(path,material);
            return material;
        }

        static void SubMosaic(Transform root)
        {
            var center=SubPixel(924,459,1.4f)+Vector3.up*.024f;
            const int n=72;float radius=1.32f;
            var v=new Vector3[n+1];var uv=new Vector2[n+1];var triangles=new int[n*3];
            v[0]=Vector3.zero;uv[0]=Vector2.one*.5f;
            for(int i=0;i<n;i++)
            {
                float a=i*2*Mathf.PI/n;var r=new Vector2(Mathf.Cos(a),Mathf.Sin(a));
                v[i+1]=new Vector3(r.x,0,r.y)*radius;uv[i+1]=r*.497f+Vector2.one*.5f;
                triangles[3*i+1]=1+((i+1)%n);triangles[3*i+2]=i+1;
            }
            var mesh=new Mesh{name="Mosaico del árbol",vertices=v,uv=uv,triangles=triangles};mesh.RecalculateNormals();
            var saved=SubSaveEditableMesh(mesh,"Mosaico del árbol");
            string pathMat=SubMaterials+"/Incrustación del mosaico.mat";var mat=AssetDatabase.LoadAssetAtPath<Material>(pathMat);
            if(!mat){mat=new Material(Shader.Find("Universal Render Pipeline/Lit"));AssetDatabase.CreateAsset(mat,pathMat);}
            mat.SetTexture("_BaseMap",AssetDatabase.LoadAssetAtPath<Texture2D>(SubTextures+"/Árbol del mosaico.png"));
            mat.SetFloat("_Smoothness",.1f);EditorUtility.SetDirty(mat);
            var go=Group("Árbol incrustado en la plaza",root).gameObject;
            go.transform.position=center;
            go.AddComponent<MeshFilter>().sharedMesh=saved;go.AddComponent<MeshRenderer>().sharedMaterial=mat;
        }
        static void SubFountain(Transform parent)
        {
            var center=SubPixel(875,761,0);
            var stone=new SubGeometry();var joint=new SubGeometry();var water=new SubGeometry();
            const int count=32;const float radius=1.56f;
            Vector3 Point(float index,float r,float h){float a=index/count*Mathf.PI*2;return center+new Vector3(Mathf.Cos(a)*r,h,Mathf.Sin(a)*r);}
            for(int j=0;j<count;j++)
            {
                var a=Point(j,radius,.25f);var b=Point(j+1,radius,.25f);
                joint.Quad(a-Vector3.up*.24f,a,b,b-Vector3.up*.24f);
                stone.TopQuad(Point(j+.018f,radius+.03f,.275f),Point(j+.982f,radius+.03f,.275f),
                              Point(j+.982f,radius-.19f,.275f),Point(j+.018f,radius-.19f,.275f));
                water.Top(center+Vector3.up*.16f,Point(j,radius-.12f,.16f),Point(j+1,radius-.12f,.16f));
            }
            stone.Save("Bloques del brocal del mercado",parent,SubCap);
            joint.Save("Brocal de la fuente",parent,SubWall,true);
            water.Save("Agua del pilón",parent,SubWater(SubSurface.Pilon));
            SubFountainJet(parent,center+new Vector3(.13f,1.02f,.92f),center+new Vector3(.13f,.18f,.12f));
        }
        static void SubFountainJet(Transform parent,Vector3 source,Vector3 impact)
        {
            var jet=new SubGeometry();
            var side=Vector3.Cross(Vector3.up,impact-source).normalized;
            Vector3 Line(float t)
            {
                var v=Vector3.Lerp(source,impact,t);
                v.y=Mathf.Lerp(source.y,impact.y,t*t);
                return v;
            }
            // El caudal sale unido de la gárgola y se estira al ganar velocidad.
            // Al final dos hilos se despegan de los bordes de la vena principal.
            void Filament(float start,int strand)
            {
                const int steps=22,sides=9;
                Vector3 Rim(float t,int j)
                {
                    float fall=Mathf.SmoothStep(0,1,t);
                    var tangent=Line(Mathf.Min(1,t+.006f))-Line(Mathf.Max(0,t-.006f));
                    var normal=Vector3.Cross(tangent,side).normalized;
                    float a=j*2*Mathf.PI/sides;
                    float width=Mathf.Lerp(.047f,.014f,fall);
                    float depth=Mathf.Lerp(.037f,.010f,fall);
                    var center=Line(t);
                    if(strand!=0)
                    {
                        float part=Mathf.InverseLerp(start,1,t);
                        float spread=Mathf.SmoothStep(0,1,part);
                        center+=side*strand*(.014f+.049f*spread)
                              +normal*(strand>0?.011f:-.005f)*spread;
                        width=Mathf.Lerp(.015f,.006f,spread);
                        depth=width*.78f;
                    }
                    float crease=1+(strand==0?.14f:.08f)*Mathf.Sin(3*a+7*t);
                    return center+side*(width*crease*Mathf.Cos(a))+normal*(depth*crease*Mathf.Sin(a));
                }
                for(int i=0;i<steps;i++)
                {
                    float t=Mathf.Lerp(start,1,(float)i/steps),n=Mathf.Lerp(start,1,(i+1f)/steps);
                    for(int j=0;j<sides;j++)jet.Quad(Rim(t,j),Rim(n,j),Rim(n,j+1),Rim(t,j+1));
                }
            }
            Filament(0,0);Filament(.45f,-1);Filament(.6f,1);

            // Lenguas menudas de espuma en el choque. Los intervalos entre ellas dejan
            // ver el espejo del pilón y los extremos de los tres hilos se hunden en el agua.
            var rng=new System.Random(732);
            for(int i=0;i<9;i++)
            {
                float a=(i+(float)rng.NextDouble()*.45f)*Mathf.PI*2/9;
                var radial=new Vector3(Mathf.Cos(a),0,Mathf.Sin(a));
                var across=Vector3.Cross(radial,Vector3.up);
                float radius=.065f+.061f*(float)rng.NextDouble();
                float width=.014f+.016f*(float)rng.NextDouble();
                float height=.023f+.053f*(float)rng.NextDouble();
                var sole=impact+radial*(radius*.56f)-Vector3.up*.005f;
                var belly=impact+radial*radius+Vector3.up*(height*.58f);
                var tip=impact+radial*(radius+.014f)+across*(width*.51f)+Vector3.up*height;
                jet.Quad(sole-across*width,sole+across*width,belly+across*width*.55f,belly-across*width*.42f);
                jet.Triangle(belly-across*width*.42f,belly+across*width*.55f,tip);
                if(i%2!=0)continue;
                var drop=impact+radial*(radius+.04f+.037f*(float)rng.NextDouble())
                              +Vector3.up*(height+.045f+.040f*(float)rng.NextDouble());
                float r=.008f+.005f*(float)rng.NextDouble();
                for(int j=0;j<6;j++)
                {
                    float u=j*Mathf.PI/3,v=(j+1)*Mathf.PI/3;
                    var p=drop+radial*(r*Mathf.Cos(u))+across*(r*Mathf.Sin(u));
                    var q=drop+radial*(r*Mathf.Cos(v))+across*(r*Mathf.Sin(v));
                    jet.Triangle(p,drop+Vector3.up*r*1.34f,q);
                    jet.Triangle(q,drop-Vector3.up*r*1.70f,p);
                }
            }
            jet.Save("Caño del pilón",parent,SubWater(SubSurface.Chorro));
        }
        static void SubCave(Transform parent)
        {
            var skins=new[]{new SubGeometry(),new SubGeometry(),new SubGeometry(),new SubGeometry()};
            var rng=new System.Random(611);
            // Las columnas irregulares se prolongan bajo el agua y sobre el límite de la pintura.
            var contour=new List<Vector2>{new Vector2(-32,-35),new Vector2(-23,-25),new Vector2(-23,-12),
                new Vector2(-22,-6),new Vector2(-24,2),new Vector2(-22,11),new Vector2(-23,19),
                new Vector2(-19,26),new Vector2(-15,31),new Vector2(-8,34),new Vector2(0,32),
                new Vector2(9,30),new Vector2(18,29),new Vector2(22,22),new Vector2(23,11),
                new Vector2(22,0),new Vector2(23,-10),new Vector2(25,-20),new Vector2(31,-34)};
            var centers=new List<Vector2>();
            for(int k=0;k<contour.Count-1;k++)
            {
                int n=Mathf.CeilToInt(Vector2.Distance(contour[k],contour[k+1])/1.7f);
                for(int i=0;i<n;i++)centers.Add(Vector2.Lerp(contour[k],contour[k+1],(float)i/n));
            }
            centers.Add(contour[contour.Count-1]);
            var rings=new Vector3[centers.Count,7];
            for(int i=0;i<centers.Count;i++)
            {
                var normal=-centers[i].normalized;float profile=(float)rng.NextDouble();
                for(int h=0;h<7;h++)
                {
                    float[] levels={-4.8f,-2.2f,.4f,3.7f,7.8f,12.2f,18f};
                    float push=.55f*Mathf.Sin(i*.47f+h*.8f)+2.14f*profile+.93f*(float)rng.NextDouble();
                    if(h>3)push+=(h-3)*.85f;
                    var q=centers[i]+normal*push;
                    rings[i,h]=new Vector3(q.x,levels[h]+.92f*(float)rng.NextDouble(),q.y);
                }
            }
            for(int i=1;i<centers.Count;i++)for(int h=0;h<6;h++)
            {
                var a=rings[i-1,h];var b=rings[i,h];var c=rings[i,h+1];var d=rings[i-1,h+1];
                skins[rng.Next(4)].Triangle(a,b,c);skins[rng.Next(4)].Triangle(a,c,d);
            }
            string[] tones={"72637d","897591","675a75","80738c"};
            for(int i=0;i<4;i++)
                skins[i].Save("Frente de esquisto "+i,parent,SubMat("Roca de bóveda "+i,tones[i],Root+"/Art/Textures/Sumergida/Risco.png",.20f));
        }
        static void SubGreenery(Transform root,SubPlan plan)
        {
            var foliage=Group("Hiedra en las juntas y flor del subsuelo",root);
            var rng=new System.Random(110611);
            (int x,int y,float h,int count)[] sites={
                (486,838,0,6),(352,919,0,7),(742,869,0,5),(907,847,0,8),(1176,784,0,5),
                (367,728,0,6),(818,740,0,6),(958,676,0,4),(451,715,0,4),(599,586,0,4),
                (1020,578,1.4f,6),(872,518,1.4f,5),(702,448,1.4f,5),(900,426,1.4f,5),
                (1159,327,1.4f,8),(1265,286,2,5),(1397,199,3.6f,6),(1267,162,3.6f,4),
                (969,342,1.4f,5),(688,252,2.7f,5),(593,233,2.7f,3),(393,387,1.4f,4),
                (229,407,.55f,4),(397,546,.55f,8),(564,489,.55f,7),(127,496,.55f,5)
            };
            Physics.SyncTransforms();
            var placed=new List<Vector3>();
            foreach(var site in sites)
            {
                for(int i=0;i<site.count;i++)
                {
                    float px=site.x+rng.Next(-30,31),py=site.y+rng.Next(-8,9);
                    var wanted=SubPixel(px,py,site.h);var lip=wanted;var facing=Vector3.back;
                    float near=3.15f;
                    foreach(var deck in plan.terrazas)
                    {
                        if(Mathf.Abs(deck.cota-site.h)>.21f)continue;
                        for(int j=0;j<deck.puntos.Length;j++)
                        {
                            var a=deck.puntos[j].World;
                            var dir=deck.puntos[(j+1)%deck.puntos.Length].World-a;
                            float t=Mathf.Clamp01(Vector3.Dot(wanted-a,dir)/dir.sqrMagnitude);
                            var point=a+t*dir;
                            float distance=(wanted-point).magnitude;
                            if(distance>=near)continue;
                            var side=Vector3.Cross(dir.normalized,Vector3.up);
                            bool ledge=false;
                            foreach(float sign in new[]{1f,-1f})
                            {
                                var outDir=side*sign;
                                if(SubStreetBelow(point+outDir*.32f) || !SubStreetBelow(point-outDir*.32f))continue;
                                facing=outDir;ledge=true;break;
                            }
                            if(ledge){lip=point;near=distance;}
                        }
                    }
                    if(near>=3.15f || placed.Exists(previous=>(previous-lip).sqrMagnitude<.31f))continue;
                    bool ivy=i%3!=0;
                    var pos=lip-facing*(ivy?.025f:.23f);
                    var herb=SubPlace(foliage,ivy?"Hiedra_De_Cornisa":"Mata_De_Estrellas",px,py,site.h);
                    herb.transform.position=pos+Vector3.up*.035f;
                    herb.transform.rotation=Quaternion.LookRotation(-facing)*Quaternion.Euler(0,rng.Next(-12,13),0);
                    herb.transform.localScale=Vector3.one*(.77f+.21f*(float)rng.NextDouble());
                    placed.Add(lip);
                }
            }
        }
        static bool SubStreetBelow(Vector3 p)
        {
            return Physics.Raycast(p+Vector3.up*.15f,Vector3.down,out var hit,.32f,~0,QueryTriggerInteraction.Ignore)
                && hit.normal.y>.85f;
        }
        static void SubCavernPieces(Transform root)
        {
            var group=Group("Raíces, peñas y luz del subsuelo",root);
            foreach(var p in new (int x,int y,float h,string piece,float angle)[]{
                (201,264,3.6f,"RaizBlanca_A",0),(335,728,0,"RaizBlanca_B",0),
                (654,1115,-3.65f,"RaizBlanca_B",24),(1075,137,3.2f,"RaizBlanca_A",12),
                (1482,209,3.6f,"RaizBlanca_C",0),(1474,710,-.8f,"RaizBlanca_B",-25),
                (802,310,-.02f,"CascadaEscalonada_A",0),(1320,839,-2.1f,"CascadaEscalonada_A",0)})
            {
                var item=SubPlace(group,p.piece,p.x,p.y,p.h,p.angle);
                if(p.piece=="CascadaEscalonada_A")
                {
                    if(p.x==802)item.transform.localScale=Vector3.one*.53f;
                    else
                    {
                        var pose=SubEasternFallsPose();
                        item.transform.SetPositionAndRotation(pose.position,pose.rotation);
                    }
                }
            }
            var rng=new System.Random(11043);
            (int x,int y,float h)[] ledges={(64,542,.55f),(87,943,0),(228,637,0),(793,710,0),(965,680,0),(1107,402,1.4f),
                (851,380,1.4f),(550,477,.55f),(1350,220,3.6f),(1470,636,1.4f),(1494,839,0),(505,563,.55f)};
            // El modelo entero es una pared de la bóveda. En las riberas sólo asoma
            // la parte superior de los estratos, por debajo de la calle contigua.
            foreach(var crown in new (int x,int y,float h)[]{(44,489,.54f),(191,617,0),(425,549,.10f),
                (845,659,-.18f),(940,650,.14f),(997,688,-.34f),(807,367,.67f),(1136,348,1.0f),
                (1171,228,2.15f),(82,937,.1f),(1308,866,-1.45f),(1488,791,-.71f)})
            {
                var rock=SubPlace(group,"RocaCavernosa_A",crown.x,crown.y,crown.h,rng.Next(360));
                var b=rock.GetComponent<MeshFilter>().sharedMesh.bounds;
                rock.transform.position-=Vector3.up*b.max.y;
            }
            foreach(var crest in new (int x,int y,float h)[]{(81,162,3.6f),(40,283,2.2f),(48,783,-.1f),
                (1710,607,.5f),(1511,967,-1.6f),(1010,206,2.2f),(1117,73,3.6f),(727,37,3.8f)})
            {
                var rock=SubPlace(group,"RocaCavernosa_A",crest.x,crest.y,crest.h,rng.Next(360));
                if(crest.x==1117)rock.name="RocaCavernosa_A (1)";
            }
            SubPlace(group,"SetaBioluminiscente_A",162,994,0);
            SubPlace(group,"SetaBioluminiscente_B",1438,793,-.8f);
            foreach(var p in ledges)
            {
                for(int i=0;i<4;i++)
                {
                    var mushroom=SubPlace(group,i%3==0?"SetaBioluminiscente_A":"SetaBioluminiscente_B",
                        p.x+rng.Next(-24,24),p.y+rng.Next(-8,10),p.h,rng.Next(360));
                    mushroom.transform.localScale=Vector3.one*(.30f+.29f*(float)rng.NextDouble());
                }
            }
        }
    }
}
