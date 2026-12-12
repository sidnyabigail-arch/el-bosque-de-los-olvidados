"""Añadido visual para una plataforma del Barquero, en su propio origen."""
from sumergida_base import MATERIALS, bloque
from mueble import viga, ROBLE, SOMBRA, LACA, BRONCE, CABO, FRENTE

MATERIALS.setdefault("MaderaVerdin", (.06, .09, .10))


def amarre(p):
    # Dos flotadores de sección ochavada y un larguero bajo las tablas de paso.
    for signo in (-1,1):
        x = signo*.677
        viga(p,(x,-.253,-.817),(x,-.253,.805),.307,.278,"MaderaVerdin",.066)
        viga(p,(x,-.245,-.832),(x,-.245,-.793),.285,.237,SOMBRA,.053)
        # Abrazaderas breves de maroma en la cara del agua.
        for z in (-.721,-.679):
            pts = [(x+u,y,z) for u,y in [(-.154,-.121),(-.155,-.329),(-.09,-.395),
                                        (.09,-.395),(.155,-.329),(.154,-.121)]]
            p.sweep(pts,[.019]*6,CABO,segments=5)
    viga(p,(-.906,-.139,-.791),(.906,-.139,-.791),.114,.115,SOMBRA,.018)
    viga(p,(-.902,-.15,.728),(.902,-.15,.728),.108,.096,ROBLE,.014)
    # Los esquineros enmarcan la madera que ya lleva la escena. La cara de pisada queda libre.
    for signo in (-1,1):
        x = signo*.473
        viga(p,(x,.013,-.805),(x,.382,-.805),.104,.056,LACA,.009,arriba=(0,0,1))
        viga(p,(x,.365,-.820),(x,.365,-.291),.106,.058,LACA,.008)
        for y in (.062,.324):
            p.frustum((x,y,-.83),FRENTE,.022,.015,.014,8,BRONCE)
        # La ligadura abraza la tabla superior y se pierde detrás del canto.
        for dx in (-.014,.014):
            u = x+dx
            cinta = [(u,.242,-.834),(u,.356,-.834),(u,.397,-.80),
                     (u,.397,-.317),(u,.369,-.286),(u,.298,-.286)]
            p.sweep(cinta,[.012]*6,CABO,segments=5)
    viga(p,(-.423,.335,-.805),(.423,.335,-.805),.026,.048,SOMBRA,.005)
    # Bita de la gaza: pie fuera del círculo de llegada, cuello bajo las tres vueltas
    # reales de Nudo_De_Orden y sombrerete justo por encima de la última.
    bloque(p,(.260,.406,-.699),(.167,.048,.146),SOMBRA,bisel=.010)
    viga(p,(.263,.409,-.700),(.15,.638,-.65),.103,.106,ROBLE,.016,arriba=(0,0,1))
    p.frustum((.15,.606,-.65),(0,1,0),.060,.046,.047,8,SOMBRA)
    p.frustum((.15,.649,-.65),(0,1,0),.046,.041,.191,10,ROBLE)
    p.frustum((.15,.834,-.65),(0,1,0),.066,.058,.026,10,BRONCE)
    p.frustum((.15,.859,-.65),(0,1,0),.037,.032,.009,8,SOMBRA)
