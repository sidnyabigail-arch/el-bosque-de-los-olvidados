using UnityEngine;

namespace ElBosque.Mission
{
    public sealed class HeartShelterResidents : ScriptableObject
    {
        [SerializeField] GameObject body;
        [SerializeField] Material fabric;
        [SerializeField] RuntimeAnimatorController idle;

        public Transform Place(Transform parent,string label,Vector3 feet,Vector3 look,float scale)
        {
            var actor=Instantiate(body,parent);
            actor.name=label;
            actor.transform.SetPositionAndRotation(feet,Quaternion.LookRotation(Vector3.ProjectOnPlane(look-feet,Vector3.up)));
            actor.transform.localScale=Vector3.one*scale;
            foreach(var renderer in actor.GetComponentsInChildren<Renderer>())renderer.sharedMaterial=fabric;
            var animator=actor.GetComponent<Animator>();
            if(!animator)animator=actor.AddComponent<Animator>();
            animator.runtimeAnimatorController=idle;
            animator.applyRootMotion=false;
            return actor.transform;
        }
    }
}
