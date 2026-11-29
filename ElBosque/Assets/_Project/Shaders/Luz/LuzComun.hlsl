#ifndef ELBOSQUE_LUZ_COMUN_INCLUDED
#define ELBOSQUE_LUZ_COMUN_INCLUDED

// Contrato de luz entre los sombreadores de superficie del juego y el sistema de luz
// (docs/PLAN-LUZ-VIVA.md, sección 5.2). Dueño de este archivo: el frente L (sol, sombras, nubes y fases).
// Los demás sombreadores solo lo incluyen y llaman a estas funciones; no cambian su firma.
//
// Regla: mientras nadie fije los globales valen 0, y con 0 todas las funciones son neutras. Una escena que
// no use el sistema de luz se ve exactamente igual que antes de incluir este archivo.

// Sombra de las nubes sobre el sol en un punto del mundo: 1 = sol pleno, 0 = bajo la nube.
// Se multiplica por la atenuación de sombra del sol.
half ElBosqueSombraDeNubes(float3 positionWS)
{
    return 1.0h;
}

// Tono de sombra de un material ajustado a la fase del día (tarde, noche, amanecer).
half3 ElBosqueTonoDeSombra(half3 tonoDelMaterial)
{
    return tonoDelMaterial;
}

// Cuánto ha mojado el clima las superficies: 0 = seco, 1 = empapado. Lo fija el frente C (clima) con
// Shader.SetGlobalFloat; nadie más lo escribe.
float _ElBosqueMojado;

half ElBosqueMojado()
{
    return saturate(_ElBosqueMojado);
}

#endif
