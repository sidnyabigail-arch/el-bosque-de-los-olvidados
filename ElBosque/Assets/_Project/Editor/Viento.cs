using System.Collections.Generic;
using UnityEngine;

namespace ElBosque.EditorTools
{
    /// <summary>
    /// Viento de Dibujo.shader según el nombre del material: árboles y hierbas se mecen como si pasara una
    /// brisa del suroeste. Las alturas y el radio van en el espacio del objeto (sin su escala); el balanceo,
    /// en metros del mundo. Lo demás queda quieto.
    /// </summary>
    public static class Viento
    {
        struct Sway
        {
            /// <summary>Balanceo máximo (m del mundo).</summary>
            public float Strength;
            /// <summary>Altura donde empieza a moverse y altura del balanceo pleno.</summary>
            public float Start, Full;
            /// <summary>Por encima de esta altura o más lejos del pie que este radio no se mueve nada.</summary>
            public float Ceiling, Radius;
            /// <summary>Respuesta al paso del gato (0 para materiales que no son vegetación).</summary>
            public float Reaction;
        }

        const float Unlimited = 1000f;

        // Árboles: el tronco firme hasta 1 m y la copa entera desde 4,5 m. El balanceo no crece con la
        // altura, así que la copa de 19 m de la biblioteca se mueve lo mismo que un frutal.
        static readonly Sway Tree = new Sway { Strength = 0.065f, Start = 1f, Full = 4.5f, Ceiling = Unlimited, Radius = Unlimited, Reaction = 0f };

        // Matas, flores y setos bajos: desde el suelo, plenos a 0,6 m. El techo y el radio dejan quietos las
        // jardineras de las fachadas, los libros de la biblioteca y los emblemas pintados con el mismo material.
        static readonly Sway Plant = new Sway { Strength = 0.032f, Start = 0f, Full = 0.6f, Ceiling = 1f, Radius = 0.8f, Reaction = 1f };

        // Juncos: más altos (hasta 0,95 m) y algo más tiesos.
        static readonly Sway Reed = new Sway { Strength = 0.028f, Start = 0f, Full = 0.9f, Ceiling = 1.2f, Radius = 0.8f, Reaction = 1.1f };

        static readonly Sway Still = new Sway { Strength = 0f, Start = 0f, Full = 1f, Ceiling = Unlimited, Radius = Unlimited, Reaction = 0f };

        static readonly Dictionary<string, Sway> ByMaterial = new Dictionary<string, Sway>
        {
            ["Copa"] = Tree, ["Copa clara"] = Tree, ["Corteza de árbol"] = Tree,
            // Los frutos de los frutales; las calabazas del suelo están por debajo de 1 m y no se mueven.
            ["Calabaza"] = Tree,
            ["Seto"] = Plant, ["Mata"] = Plant,
            ["Flor violeta"] = Plant, ["Flor blanca"] = Plant, ["Flor rosa"] = Plant, ["Flor amarilla"] = Plant,
            ["Junco"] = Reed,
        };

        public static void Configure(Material material, string name)
        {
            if (material == null || !material.HasProperty("_WindStrength")) return;
            Sway sway = ByMaterial.TryGetValue(name, out Sway found) ? found : Still;
            material.SetFloat("_WindStrength", sway.Strength);
            material.SetFloat("_WindStart", sway.Start);
            material.SetFloat("_WindHeight", sway.Full);
            material.SetFloat("_WindCeiling", sway.Ceiling);
            material.SetFloat("_WindRadius", sway.Radius);
            // La reacción tiene un valor seguro en el shader para materiales antiguos de vegetación. Solo
            // serializamos el override cuando es necesario para evitar reescribir todos los materiales del
            // proyecto al regenerar una escena.
            if (material.HasProperty("_ReactiveStrength") && sway.Reaction > 0f) material.SetFloat("_ReactiveStrength", sway.Reaction);
        }
    }
}
