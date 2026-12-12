using System.Collections;
using System.Linq;
using ElBosque.Combat;
using ElBosque.Core;
using UnityEngine;

namespace ElBosque.Mission
{
    public sealed class CasaDeBrumo : HistoriasDelArchivo
    {
        protected override string Prefijo => "brumo.casa.";
        protected override string Pagina => "Una casa para quienes llegan";
        Transform casa, mesa, puerta, huesped, recuerdo, cama, reparacion, carpintero, pan, muestraMesa, muestraPuerta;
        Animator animaHuesped;
        bool Edificada => Tiene("mesa") || Tiene("puerta");

        protected override void Montar(bool archivo)
        {
            if (archivo)
            {
                var ruina = Grupo(mundo,"Ensamble de la carpintería",new Vector3(.18f,1.4f,8.65f));
                Pieza(ruina,"Pie de la jamba",new Vector3(0,.38f,0),new Vector3(.19f,.76f,.19f),madera);
                Pieza(ruina,"Espiga marcada",new Vector3(.11f,.6f,0),new Vector3(.27f,.12f,.16f),claro);
                Puesto(ruina,"huella","Examinar el ensamble marcado por Brumo",Vector3.up*.59f);
                var planos=Grupo(mundo,"Dos plantas superpuestas",new Vector3(3.22f,1.4f,7.55f));
                Pieza(planos,"Cajón del delineante",Vector3.up*.2f,new Vector3(.68f,.4f,.45f),madera);
                Pieza(planos,"Planta antigua",Vector3.up*.415f,new Vector3(.58f,.02f,.33f),claro,9);
                Puesto(planos,"planos","Calcar la planta bajo la corrección",Vector3.up*.43f,.9f);
                Puesto(mundo,"registro","Cotejar el registro protegido",new Vector3(5.72f,1.98f,9.98f));
                return;
            }
            var solar=mundo.Find("Aldea/Solar del refugio");
            if(!solar)return;
            var testigo=mundo.GetComponentsInChildren<Transform>(true).FirstOrDefault(t=>t.name=="Brumo del solar");
            var visual=testigo?testigo.Find("Visual"):null;
            if(visual)
            {
                carpintero=Instantiate(visual,solar,false);
                carpintero.name="Brumo en la obra";
                carpintero.SetLocalPositionAndRotation(new Vector3(-1.7f,0,-1.4f),Quaternion.Euler(0,65,0));
            }
            casa=Grupo(solar,"Casa de viajeros",Vector3.zero);
            ConstruirArmazon();
            mesa=Pieza(casa,"Mesa de familia",new Vector3(-1.03f,.48f,.86f),new Vector3(.95f,.12f,.55f),madera);
            puerta=Pieza(casa,"Rampa del umbral",new Vector3(.45f,.035f,-.96f),new Vector3(1.34f,.065f,.72f),madera);
            cama=Pieza(casa,"Catre con manta limpia",new Vector3(1.08f,.28f,.5f),new Vector3(.73f,.19f,1.33f),claro);
            recuerdo=Pieza(casa,"Pequeña escuadra familiar",new Vector3(-1.55f,1.03f,1.22f),new Vector3(.29f,.17f,.08f),metal,-12);
            huesped=Grupo(casa,"Primera viajera",new Vector3(-1.1f,0,-2.08f));
            var farol=Grupo(casa,"Lámpara de bienvenida",new Vector3(-1.64f,1.43f,-.97f));
            Pieza(farol,"Jaula de bronce",Vector3.zero,new Vector3(.13f,.21f,.12f),metal);
            var luz=farol.gameObject.AddComponent<Light>();luz.type=LightType.Point;
            luz.color=new Color(1,.75f,.48f);luz.range=4.3f;luz.intensity=3.1f;
            var vecina=mundo.GetComponentsInChildren<Transform>(true).FirstOrDefault(t=>t.name=="Mora del solar");
            var figura=vecina?vecina.Find("Visual"):null;
            if(figura)
            {
                // Visual contiene solo el FBX y su Animator; el Talker y los colisionadores son del padre.
                var modelo=Instantiate(figura,huesped,false);
                modelo.localRotation=Quaternion.Euler(0,158,0);
                modelo.name="Sila, zorro de los caminos altos";
                animaHuesped=modelo.GetComponent<Animator>();
                foreach(var r in modelo.GetComponentsInChildren<Renderer>(true))
                {
                    var slots=r.sharedMaterials;
                    for(int n=0;n<slots.Length;n++)
                    {
                        string mat=slots[n]?slots[n].name.ToLowerInvariant():"";
                        Color color;
                        if(mat.Contains("panuelo"))color=new Color(.34f,.28f,.56f);
                        else if(mat.Contains("chaleco"))color=new Color(.19f,.39f,.38f);
                        else if(mat.Contains("pelajeclaro"))color=new Color(.9f,.81f,.66f);
                        else if(mat.Contains("pelajeoscuro"))color=new Color(.31f,.23f,.2f);
                        else if(mat.Contains("pelaje"))color=new Color(.64f,.55f,.44f);
                        else continue;
                        var melena=new MaterialPropertyBlock();
                        melena.SetColor("_BaseColor",color.linear);r.SetPropertyBlock(melena,n);
                    }
                }
                var mano=animaHuesped&&animaHuesped.isHuman?animaHuesped.GetBoneTransform(HumanBodyBones.RightHand):null;
                pan=Grupo(mano?mano:huesped,"Hogaza de ciruelas",mano?new Vector3(.012f,.015f,.02f):new Vector3(.14f,.54f,-.18f));
                var hogaza=GameObject.CreatePrimitive(PrimitiveType.Sphere);hogaza.transform.SetParent(pan,false);
                hogaza.transform.localScale=new Vector3(.16f,.085f,.105f);
                hogaza.GetComponent<Collider>().enabled=false;if(madera)hogaza.GetComponent<Renderer>().sharedMaterial=madera;
                for(int n=-1;n<=1;n++)Pieza(pan,"Corte de la corteza",new Vector3(n*.032f,.039f,0),new Vector3(.008f,.006f,.053f),claro,18);
            }
            reparacion=Grupo(solar,"Reparación comunitaria del banco del camino",new Vector3(2.36f,0,-1.48f));
            foreach(float x in new[]{-.42f,.42f})Pieza(reparacion,"Apoyo",new Vector3(x,.2f,0),new Vector3(.14f,.4f,.34f),madera);
            Pieza(reparacion,"Banco reparado",Vector3.up*.42f,new Vector3(1.17f,.12f,.43f),madera);
            muestraMesa=Pieza(solar,"Plantilla de ensamble de la mesa",new Vector3(-2.1f,.34f,-1.55f),new Vector3(.56f,.16f,.34f),madera);
            muestraPuerta=Pieza(solar,"Plantilla de ensamble del umbral",new Vector3(1.76f,.34f,-1.67f),new Vector3(.66f,.12f,.29f),madera);
            Puesto(solar,"banco","Consultar con Brumo el plano del solar",new Vector3(0,.52f,-1.55f));
            Puesto(solar,"mesa","Conservar la mesa de familia",new Vector3(-2.10f,.50f,-1.73f),1);
            Puesto(solar,"puerta","Adaptar el umbral para viajeros",new Vector3(1.76f,.49f,-1.84f),1);
            Puesto(solar,"huesped","Compartir el primer pan con la viajera",new Vector3(-1.1f,.65f,-2.15f));
            Puesto(solar,"recuerdo","Colgar la escuadra junto al catre",new Vector3(-1.45f,.9f,1.16f),.8f);
            Puesto(solar,"descanso","Descansar en la casa de viajeros",new Vector3(1.05f,.42f,.55f));
            if (!mundo.TryGetComponent<AjuarDeValdara>(out _)) mundo.gameObject.AddComponent<AjuarDeValdara>();
        }
        void ConstruirArmazon()
        {
            var baseOriginal=mundo.GetComponentsInChildren<Transform>(true).FirstOrDefault(t=>t.name=="Cobertizo que no encaja");
            if(!baseOriginal)return;
            var escala=Grupo(casa,"Maderas de Valdara",Vector3.zero);
            var partes=Grupo(escala,"Ensamble y tejuelas",Vector3.zero);
            foreach(var f in baseOriginal.GetComponentsInChildren<MeshFilter>(true))
            {
                if(f.name!="Estructura"&&!f.name.StartsWith("Tejado_")&&f.name!="Cumbrera")continue;
                var r=f.GetComponent<MeshRenderer>();
                if(!r||!f.sharedMesh)continue;
                var o=Grupo(partes,f.name,baseOriginal.InverseTransformPoint(f.transform.position));
                o.localRotation=Quaternion.Inverse(baseOriginal.rotation)*f.transform.rotation;
                o.localScale=f.transform.localScale;
                o.gameObject.AddComponent<MeshFilter>().sharedMesh=f.sharedMesh;
                o.gameObject.AddComponent<MeshRenderer>().sharedMaterials=r.sharedMaterials;
            }
            var visibles=partes.GetComponentsInChildren<MeshRenderer>(true);
            if(visibles.Length==0)return;
            var limites=visibles[0].bounds;
            foreach(var r in visibles)limites.Encapsulate(r.bounds);
            Vector3 centro=casa.InverseTransformPoint(new Vector3(limites.center.x,limites.min.y,limites.center.z));
            partes.localPosition=-centro;
            escala.localScale=new Vector3(3.6f/limites.size.x,2.3f/limites.size.y,2.65f/limites.size.z);
            escala.localPosition=new Vector3(0,0,.25f);
        }
        protected override void Refrescar()
        {
            if(!casa)return;
            if(carpintero)carpintero.gameObject.SetActive(Tiene("registro")&&!Tiene("recuerdo"));
            muestraMesa.gameObject.SetActive(Tiene("banco")&&!Edificada);
            muestraPuerta.gameObject.SetActive(Tiene("banco")&&!Edificada);
            casa.gameObject.SetActive(Edificada);
            mesa.gameObject.SetActive(Tiene("mesa"));puerta.gameObject.SetActive(Tiene("puerta"));
            huesped.gameObject.SetActive(!Tiene("recuerdo"));recuerdo.gameObject.SetActive(Tiene("recuerdo"));
            reparacion.gameObject.SetActive(Tiene("recuerdo"));
        }
        IEnumerator ColgarEscuadra()
        {
            if(!carpintero||GameSettings.ReducedMotion)yield break;
            carpintero.localPosition=new Vector3(-1.23f,0,.68f);
            carpintero.localRotation=Quaternion.Euler(0,-32,0);
            carpintero.gameObject.SetActive(true);
            Vector3 encajada=recuerdo.localPosition;
            Vector3 mano=encajada+new Vector3(.23f,-.45f,-.32f);
            for(float t=0;t<1;t+=Time.deltaTime/.95f)
            {
                recuerdo.localPosition=Vector3.Lerp(mano,encajada,Mathf.SmoothStep(0,1,t));
                yield return null;
            }
            recuerdo.localPosition=encajada;
            yield return new WaitForSeconds(2.4f);
            carpintero.gameObject.SetActive(false);
        }
        protected override bool Disponible(string id) => id switch {
            "huella"=>!Tiene(id),"planos"=>Tiene("huella")&&!Tiene(id),"registro"=>Tiene("planos")&&!Tiene(id),
            "banco"=>Tiene("registro")&&!Tiene(id),"mesa" or "puerta"=>Tiene("banco")&&!Edificada,
            "huesped"=>Edificada&&!Tiene(id),"recuerdo"=>Tiene("huesped")&&!Tiene(id),"descanso"=>Tiene("recuerdo"),_=>false};
        protected override void Usar(string id)
        {
            switch(id)
            {
                case "huella": Hablar("Anotación de Brumo","Dos cuñas cruzadas. Mi madre me enseñó este ensamble. Si encuentras la planta anterior a la tinta roja, ¿me la traes?",()=>Marcar(id,"Busca los planos al pie de la fachada del refugio oriental."),true);break;
                case "planos":Marcar(id,"La planta a carbón lleva la misma espiga. La tinta roja añadió habitaciones años después. Comprueba los nombres en la mesa de registros de la terraza.");break;
                case "registro":Marcar(id,"El registro protegido fecha las muertes de la familia antes de la corrupción. Lleva la copia al solar del refugio en Valdara.");break;
                case "banco":Hablar("Brumo","Aquí están sus nombres. Los echo de menos. Quiero que esta casa reciba viajeros. ¿Guardamos la mesa de mi madre o ensanchamos la puerta para los carros?",()=>Marcar(id,"Elige en el solar dónde trabajar: en la entrada están la plantilla de la mesa y el modelo de umbral ancho."));break;
                case "mesa":case "puerta":Marcar(id,"La casa tiene techo. Una viajera ha llegado con pan para compartir.");Plano(id,casa,"Brumo encaja la última viga. Se oye un bastón en la entrada.");break;
                case "huesped":if(animaHuesped)animaHuesped.CrossFade("Senalar",.12f);Hablar("Sila","Traigo pan de ciruelas. Nunca lo había partido bajo este techo. Mañana recordaré esta mesa y a quienes comieron conmigo.",()=>{Marcar(id,"Sila repartió pan de ciruelas bajo este techo por primera vez. Brumo busca un sitio para su escuadra familiar.");GardenFountainLoop.ShowLandmark(gameObject,gato,Prefijo+"pan_compartido",huesped,new Vector3(1.8f,1.28f,-2.37f),Vector3.up*.7f,"Sila ofrece la primera rebanada a Brumo y se guarda otra para el camino.");});break;
                case "recuerdo":Marcar(id,"Brumo deja la habitación dispuesta para la próxima visita y su cuadrilla recompone el banco del camino.");StartCoroutine(ColgarEscuadra());Plano(id,recuerdo,"Brumo cuelga la escuadra de su madre. Hay otra manta doblada en el catre.");break;
                case "descanso":gato?.GetComponent<Health>()?.Restore();ElBosque.UI.Messages.Show("La manta está tibia. Recuperaste tus corazones.");break;
            }
        }
    }
}
