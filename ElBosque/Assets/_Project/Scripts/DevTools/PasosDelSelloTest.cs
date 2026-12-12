#if UNITY_EDITOR
using System;
using System.Collections;
using ElBosque.Combat;
using ElBosque.Player;
using ElBosque.Resonance;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.InputSystem.LowLevel;

namespace ElBosque.DevTools
{
    public static class PasosDelSelloTest
    {
        public static IEnumerator Recorrer(EnsayoConservador defensa,Gamepad mando,Action<bool,string> registrar)
        {
            var pasos=defensa.Pasos;
            var gato=UnityEngine.Object.FindAnyObjectByType<CatMotor>();
            if(!pasos || !pasos.Activo){registrar(pasos && pasos.Tramo==3,"Los tres apoyos se conservaron");yield break;}
            var pulso=gato.GetComponent<ResonancePulse>();
            var combate=gato.GetComponent<CatCombat>();
            void Enviar(Vector2 stick,GamepadButton? boton=null)
            {
                var state=new GamepadState{leftStick=stick};
                if(boton.HasValue)state=state.WithButton(boton.Value);
                InputSystem.QueueStateEvent(mando,state);
            }
            Vector2 Rumbo(Vector3 objetivo)
            {
                Vector3 v=Vector3.ProjectOnPlane(objetivo-gato.transform.position,Vector3.up).normalized;
                return new Vector2(Vector3.Dot(v,gato.WorldDirection(Vector2.right)),Vector3.Dot(v,gato.WorldDirection(Vector2.up)));
            }
            IEnumerator Andar(Vector3 objetivo)
            {
                float limite=Time.time+10;
                while(Time.time<limite && Vector3.ProjectOnPlane(objetivo-gato.transform.position,Vector3.up).magnitude>.24f)
                {Enviar(Rumbo(objetivo));yield return null;}
                Enviar(Vector2.zero);yield return null;
            }
            IEnumerator Pulsar(GamepadButton boton,Vector2 direccion)
            {
                float limite=Time.time+6;
                if(boton==GamepadButton.North)
                    while(Time.time<limite && (pulso.CooldownRemaining>.01f || combate.BlocksPulse))yield return null;
                Enviar(direccion,boton);yield return null;yield return null;
                Enviar(Vector2.zero);yield return null;
                for(float t=0;t<.4f;t+=Time.deltaTime)yield return null;
            }

            int inicio=pasos.Tramo;
            yield return Andar(pasos.Pie(false));
            yield return Pulsar(GamepadButton.North,Vector2.zero);
            registrar(pasos.Tramo==inicio && pasos.Errores==1,"La voz sin huella devuelve al último apoyo sin estabilizar el sector");
            for(int grado=inicio;grado<3;grado++)
            {
                if(pasos.Tramo!=grado)yield break;
                Vector3 pie=pasos.Pie(true);
                yield return Andar(pie-Vector3.forward*.22f);
                if(pasos.TieneNudo)
                {
                    int golpes=combate.SwingsConnected;
                    for(int intento=0;intento<3 && pasos.TieneNudo;intento++)
                        yield return Pulsar(GamepadButton.West,Rumbo(pasos.PuntoDeNudo));
                    registrar(!pasos.TieneNudo && combate.SwingsConnected>golpes,"Un zarpazo real libera la atadura del peldaño "+(grado+1));
                }
                yield return Andar(pie);
                yield return Pulsar(GamepadButton.North,Vector2.zero);
                registrar(pasos.Tramo==grado+1,"El pulso sobre las raíces asienta el peldaño "+(grado+1)+" · altura "+gato.transform.position.y.ToString("F2"));
            }
            registrar(!pasos.Activo && defensa.DueloDelSello && defensa.LigadurasRotas==0,"La subida devuelve el control al combate por las tres ligaduras");
        }
    }
}
#endif
