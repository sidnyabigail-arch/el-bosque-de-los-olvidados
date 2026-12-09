using ElBosque.Audio;
using ElBosque.Combat;
using ElBosque.Core;
using ElBosque.Player;
using ElBosque.UI;
using UnityEngine;

namespace ElBosque.Mission
{
    public sealed class HeartClearing : MonoBehaviour
    {
        [SerializeField] HeartJourney journey;
        [SerializeField] CatMotor cat;
        [SerializeField] SoporteConservador conductor;
        [SerializeField] AtaquesConservador roots;
        [SerializeField] GameObject lamp;
        [SerializeField] Transform safeEdge;
        [SerializeField] int number;
        Health health;
        float cooldown;
        int pattern;
        bool active;
        void Start()
        {
            health=cat.GetComponent<Health>();
            health.Died+=Retreat;
            conductor.Restauracion+=Release;
            conductor.Reiniciar(false);
            if(lamp)lamp.SetActive(GameState.HasFlag("corazon.refugio."+number));
        }
        void OnDestroy()
        {
            if(health)health.Died-=Retreat;
            if(conductor)conductor.Restauracion-=Release;
        }
        public void LightRefuge() { if(lamp)lamp.SetActive(true); }
        public void Begin()
        {
            if(active)return;
            if(GameState.HasFlag("corazon.claro_seguro."+number))return;
            active=true;pattern=0;cooldown=.85f;conductor.Reiniciar(true);conductor.Proteger(true,false);
            Messages.Show("La tierra se marca antes de abrirse la raíz. Cerca del farol hay suelo firme.");
        }
        void Update()
        {
            if(!active || Time.deltaTime<=0)return;
            if(Vector3.Distance(cat.transform.position,transform.position)>9.5f){Stop();return;}
            if(roots.Ocupado){conductor.Proteger(true,false);return;}
            cooldown-=Time.deltaTime;
            if(cooldown>0)
            {
                conductor.Proteger(true,true);
                return;
            }
            bool sweep=number==1 && pattern++%2==1;
            Vector3 direction=Vector3.ProjectOnPlane(cat.transform.position-transform.position,Vector3.up).normalized;
            roots.Ordenar(sweep?AtaquesConservador.Patron.Cerco:AtaquesConservador.Patron.Barrido,
                         cat.transform.position,direction.sqrMagnitude>.01f?direction:transform.forward,0);
            cooldown=GameState.HasFlag("corazon.refugio."+number)?4.8f:3.65f;
        }
        void Release()
        {
            if(!active)return;
            active=false;roots.Cancelar();journey.Secured(number);
        }
        void Stop(){active=false;roots.Cancelar();conductor.Reiniciar(false);}
        void Retreat()
        {
            if(!active)return;
            Stop();health.Restore();cat.Teleport(safeEdge.position,safeEdge.rotation);
            Messages.Show("Estás de vuelta al abrigo del camino. El refugio sigue aquí.");
        }
    }
}
