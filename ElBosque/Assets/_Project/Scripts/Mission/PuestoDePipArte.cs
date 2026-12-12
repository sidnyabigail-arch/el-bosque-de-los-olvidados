using UnityEngine;

namespace ElBosque.Mission
{
    /// <summary>Mostrador, macetas y marcas de Pip, con las mallas y los materiales del mobiliario de Valdara.</summary>
    public static class PuestoDePipArte
    {
        public enum Estado { Roto, Arreglado, Montado }

        // Patio de Pip: interior de la valla occidental, al norte de la entrada (19,6; -3,5).
        public static Vector3 PuestoViejo => new Vector3(22.2f,.018f,.7f);
        public static float GiroPuestoViejo => 170f;

        public static readonly (Vector3 posicion, float giroY, string nombre)[] Lugares =
        {
            (new Vector3(4.45f,.018f,-.65f), 235f, "Junto al pozo"),
            (new Vector3(-6.1f,.018f,4.05f), 120f, "Al lado del mercado")
        };

        static Transform Grupo(string nombre, Transform padre)
        {
            var t = new GameObject(nombre).transform;
            t.SetParent(padre,false);
            return t;
        }

        // El constructor Kit de Valdara pone la malla y sus materiales directamente en el objeto con este nombre.
        // Copiar solo el dibujo evita arrastrar interacciones o colisiones de la pieza original.
        static Transform Pieza(Transform padre,string modelo,string nombre,Vector3 posicion,Vector3 escala,Vector3 giro)
        {
            var original = GameObject.Find(modelo);
            if (!original || !original.TryGetComponent<MeshFilter>(out var mesh) ||
                !original.TryGetComponent<MeshRenderer>(out var renderer) || !mesh.sharedMesh)
            {
                Debug.LogWarning("Puesto de Pip: falta la pieza de Valdara "+modelo);
                return null;
            }
            var t = Grupo(nombre,padre);
            t.SetLocalPositionAndRotation(posicion,Quaternion.Euler(giro));
            t.localScale = escala;
            t.gameObject.AddComponent<MeshFilter>().sharedMesh = mesh.sharedMesh;
            t.gameObject.AddComponent<MeshRenderer>().sharedMaterials = renderer.sharedMaterials;
            return t;
        }

        public static Transform Construir(Transform padre,Estado estado)
        {
            var puesto = Grupo("Puesto de flores de Pip",padre);
            bool roto = estado == Estado.Roto;
            var mesa = Pieza(puesto,"Banco","Mostrador de madera",new Vector3(0,roto ? .13f : 0,0),
                new Vector3(1.5f,1.5f,1.85f),new Vector3(0,0,roto ? -12f : 0));
            if (mesa)
            {
                var bounds = mesa.GetComponent<MeshFilter>().sharedMesh.bounds;
                var collider = mesa.gameObject.AddComponent<BoxCollider>();
                collider.center = bounds.center;
                collider.size = bounds.size;
            }
            Pieza(puesto,"Cajas","Cajas del puesto",new Vector3(-.9f,roto ? .075f : 0,-.14f),
                Vector3.one*.64f,new Vector3(0,roto ? -32f : -8f,roto ? 13f : 0));
            Pieza(puesto,"Maceta","Bote de barro",roto ? new Vector3(.56f,.155f,.37f) : new Vector3(-.47f,.63f,0),
                Vector3.one,new Vector3(0,16f,roto ? 78f : 0));
            Pieza(puesto,"Maceta","Segundo bote",roto ? new Vector3(-.48f,.13f,.40f) : new Vector3(.47f,.63f,0),
                Vector3.one*.82f,new Vector3(0,50f,roto ? -65f : 0));
            if(estado != Estado.Montado) return puesto;

            var ramo = Grupo("Ramo de Pip",puesto);
            ramo.localPosition = new Vector3(0,.63f,.025f);
            Pieza(ramo,"Flores_Violetas","Flores violetas",new Vector3(-.07f,.06f,0),
                new Vector3(.61f,1.32f,.65f),new Vector3(0,45f,0));
            Pieza(ramo,"Flores_Blancas","Flores blancas",new Vector3(.07f,.065f,.02f),
                new Vector3(.62f,1.4f,.63f),new Vector3(0,-15f,0));
            CintaNueva(ramo);
            return puesto;
        }

        static void CintaNueva(Transform ramo)
        {
            // Una cinta color miel con dos lazadas y dos cabos; usa el material de latón del aparato del taller.
            var machine=GameObject.Find("Aparato de Timo");
            if (!machine) return;
            Material miel=null;
            foreach(var renderer in machine.GetComponentsInChildren<MeshRenderer>(true))
                foreach(var material in renderer.sharedMaterials)
                    if(material && material.name.Contains("Laton")) { miel=material; break; }
            if (!miel) return;
            var t=Grupo("Cinta nueva color miel",ramo);
            var cinta=t.gameObject.AddComponent<LineRenderer>();
            cinta.useWorldSpace=false;
            cinta.sharedMaterial=miel;
            cinta.generateLightingData=true;
            cinta.widthMultiplier=.031f;
            cinta.numCornerVertices=2;
            var n=new Vector3(0,.13f,.13f);
            var puntos=new[]{n+new Vector3(-.09f,-.12f,.02f),n,n+new Vector3(-.14f,.055f,0),
                n+new Vector3(-.09f,.105f,0),n,n+new Vector3(.095f,.10f,0),n+new Vector3(.14f,.045f,0),n,n+new Vector3(.07f,-.11f,.03f)};
            cinta.positionCount=puntos.Length;
            cinta.SetPositions(puntos);
        }

        public static Transform MarcaDeLugar(Transform padre,int lugar)
        {
            var marca=Grupo("Marca para el puesto de Pip",padre);
            Pieza(marca,"Cajas","Cajón para reservar el sitio",Vector3.zero,Vector3.one*.46f,Vector3.zero);
            Pieza(marca,lugar==1?"Flores_Blancas":"Flores_Violetas","Flores de muestra",new Vector3(.09f,.377f,.009f),
                Vector3.one*.55f,Vector3.zero);
            return marca;
        }
    }
}
