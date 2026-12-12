using System;
using System.Linq;
using UnityEngine;
using UnityEngine.UIElements;

namespace ElBosque.Regiones.Cumbres
{
    public enum SignoCumbres { Ondas, Rio, Brote, Espiral, Gota, Sol, DobleArco }

    // Panel breve y no modal. La misma fila queda escrita en Lugares para consultarla sin tiempo límite.
    sealed class CumbresInscripcion
    {
        static readonly Color tinta=new Color(.97f,.9f,.71f);
        static readonly Color acento=new Color(1f,.77f,.34f);
        readonly VisualElement raiz, fila;
        readonly Label titulo, indicacion;
        VisualElement[] casillas;
        public CumbresInscripcion(UIDocument documento)
        {
            raiz=new VisualElement {name="cumbres-inscripcion",pickingMode=PickingMode.Ignore};
            raiz.style.position=Position.Absolute; raiz.style.bottom=110; raiz.style.alignSelf=Align.Center;
            raiz.style.alignItems=Align.Center; raiz.style.backgroundColor=new Color(.1f,.1f,.16f,.96f);
            raiz.style.paddingLeft=18; raiz.style.paddingRight=18; raiz.style.paddingBottom=10; raiz.style.paddingTop=8;
            titulo=new Label {pickingMode=PickingMode.Ignore}; titulo.style.color=tinta; titulo.style.fontSize=18;
            fila=new VisualElement {pickingMode=PickingMode.Ignore}; fila.style.flexDirection=FlexDirection.Row;
            raiz.Add(titulo); raiz.Add(fila);
            indicacion=new Label {pickingMode=PickingMode.Ignore}; indicacion.style.color=tinta;
            indicacion.style.unityTextAlign=TextAnchor.MiddleCenter; raiz.Add(indicacion);
            documento.rootVisualElement.Add(raiz); Ocultar();
        }
        public static string Nombre(SignoCumbres s)
        {
            switch(s)
            {
                case SignoCumbres.Ondas: return "Círculo con ondas";
                case SignoCumbres.Rio: return "Tres líneas de agua";
                case SignoCumbres.Brote: return "Brote";
                case SignoCumbres.Espiral: return "Espiral";
                case SignoCumbres.Gota: return "Gota";
                case SignoCumbres.Sol: return "Sol";
                default: return "Doble arco";
            }
        }
        public static string Texto(SignoCumbres[] signos) => string.Join(" · ",signos.Select(Nombre));
        public void Abrir(string texto, SignoCumbres[] signos)
        {
            Indicar(""); fila.Clear(); titulo.text=texto; casillas=new VisualElement[signos.Length];
            for(int i=0;i<signos.Length;i++)
            {
                SignoCumbres signo=signos[i];
                var slot=new VisualElement {pickingMode=PickingMode.Ignore};
                slot.style.alignItems=Align.Center; slot.style.paddingLeft=5; slot.style.paddingRight=5;
                var glifo=new VisualElement {pickingMode=PickingMode.Ignore}; glifo.style.width=44; glifo.style.height=44;
                glifo.generateVisualContent+=contexto=>Dibujar(contexto.painter2D,signo);
                var nombre=new Label(Nombre(signo)) {pickingMode=PickingMode.Ignore};
                nombre.style.fontSize=14; nombre.style.color=tinta;
                slot.Add(glifo); slot.Add(nombre); fila.Add(slot); casillas[i]=slot;
            }
            raiz.style.display=DisplayStyle.Flex; Marcar(-1);
        }
        public void Indicar(string texto) { indicacion.text=texto; indicacion.style.display=texto.Length>0?DisplayStyle.Flex:DisplayStyle.None; }
        public void Marcar(int activo)
        {
            for (int i=0;i<casillas.Length;i++)
                casillas[i].style.backgroundColor=i==activo ? new Color(.44f,.29f,.19f) : Color.clear;
        }
        public void Ocultar() { raiz.style.display=DisplayStyle.None; }
        public void Quitar() { raiz.RemoveFromHierarchy(); }

        static Vector2 V(float x,float y) => new Vector2(x,y);
        static void Curva(Painter2D p,Func<float,Vector2> punto,int pasos=31)
        {
            p.BeginPath(); p.MoveTo(punto(0));
            for(int i=1;i<=pasos;i++) p.LineTo(punto(i/(float)pasos));
            p.Stroke();
        }
        static void Circulo(Painter2D p,float radio)
        {
            Curva(p,t=>V(22f+radio*Mathf.Cos(2*Mathf.PI*t),22f+radio*Mathf.Sin(2*Mathf.PI*t)));
        }
        static void Dibujar(Painter2D p, SignoCumbres signo)
        {
            p.lineWidth=2.3f; p.strokeColor=acento; p.lineCap=LineCap.Round;
            switch(signo)
            {
                case SignoCumbres.Ondas:
                    Circulo(p,5); Circulo(p,10); Circulo(p,15); break;
                case SignoCumbres.Rio:
                    for(int i=0;i<3;i++) {float y=12+i*9; Curva(p,t=>V(5+34*t,y+2*Mathf.Sin(t*4*Mathf.PI)));} break;
                case SignoCumbres.Espiral:
                    Curva(p,t=>V(22+15*(1-t)*Mathf.Cos(t*4*Mathf.PI),22+15*(1-t)*Mathf.Sin(t*4*Mathf.PI)),42); break;
                case SignoCumbres.Brote:
                    Curva(p,t=>V(22,37-22*t),1);
                    Curva(p,t=>V(22-12*Mathf.Sin(t*Mathf.PI),26-13*t));
                    Curva(p,t=>V(22+12*Mathf.Sin(t*Mathf.PI),21-13*t)); break;
                case SignoCumbres.Gota:
                    p.BeginPath();p.MoveTo(V(22,5));p.BezierCurveTo(V(15,16),V(8,22),V(11,30));
                    p.BezierCurveTo(V(16,43),V(36,37),V(33,26));p.BezierCurveTo(V(31,19),V(26,13),V(22,5));
                    p.Stroke();break;
                case SignoCumbres.Sol:
                    Circulo(p,7);
                    for(int i=0;i<8;i++) {float a=i*Mathf.PI/4;Curva(p,t=>V(22+(10+6*t)*Mathf.Cos(a),22+(10+6*t)*Mathf.Sin(a)),1);}break;
                case SignoCumbres.DobleArco:
                    for(int i=0;i<2;i++) {float r=15-5*i; Curva(p,t=>V(22-r*Mathf.Cos(t*Mathf.PI),29-r*Mathf.Sin(t*Mathf.PI)));} break;
            }
        }
    }
}
