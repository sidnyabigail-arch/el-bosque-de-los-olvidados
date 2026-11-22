using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEngine;

namespace ElBosque.EditorTools
{
    public static partial class SandboxBuilder
    {
        // Anclas en las dos calles y en el interior, para comprobar también los
        // empalmes entre la arquitectura de Blender y los caminos de Unity.
        static Vector3 SubArchivoInterior(float u,float v,float localHeight)
        {
            var right=new Vector3(.959f,0,.283f);
            var back=new Vector3(-.283f,0,.959f);
            return SubPixel(550,223,2.7f)+right*(3.031f*u)+back*(2.05f*v)+Vector3.up*localHeight;
        }
        internal static IEnumerable<(string name,Vector3[] points)> SubWalkLines()
        {
            var path=Path.GetFullPath(Path.Combine(Application.dataPath,"../../Art/Subbosque/referencia/terrazas.json"));
            var plan=JsonUtility.FromJson<SubPlan>(File.ReadAllText(path));
            foreach(var route in plan.pasos)
            {
                var points=route.puntos.Select(p=>p.World).ToList();
                if(route.nombre=="Escalera del brocal del pozo")
                    points.Insert(0,SubPixel(102,757,1.18f));
                if(route.nombre=="Escalera interior del archivo")
                {
                    points.InsertRange(0,new[]{
                        SubArchivoInterior(.30f,-.32f,.025f), SubArchivoInterior(.30f,.11f,.025f),
                        SubArchivoInterior(.195f,.22f,.025f)});
                    points.AddRange(new[]{
                        SubArchivoInterior(.20f,.60f,1.62f), SubArchivoInterior(.20f,.233f,1.62f),
                        SubArchivoInterior(.73f,.233f,1.62f), SubArchivoInterior(.73f,-.20f,1.62f)});
                }
                yield return (route.nombre,points.ToArray());
            }
            yield return ("Puerta de la biblioteca oeste",new[]{SubPixel(1013,534,2.4f),SubPixel(1035,528,2.4f),SubPixel(1057,522,2.4f)});
            yield return ("Galería y puerta oriental de la biblioteca",new[]{SubPixel(1452,594,2.4f),SubPixel(1527,586,2.4f),SubPixel(1548,566,2.4f),SubPixel(1530,557,2.4f),SubPixel(1513,548,2.4f)});
            yield return ("Biblioteca de una puerta a la otra",new[]{SubPixel(1013,534,2.4f),SubPixel(1035,528,2.4f),SubPixel(1321,448,2.4f),SubPixel(1530,557,2.4f),SubPixel(1548,566,2.4f)});
            yield return ("Puerta lateral del mercado",new[]{SubPixel(786,698,0),SubPixel(763,702,0),SubPixel(740,705,0)});
        }
    }
}
