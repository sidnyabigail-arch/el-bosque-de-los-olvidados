#if UNITY_EDITOR
using System;
using System.Collections;
using System.Collections.Generic;
using System.Linq;
using System.IO;
using System.Reflection;
using ElBosque.Core;
using ElBosque.Interaction;
using ElBosque.Mission;
using ElBosque.Player;
using UnityEngine;
using UnityEngine.SceneManagement;
using Obj=UnityEngine.Object;
namespace ElBosque.DevTools
{
    public static class TimoMaintenanceCheck
    {
        const string Reward="timo.maquina.mantenimiento";
        static string Pantano => Path.Combine(Application.dataPath,"../PruebasPlaza/Partidas/PantanoOlvido.json");
        static T Field<T>(object obj,string name) => (T)obj.GetType().GetField(name,BindingFlags.Instance|BindingFlags.NonPublic).GetValue(obj);

        public static IEnumerator Run(Action<bool,string> check)
        {
            var bridge=Obj.FindAnyObjectByType<RecuperarPasarela>(FindObjectsInactive.Include);
            check(bridge,"Pasarela real en Valdara");
            if(!bridge) yield break;
            var rope=Field<ItemDefinition>(bridge,"cuerda");
            var events=new List<string>();var flags=new List<string>();var keys=new List<string>();var values=new List<float>();
            GameState.Export(events,flags,keys,values);
            foreach(int trial in new[]{0,1,2})
            {
                bool rewarded=trial!=0;
                GameState.Import(events.Where(e=>e!=RecuperarPasarela.Hito),flags.Where(f=>f!=RecuperarPasarela.Hito),keys,values);
                GameState.TryConsume("ancla/amanecer");
                GameState.SetFlag("ancla/eleccion/valdara.ancla_deposito");
                GameState.SetFlag("molino_restaurado");
                GameState.SetFlag(Reward,rewarded);
                if(Inventory.Count(rope)>0)Inventory.TryRemove(rope,Inventory.Count(rope));
                check(bridge.GetAvailability(null,out _)==(rewarded?Availability.Ready:Availability.Blocked),"Pasarela sin cuerda, recompensa="+rewarded);
                if(trial!=1)Inventory.Add(rope,1);
                int before=Inventory.Count(rope);
                bridge.Interact(null);
                check(GameState.Reached(RecuperarPasarela.Hito) && Inventory.Count(rope)==before-(rewarded?0:1),
                    "Gancho aplicado, recompensa="+rewarded+" · cuerda "+before+" → "+Inventory.Count(rope));
            }
            var db=Resources.FindObjectsOfTypeAll<GameDatabase>().First(x=>x.name=="GameDatabase");
            bool load=SaveSystem.LoadFile(Pantano,"PantanoOlvido",db);
            check(load,"Cargar plantilla Pantano para el ensayo situado");
            if(!load)yield break;
            float deadline=Time.realtimeSinceStartup+55;
            while(SceneManager.GetActiveScene().name!="PantanoOlvido" && Time.realtimeSinceStartup<deadline)yield return null;
            for(int i=0;i<10;i++)yield return null;
            var swamp=Obj.FindAnyObjectByType<SwampInvestigation>();
            var pipe=Obj.FindObjectsByType<SwampChorusPipe>(FindObjectsInactive.Include).FirstOrDefault(p=>p.gameObject.activeInHierarchy&&!p.Broken);
            check(swamp && pipe,"Conducto y gestor reales cargados en el Pantano");
            if(!swamp || !pipe)yield break;
            var light=Field<GameObject>(swamp,"portableLamp").GetComponent<Light>();
            var warning=Field<Transform>(pipe,"warning").gameObject;
            var cat=Field<CatMotor>(pipe,"cat");
            GameState.SetFlag(SwampInvestigation.Recording);
            GameState.SetFlag(SwampInvestigation.Lamp);
            var origin=pipe.transform.position+Vector3.right*1.9f;
            cat.Teleport(origin+Vector3.up*.04f,Quaternion.identity);
            float baseline=0;
            foreach(bool rewarded in new[]{false,true})
            {
                GameState.SetFlag(Reward,rewarded);
                for(int i=0;i<4;i++)yield return null;
                if(!rewarded)baseline=light.range;
                check(light && light.type==LightType.Point && light.isActiveAndEnabled && baseline>0 &&
                    Mathf.Abs(light.range-baseline*(rewarded?1.8f:1f))<.01f,"Radio real de luz "+light.range+" m, recompensa="+rewarded);
                float limit=Time.time+12;
                while(warning.activeInHierarchy && Time.time<limit)yield return null;
                while(!warning.activeInHierarchy && Time.time<limit)yield return null;
                bool began=warning.activeInHierarchy;
                float start=Time.time,tolerance=Time.deltaTime;
                while(warning.activeInHierarchy && Time.time<limit){tolerance=Mathf.Max(tolerance,Time.deltaTime);yield return null;}
                float duration=Time.time-start;
                check(began && !warning.activeInHierarchy && Mathf.Abs(duration-(rewarded?1.65f:.9f))<Mathf.Max(.08f,tolerance+.025f),
                    "Duración visible del aviso "+duration.ToString("F3")+" s, recompensa="+rewarded);
            }
        }
    }
}
#endif
