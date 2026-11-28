using System.Collections.Generic;
using ElBosque.Mission;
using UnityEditor;
using UnityEngine;

namespace ElBosque.EditorTools
{
    /// <summary>
    /// Un paso de un corto (<see cref="CutsceneStep"/>) en el Inspector: su segundo, su clase y su nota en una línea y, al
    /// desplegarlo, solo los campos que usa esa clase. No es un editor de cinemáticas: la lista es la de Unity.
    /// </summary>
    [CustomPropertyDrawer(typeof(CutsceneStep))]
    public class CutsceneStepDrawer : PropertyDrawer
    {
        static readonly string[] Common = { "note", "kind", "start" };

        static readonly Dictionary<CutsceneStepKind, string[]> Fields = new Dictionary<CutsceneStepKind, string[]>
        {
            [CutsceneStepKind.Shot] = new[] { "frame", "target", "target2", "from", "lookAt", "fieldOfView", "moves", "seconds", "to", "lookTo", "fieldOfViewTo", "blend", "curve", "nearSide" },
            [CutsceneStepKind.ReturnToGame] = new[] { "seconds" },
            [CutsceneStepKind.Move] = new[]
            {
                "target", "points", "fromCurrent", "target2", "speed", "endSpeed", "seconds", "arc", "faceMovement", "turnSpeed", "setYaw", "yaw",
                "roll", "rollRadius", "clip", "fade", "part", "sound", "soundInterval", "volume", "skipIfReached",
            },
            [CutsceneStepKind.Turn] = new[] { "target", "target2", "lookAt", "setYaw", "yaw", "seconds", "turnSpeed", "curve", "skipIfReached" },
            [CutsceneStepKind.Animate] = new[] { "target", "clip", "fade", "seconds", "skipIfReached" },
            [CutsceneStepKind.Piece] = new[] { "target", "pieceAction", "part", "target2", "skipIfReached" },
            [CutsceneStepKind.Scale] = new[] { "target", "scale", "seconds", "curve", "skipIfReached" },
            [CutsceneStepKind.Line] = new[] { "target", "speaker", "text", "dialogue", "dialogueLine", "seconds", "skipIfReached" },
            [CutsceneStepKind.Sound] = new[] { "sound", "target", "points", "volume", "skipIfReached" },
            [CutsceneStepKind.Milestone] = new[] { "flag", "consume" },
            [CutsceneStepKind.GiveItem] = new[] { "item", "amount", "skipIfReached" },
            [CutsceneStepKind.Event] = new[] { "action", "skipIfReached" },
            [CutsceneStepKind.Wait] = new[] { "seconds" },
            [CutsceneStepKind.Dialogue] = new[] { "dialogue", "speaker", "target2", "twoShotFirst", "skipIfReached" },
            [CutsceneStepKind.Objective] = new[] { "text", "skipIfReached" },
        };

        static IEnumerable<SerializedProperty> Shown(SerializedProperty property)
        {
            foreach (string name in Common) yield return property.FindPropertyRelative(name);
            if (!Fields.TryGetValue(Kind(property), out string[] fields)) yield break;
            foreach (string name in fields) yield return property.FindPropertyRelative(name);
        }

        static CutsceneStepKind Kind(SerializedProperty property) => (CutsceneStepKind)property.FindPropertyRelative("kind").intValue;

        public override float GetPropertyHeight(SerializedProperty property, GUIContent label)
        {
            float height = EditorGUIUtility.singleLineHeight;
            if (!property.isExpanded) return height;
            foreach (SerializedProperty field in Shown(property)) height += EditorGUI.GetPropertyHeight(field, true) + EditorGUIUtility.standardVerticalSpacing;
            return height;
        }

        public override void OnGUI(Rect position, SerializedProperty property, GUIContent label)
        {
            SerializedProperty kind = property.FindPropertyRelative("kind");
            string name = kind.enumValueIndex >= 0 ? kind.enumDisplayNames[kind.enumValueIndex] : "?";
            var target = property.FindPropertyRelative("target").objectReferenceValue;
            string title = $"{property.FindPropertyRelative("start").floatValue:0.00} s · {name}";
            if (target != null) title += $" · {target.name}";
            string note = property.FindPropertyRelative("note").stringValue;
            string text = property.FindPropertyRelative("text").stringValue;
            if (!string.IsNullOrEmpty(note)) title += $" · {note}";
            else if (!string.IsNullOrEmpty(text)) title += $" · «{text}»";

            var line = new Rect(position.x, position.y, position.width, EditorGUIUtility.singleLineHeight);
            property.isExpanded = EditorGUI.Foldout(line, property.isExpanded, title, true);
            if (!property.isExpanded) return;
            EditorGUI.indentLevel++;
            float y = line.yMax + EditorGUIUtility.standardVerticalSpacing;
            foreach (SerializedProperty field in Shown(property))
            {
                float height = EditorGUI.GetPropertyHeight(field, true);
                EditorGUI.PropertyField(new Rect(position.x, y, position.width, height), field, true);
                y += height + EditorGUIUtility.standardVerticalSpacing;
            }
            EditorGUI.indentLevel--;
        }
    }
}
