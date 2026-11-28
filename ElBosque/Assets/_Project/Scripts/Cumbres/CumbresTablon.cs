using ElBosque.Core;
using ElBosque.Resonance;
using ElBosque.UI;
using UnityEngine;

namespace ElBosque.Regiones.Cumbres
{
    public sealed class CumbresTablon : MonoBehaviour, IResonant
    {
        [SerializeField] CumbresRecorrido recorrido;
        Renderer[] superficies;
        MaterialPropertyBlock[] originales;
        float restante;
        public void Configurar(CumbresRecorrido ruta) { recorrido = ruta; }
        void Awake()
        {
            superficies=GetComponentsInChildren<Renderer>(true);
            originales=new MaterialPropertyBlock[superficies.Length];
            for (int i=0;i<superficies.Length;i++)
            {
                originales[i]=new MaterialPropertyBlock();
                superficies[i].GetPropertyBlock(originales[i]);
            }
        }
        void OnEnable() => Resonants.Register(this);
        void OnDisable()
        {
            Resonants.Unregister(this);
            if(restante>0f) Restaurar();
        }
        public float ResonanceDistance(Vector3 origen)
        {
            float min=Vector3.Distance(origen,transform.position);
            foreach (var r in superficies) min=Mathf.Min(min,Vector3.Distance(origen,r.bounds.ClosestPoint(origen)));
            return min;
        }
        public void Resonate(ResonancePulse pulso)
        {
            if (!recorrido || !recorrido.EsCampanilla(pulso)) return;
            var luz=new MaterialPropertyBlock();
            for(int i=0;i<superficies.Length;i++)
            {
                superficies[i].GetPropertyBlock(luz);
                luz.SetColor("_BaseColor",new Color(.72f,.62f,1f,.65f));
                luz.SetColor("_Color",new Color(.72f,.62f,1f,.65f));
                luz.SetColor("_EmissionColor",new Color(.48f,.32f,.9f));
                superficies[i].SetPropertyBlock(luz);
            }
            restante=3.8f;
            if (GameState.TryConsume("cumbres.c08.tablas_vistas"))
                Notebook.NotePlace("Cornisa de los ecos","Los dos tablones violetas responden al pulso. Son ecos sin apoyo. Las ménsulas de madera sí sostienen peso.");
            Messages.Show("El tablón tiembla con el pulso. Es un eco; busca la madera sobre ménsulas.");
        }
        void Update()
        {
            if(restante<=0f) return;
            restante-=Time.deltaTime;
            if(restante<=0f) Restaurar();
        }
        void Restaurar()
        {
            for(int i=0;i<superficies.Length;i++) superficies[i].SetPropertyBlock(originales[i].isEmpty?null:originales[i]);
            restante=0f;
        }
    }
}
