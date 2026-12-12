using UnityEngine;
using ElBosque.Dialogue;

namespace ElBosque.Mission
{
    /// <summary>El nudo queda en la palma mientras el gato lleva la cinta al pecho antes de guardarla.</summary>
    [DefaultExecutionOrder(1001)]
    public class DawnRibbonGesture : MonoBehaviour
    {
        [SerializeField] Cutscene film;
        [SerializeField] Transform actor, upperArm, forearm, hand, knot, head;
        Quaternion upperRest, foreRest, headRest;
        bool posed;
        DialogueRunner runner;
        GameObject ribbon;
        float offer;
        bool presenting;

        void Awake()
        {
            runner = FindAnyObjectByType<DialogueRunner>();
            if (knot && knot.childCount > 0) ribbon = knot.GetChild(0).gameObject;
        }

        // Devolver la pose antes de que el Animator evalúe el fotograma siguiente.
        void Update() => Restore();
        void OnDisable()
        {
            Restore();
            if (presenting && ribbon) ribbon.SetActive(false);
            presenting = false;
            offer = 0f;
        }
        void Restore()
        {
            if (!posed) return;
            upperArm.localRotation=upperRest;
            forearm.localRotation=foreRest;
            if (head) head.localRotation=headRest;
            posed=false;
        }

        void LateUpdate()
        {
            if (!film || !upperArm || !forearm || !hand || !knot || !actor) return;
            float weight;
            if (film.ShowingSteps)
            {
                // El corto controla su propia pieza, también al saltarlo.
                float t = film.CurrentTime;
                weight = Mathf.SmoothStep(0, 1, Mathf.InverseLerp(.82f, 1.47f, t))
                    * (1-Mathf.SmoothStep(0, 1, Mathf.InverseLerp(2.96f, 3.48f, t)));
            }
            else
            {
                bool show = runner && runner.IsRunning && !runner.ShowingChoices
                    && runner.CurrentLine?.gesture == "MostrarCinta";
                if (!show && !presenting) return;
                if (runner && runner.IsRunning)
                    offer = Mathf.MoveTowards(offer, show ? 1f : 0f, Time.deltaTime * 3.8f);
                else offer = 0f;
                presenting = offer > 0f;
                if (ribbon && ribbon.activeSelf != presenting) ribbon.SetActive(presenting);
                weight = Mathf.SmoothStep(0f, 1f, offer);
            }
            if (weight <= 0) return;
            upperRest=upperArm.localRotation;
            foreRest=forearm.localRotation;
            if (head)
            {
                headRest=head.localRotation;
                head.rotation=Quaternion.AngleAxis(21f*weight,actor.right)*head.rotation;
            }
            posed=true;
            Vector3 target = actor.position + actor.right * .105f + Vector3.up * .49f + actor.forward * (presenting ? .34f : .22f);
            Vector3 axis = (target - upperArm.position).normalized;
            float arm = Vector3.Distance(upperArm.position, forearm.position);
            float fore = Vector3.Distance(forearm.position, hand.position);
            float reach = Mathf.Clamp(Vector3.Distance(target, upperArm.position), Mathf.Abs(arm-fore)+.001f, arm+fore-.001f);
            float along = (arm*arm - fore*fore + reach*reach) / (2f*reach);
            Vector3 outward = Vector3.ProjectOnPlane(actor.right*.7f - Vector3.up, axis).normalized;
            Vector3 elbow = upperArm.position + axis*along + outward*Mathf.Sqrt(Mathf.Max(0, arm*arm-along*along));
            Aim(upperArm, forearm.position, elbow, weight);
            Aim(forearm, hand.position, target, weight);
            knot.rotation = Quaternion.LookRotation((actor.forward + actor.right*.62f).normalized,Vector3.up);
        }

        static void Aim(Transform joint, Vector3 current, Vector3 target, float blend)
        {
            Quaternion delta = Quaternion.FromToRotation(current-joint.position, target-joint.position);
            joint.rotation = Quaternion.Slerp(Quaternion.identity, delta, blend) * joint.rotation;
        }
    }
}
