#ifndef ELBOSQUE_SECCION_GRIETA_EMBATE
#define ELBOSQUE_SECCION_GRIETA_EMBATE

// Sección en metros. Trazo.Seccion usa las mismas curvas para decidir si los pies tocan savia.
float2 SeccionDelCauce(float z, float largo, float radio)
{
    float extremo=smoothstep(0.,.65,min(z,largo-z));
    float centro=extremo*(.16*sin(1.73*z)+.075*sin(3.45*z+.65));
    float ancho=radio*(.68+.32*extremo)+extremo*(.060*sin(1.93*z+.4)+.034*sin(4.51*z-.8));
    return float2(centro,ancho);
}
#endif
