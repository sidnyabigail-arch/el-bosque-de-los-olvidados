using UnityEngine;

namespace ElBosque.EditorTools
{
    public static partial class SandboxBuilder
    {
        // Secciones izquierda/derecha tomadas en los huecos de las arcadas.
        // Los huecos comparten una lámina continua con la poza de cada salto.
        struct SubChannelSection
        {
            public Vector3 left,right;
            public SubChannelSection(int lx,int ly,int rx,int ry,float height)
            {
                left=SubPixel(lx,ly,height);right=SubPixel(rx,ry,height);
            }
        }
        static void SubStreamShelves(Transform root)
        {
            var stream=new SubGeometry();
            void Reach(SubChannelSection[] sections)
            {
                for(int i=1;i<sections.Length;i++)
                {
                    var a=sections[i-1];var b=sections[i];
                    stream.TopQuad(a.left,a.right,b.right,b.left);
                }
            }
            Reach(new[]{
                new SubChannelSection(597,433,618,421,-1.37f),
                new SubChannelSection(609,445,631,431,-1.38f),
                new SubChannelSection(617,452,649,443,-1.40f),
                new SubChannelSection(620,465,660,451,-1.41f),
                new SubChannelSection(642,476,687,460,-1.42f),
                new SubChannelSection(669,489,710,469,-1.43f)
            });
            Reach(new[]{
                new SubChannelSection(771,319,817,310,-.01f),
                new SubChannelSection(761,333,822,321,-.03f),
                new SubChannelSection(743,344,789,339,-.04f)
            });
            Reach(new[]{
                new SubChannelSection(1057,886,1091,887,-2.22f),
                new SubChannelSection(1043,905,1092,896,-2.23f),
                new SubChannelSection(1048,925,1111,906,-2.24f),
                new SubChannelSection(1095,943,1155,920,-2.25f),
                new SubChannelSection(1150,962,1229,936,-2.26f),
                new SubChannelSection(1200,988,1275,955,-2.28f),
                new SubChannelSection(1269,1024,1334,973,-2.31f),
                new SubChannelSection(1319,1050,1372,1005,-2.33f)
            });
            stream.Save("Remansos bajo las arcadas",root,SubWater(false));
        }
    }
}
