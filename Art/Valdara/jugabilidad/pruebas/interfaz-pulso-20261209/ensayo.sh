#!/usr/bin/env bash
source /home/usuario/Projects/Game/tools/luz/lib.sh
luz_pasos(){
 evl 'var d=UnityEngine.Object.FindFirstObjectByType<ElBosque.Cameras.CameraDirector>(); return "inicio modo="+d.Target+" zona="+(d.Zone?d.Zone.ZoneId:"ninguna");' 30
 evl 'var d=UnityEngine.Object.FindFirstObjectByType<ElBosque.Cameras.CameraDirector>(); var p=UnityEngine.Object.FindFirstObjectByType<ElBosque.Player.CatMotor>(); var g=new UnityEngine.GameObject("zona temporal prueba"); g.transform.position=p.transform.position; var b=g.AddComponent<UnityEngine.BoxCollider>(); b.size=new UnityEngine.Vector3(8,8,8); var z=g.AddComponent<ElBosque.Cameras.CameraZone>(); typeof(ElBosque.Cameras.CameraZone).GetField("allowTerResonance",System.Reflection.BindingFlags.Instance|System.Reflection.BindingFlags.NonPublic).SetValue(z,true); typeof(ElBosque.Cameras.CameraDirector).GetField("zone",System.Reflection.BindingFlags.Instance|System.Reflection.BindingFlags.NonPublic).SetValue(d,z); return "zona instalada";' 30
 sleep 4
 evl 'var d=UnityEngine.Object.FindFirstObjectByType<ElBosque.Cameras.CameraDirector>(); return "TER="+d.Target+" estable="+d.IsCameraSafe+" permiso="+d.AllowTerResonance;' 30
 evl 'var k=UnityEngine.InputSystem.Keyboard.current; UnityEngine.InputSystem.InputSystem.QueueStateEvent(k,new UnityEngine.InputSystem.LowLevel.KeyboardState(UnityEngine.InputSystem.Key.R)); return "R pulsada";' 30
 sleep 1
 evl 'var k=UnityEngine.InputSystem.Keyboard.current; UnityEngine.InputSystem.InputSystem.QueueStateEvent(k,new UnityEngine.InputSystem.LowLevel.KeyboardState()); var p=UnityEngine.Object.FindFirstObjectByType<ElBosque.Resonance.ResonancePulse>(); return "pulsos="+p.PulsesFired+" cooldown="+p.CooldownRemaining;' 30
 sleep 1
 evl 'var d=UnityEngine.Object.FindFirstObjectByType<ElBosque.Cameras.CameraDirector>(); typeof(ElBosque.Cameras.CameraZone).GetField("allowTerResonance",System.Reflection.BindingFlags.Instance|System.Reflection.BindingFlags.NonPublic).SetValue(d.Zone,false); var p=UnityEngine.Object.FindFirstObjectByType<ElBosque.Resonance.ResonancePulse>(); typeof(ElBosque.Resonance.ResonancePulse).GetField("readyAt",System.Reflection.BindingFlags.Instance|System.Reflection.BindingFlags.NonPublic).SetValue(p,0f); return "sin permiso="+d.AllowTerResonance;' 30
 evl 'var k=UnityEngine.InputSystem.Keyboard.current; UnityEngine.InputSystem.InputSystem.QueueStateEvent(k,new UnityEngine.InputSystem.LowLevel.KeyboardState(UnityEngine.InputSystem.Key.R)); return "R sin permiso";' 30
 sleep 1
 evl 'var k=UnityEngine.InputSystem.Keyboard.current; UnityEngine.InputSystem.InputSystem.QueueStateEvent(k,new UnityEngine.InputSystem.LowLevel.KeyboardState()); var p=UnityEngine.Object.FindFirstObjectByType<ElBosque.Resonance.ResonancePulse>(); return "pulsos tras bloqueo="+p.PulsesFired;' 30
 evl 'var d=UnityEngine.Object.FindFirstObjectByType<ElBosque.Cameras.CameraDirector>(); typeof(ElBosque.Cameras.CameraZone).GetField("allowTerResonance",System.Reflection.BindingFlags.Instance|System.Reflection.BindingFlags.NonPublic).SetValue(d.Zone,true); var gp=UnityEngine.InputSystem.InputSystem.AddDevice<UnityEngine.InputSystem.Gamepad>(); UnityEngine.InputSystem.InputSystem.QueueStateEvent(gp,new UnityEngine.InputSystem.LowLevel.GamepadState().WithButton(UnityEngine.InputSystem.LowLevel.GamepadButton.North)); return "mando norte";' 30
 sleep 1
 evl 'var gp=UnityEngine.InputSystem.Gamepad.current; UnityEngine.InputSystem.InputSystem.QueueStateEvent(gp,new UnityEngine.InputSystem.LowLevel.GamepadState()); var p=UnityEngine.Object.FindFirstObjectByType<ElBosque.Resonance.ResonancePulse>(); return "pulsos tras mando="+p.PulsesFired;' 30
 sleep 1
 evl 'var n=UnityEngine.Object.FindFirstObjectByType<ElBosque.Mission.NightSequence>(); var w=(UnityEngine.Transform)typeof(ElBosque.Mission.NightSequence).GetField("wakePoint",System.Reflection.BindingFlags.Instance|System.Reflection.BindingFlags.NonPublic).GetValue(n); var door=w.parent.Find("Puerta").GetComponent<ElBosque.Interaction.Door>(); if(!door.IsOpen)door.Interact(null); return "puerta abierta="+door.IsOpen+" id="+door.PersistentId;' 30
 sleep 1
 evl 'var n=UnityEngine.Object.FindFirstObjectByType<ElBosque.Mission.NightSequence>(); var w=(UnityEngine.Transform)typeof(ElBosque.Mission.NightSequence).GetField("wakePoint",System.Reflection.BindingFlags.Instance|System.Reflection.BindingFlags.NonPublic).GetValue(n); var door=w.parent.Find("Puerta").GetComponent<ElBosque.Interaction.Door>(); typeof(ElBosque.Mission.NightSequence).GetMethod("BeginNight",System.Reflection.BindingFlags.Instance|System.Reflection.BindingFlags.NonPublic).Invoke(n,null); var save=UnityEngine.Object.FindFirstObjectByType<ElBosque.Core.SaveSystem>(); return "tras dormir abierta="+door.IsOpen+" guardado="+save.LastLabel+" archivo="+save.FilePath;' 30
 sleep 2
 evl 'var n=UnityEngine.Object.FindFirstObjectByType<ElBosque.Mission.NightSequence>(); var cut=(ElBosque.Mission.Cutscene)typeof(ElBosque.Mission.NightSequence).GetField("sleepCutscene",System.Reflection.BindingFlags.Instance|System.Reflection.BindingFlags.NonPublic).GetValue(n); cut.Resolve(); var w=(UnityEngine.Transform)typeof(ElBosque.Mission.NightSequence).GetField("wakePoint",System.Reflection.BindingFlags.Instance|System.Reflection.BindingFlags.NonPublic).GetValue(n); var door=w.parent.Find("Puerta").GetComponent<ElBosque.Interaction.Door>(); door.Interact(null); return "tras despertar abrir="+door.IsOpen;' 30
 sleep 2
 return 0
}
toma valdara /tmp/retratos-prueba/in /tmp/retratos-prueba/out 1 0 0 0
