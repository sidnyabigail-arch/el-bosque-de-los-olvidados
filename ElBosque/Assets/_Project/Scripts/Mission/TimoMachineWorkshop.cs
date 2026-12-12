using System.Linq;
using ElBosque.Interaction;
using UnityEngine;
using Task = ElBosque.Mission.TimoMachineQuest.Step;

namespace ElBosque.Mission
{
    /// <summary>Detalles materiales de la transmisión, montados en el banco y en el marco del taller de Valdara.</summary>
    public sealed class TimoMachineWorkshop : Interactable
    {
        public Task Step { get; private set; }
        Task followup;
        Transform variant, moving;
        Vector3 openPosition, closedPosition;
        Quaternion loose, fastened;
        Renderer[] parts;
        Material brass, iron, paper, copper;
        bool wasActive, initialized;
        // La jamba está detrás de dos bancos. Se coteja desde la boca del pasillo entre ellos.
        public override Vector3 InteractionPoint => Step==Task.ShiftedDoor
            ? transform.TransformPoint(.23f,0,-1.02f) : base.InteractionPoint;
        public override string Prompt => TimoMachineQuest.Prompt(Current);
        public Task Current => followup != Step && TimoMachineQuest.Can(followup) ? followup : Step;
        public override float HoldSeconds => Current == Task.Repair || Current == Task.Isolate ? .7f : 0f;

        public static void Install(Transform machine)
        {
            if (!machine || machine.GetComponentInChildren<TimoMachineWorkshop>(true)) return;
            var materials = machine.GetComponentsInChildren<MeshRenderer>(true).SelectMany(r => r.sharedMaterials)
                .Where(m => m).Distinct().ToArray();
            Material Find(string name) => materials.FirstOrDefault(m => m.name.Contains(name)) ?? materials.FirstOrDefault();
            TimoMachineWorkshop Station(string name, Transform parent, Vector3 local, Task step, Task next)
            {
                var obj = new GameObject(name);
                obj.transform.SetParent(parent, false);
                obj.transform.localPosition = local;
                obj.SetActive(false);
                var station = obj.AddComponent<TimoMachineWorkshop>();
                station.Step = step;
                station.followup = next;
                station.brass = Find("Laton");
                station.iron = Find("Hierro");
                station.paper = Find("Marfil");
                station.copper = Find("Cobre");
                station.Build();
                obj.SetActive(true);
                return station;
            }

            Station("Pasador del eje", machine, new Vector3(-.58f,.53f,-.34f),Task.BrokenPart,Task.Repair);
            Station("Registro del receptor", machine, new Vector3(.60f,.70f,-.28f),Task.Order,Task.Isolate);
            var house = GameObject.Find("Taller de Timo");
            // La jamba izquierda está en x=.39–.50 del kit; el cerrojo se extiende hasta la hoja.
            if (house && house.scene == machine.gameObject.scene)
                Station("Testigo de la hoja del taller", house.transform,new Vector3(.47f,.61f,-1.88f),
                    Task.ShiftedDoor,Task.ShiftedDoor);
        }

        Transform Piece(string name, PrimitiveType type, Vector3 position, Vector3 size, Material material, float roll = 0)
        {
            var obj = GameObject.CreatePrimitive(type);
            obj.name = name;
            var collider = obj.GetComponent<Collider>();
            collider.enabled = false;
            Destroy(collider);
            obj.transform.SetParent(transform,false);
            obj.transform.localPosition = position;
            obj.transform.localScale = size;
            obj.transform.localRotation = Quaternion.Euler(0,0,roll);
            if (material) obj.GetComponent<MeshRenderer>().sharedMaterial = material;
            return obj.transform;
        }

        void Build()
        {
            if (Step == Task.BrokenPart)
            {
                Piece("Pie de la horquilla",PrimitiveType.Cube,new Vector3(0,-.111f,.065f),new Vector3(.24f,.038f,.20f),iron);
                Piece("Horquilla del eje",PrimitiveType.Cube,new Vector3(0,-.075f,0),new Vector3(.30f,.055f,.14f),iron);
                Piece("Mitad fija",PrimitiveType.Cylinder,new Vector3(-.07f,0,0),new Vector3(.065f,.06f,.065f),brass,90);
                moving = Piece("Extremo partido",PrimitiveType.Cylinder,new Vector3(.095f,-.026f,-.025f),new Vector3(.065f,.06f,.065f),brass,66);
                closedPosition = new Vector3(.05f,0,0);
                fastened = Quaternion.Euler(0,0,90);
                variant = Piece("Cubo del eje del vehículo",PrimitiveType.Cylinder,new Vector3(-.15f,0,0),new Vector3(.21f,.033f,.21f),iron,90);
            }
            else if (Step == Task.ShiftedDoor)
            {
                Piece("Platina fija del marco",PrimitiveType.Cube,Vector3.zero,new Vector3(.10f,.24f,.046f),iron);
                moving = Piece("Pestillo descentrado de la hoja",PrimitiveType.Cube,new Vector3(.11f,-.075f,-.036f),new Vector3(.27f,.048f,.05f),brass,-12);
                closedPosition = new Vector3(.11f,0,-.036f);
                fastened = Quaternion.identity;
            }
            else
            {
                Piece("Cajetín del registro",PrimitiveType.Cube,Vector3.zero,new Vector3(.29f,.31f,.11f),iron);
                Piece("Tira de orden",PrimitiveType.Cube,new Vector3(0,.03f,-.061f),new Vector3(.21f,.18f,.018f),paper);
                for(int i=0;i<3;i++)
                    Piece("Renglón de la orden",PrimitiveType.Cube,new Vector3(-.02f,.082f-.044f*i,-.075f),new Vector3(.13f-.019f*i,.012f,.01f),iron);
                moving = Piece("Terminal de la raíz",PrimitiveType.Cylinder,new Vector3(.09f,-.18f,0),new Vector3(.055f,.09f,.055f),copper,-15);
                closedPosition = new Vector3(.17f,-.26f,-.045f);
                fastened = Quaternion.Euler(0,0,48);
                variant = Piece("Clavija del simulador",PrimitiveType.Cube,new Vector3(.09f,-.18f,0),new Vector3(.10f,.08f,.09f),iron);
                variant.SetParent(moving,true);
            }
            openPosition = moving.localPosition;
            loose = moving.localRotation;
            parts = GetComponentsInChildren<Renderer>(true);
            SetRuntimePriority(4);
            Update();
        }

        void Update()
        {
            bool active = TimoMachineQuest.Done(Task.Start);
            if (!initialized || active != wasActive)
            {
                foreach(var part in parts) part.enabled = active;
                initialized = true;
                wasActive = active;
            }
            if (variant) variant.gameObject.SetActive(active && TimoMachineQuest.Postgame);
            if (!active) return;
            bool complete = TimoMachineQuest.Done(Step == Task.ShiftedDoor ? Task.Pulse : followup);
            moving.localPosition = complete ? closedPosition : openPosition;
            moving.localRotation = complete ? fastened : loose;
        }

        public override Availability GetAvailability(Interactor interactor, out string reason)
        {
            reason = null;
            return TimoMachineQuest.Can(Current) ? Availability.Ready : Availability.Hidden;
        }

        public override IInteractionSession Interact(Interactor interactor)
        {
            TimoMachineQuest.TryAct(Current);
            return null;
        }
    }
}
