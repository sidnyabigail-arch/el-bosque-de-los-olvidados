using UnityEngine;
using static ElBosque.Ambient.VidaAmbiental;

namespace ElBosque.Ambient
{
    public sealed partial class FaunaDeAguaYAire
    {
        // Cuatro corredores comprobados contra las cornisas, postes y árboles. El segundo cruza
        // la cascada a la vista del puente y luego gana altura hasta el otro lado de la garganta.
        static readonly Vector3[][] Corredores = {
            new[] { new Vector3(2,6.4f,11), new Vector3(6,6.5f,15), new Vector3(10,7.1f,20), new Vector3(9,8.8f,24), new Vector3(4,8.44f,24), new Vector3(-1,7.54f,19), new Vector3(-2,7,14) },
            new[] { new Vector3(11.25f,4.68f,29.5f), new Vector3(15.1f,6.34f,30.4f), new Vector3(19.8f,8.61f,32), new Vector3(24.5f,10.97f,30), new Vector3(26,12,24), new Vector3(21,11,20.7f), new Vector3(15,8.2f,20.7f), new Vector3(9.5f,6.6f,24.4f) },
            new[] { new Vector3(3,7.4f,40), new Vector3(6,7,39), new Vector3(11,8.12f,40), new Vector3(15.3f,13.22f,42.2f), new Vector3(16,14.12f,47), new Vector3(11,11.96f,49), new Vector3(3.8f,10.96f,48), new Vector3(-1.4f,9.69f,45) },
            new[] { new Vector3(-3,7.49f,-14), new Vector3(.5f,5.8f,-11), new Vector3(4.8f,6.6f,-7.5f), new Vector3(6.5f,8,-3), new Vector3(3.6f,9,-.8f), new Vector3(-2,8.8f,-2), new Vector3(-6.2f,6.6f,-7), new Vector3(-7,7.89f,-11.5f) }
        };

        void CrearHalcones(Habitat[] habitats, GameObject modelo, Material pintura)
        {
            int i=0;
            foreach (Habitat h in habitats)
                if (h.especie==Especie.Ave && i<Corredores.Length-1) PonerHalcon(modelo,pintura,i++);
            PonerHalcon(modelo,pintura,Corredores.Length-1);
        }

        void PonerHalcon(GameObject modelo, Material pintura, int i)
        {
            Animal a=Modelo(modelo,pintura,"Halcón peregrino "+(i+1));
            a.circuitoHalcon=i; a.fase=i==1 ? -1.34f : i*.86f;
            a.velocidad=.70f+i*.026f; a.nivel=i==2 ? .58f : i==0 ? .28f : .06f;
            a.escala=.87f+.066f*i; a.cuerpo.localScale=Vector3.one*a.escala;
        }

        static void Volar(Animal a,float reloj,bool reducido)
        {
            int id=a.circuitoHalcon;
            Vector3[] puntos=Corredores[id];int n=puntos.Length;
            float variable=.082f*Mathf.Sin(reloj*.62f+id), fase=Mathf.Repeat(a.fase+reloj*a.velocidad+variable,n);
            int i=(int)fase; float u=fase-i;
            Vector3 anterior=puntos[(i+n-1)%n], p=puntos[i], siguiente=puntos[(i+1)%n], fin=puntos[(i+2)%n];
            // Catmull-Rom cerrada, con tangente y aceleración continuas dentro de cada tramo.
            Vector3 b=.5f*(siguiente-anterior), c=anterior-2.5f*p+2f*siguiente-.5f*fin, d=.5f*(fin-anterior)+1.5f*(p-siguiente);
            Vector3 posicion=p+u*(b+u*(c+u*d)), rumbo=b+u*(2*c+3*u*d);
            Vector3 derecha=Vector3.Cross(Vector3.up,rumbo).normalized;
            // La segunda derivada de Catmull-Rom cambia de un tramo al siguiente. Esta
            // curvatura centrada en cada nudo comparte el mismo valor al entrar y al salir.
            Vector3 curvaEntrada=anterior-2*p+siguiente, curvaSalida=p-2*siguiente+fin;
            Vector3 giro=Vector3.LerpUnclamped(curvaEntrada,curvaSalida,u);
            float aceleracion=Vector3.Dot(derecha,giro)*a.velocidad*a.velocidad;
            float alabeo=-Mathf.Clamp(Mathf.Atan2(aceleracion,5.8f)*Mathf.Rad2Deg,-36f,36f);
            float pulso=reloj*(13.4f+.39f*id)+.19f*Mathf.Sin(reloj*2.8f+id)+id*2.16f;
            float periodo=6.3f+id*.54f;
            float etapa=Mathf.Repeat(reloj+1.32f*id,periodo);
            float batir=Mathf.SmoothStep(0,1,Mathf.InverseLerp(.05f,.36f,etapa))*(1-Mathf.SmoothStep(0,1,Mathf.InverseLerp(1.7f,2.32f,etapa)));
            float hombro=Mathf.Sin(pulso),muneca=Mathf.Sin(pulso-.85f);
            float fuerza=batir*(reducido?.40f:1);
            posicion.y+=.027f*fuerza*Mathf.Sin(pulso-.64f);
            a.cuerpo.SetPositionAndRotation(posicion,Quaternion.LookRotation(rumbo)*Quaternion.AngleAxis(alabeo,Vector3.forward));
            Poses(a,0,fuerza*Mathf.Max(0,-hombro));Poses(a,1,fuerza*Mathf.Max(0,hombro));
            Poses(a,2,1-fuerza);Poses(a,3,Mathf.Clamp01(.08f+Mathf.Abs(alabeo)*.018f+.15f*batir));
            Poses(a,4,.70f*fuerza*Mathf.Max(0,muneca));Poses(a,5,.78f*fuerza*Mathf.Max(0,-muneca));
        }
    }
}
