using System;
using System.Collections.Generic;
using UnityEngine;

namespace ElBosque.Core
{
    /// <summary>
    /// Cuaderno del protagonista (§10.6): objetivo actual, pruebas con su procedencia y lugares.
    /// Solo contiene lo que el protagonista ya sabe; forma parte del estado que P06 guardará.
    /// </summary>
    public static class Notebook
    {
        public readonly struct Entry
        {
            public readonly EvidenceDefinition Evidence;
            public readonly string Where;

            public Entry(EvidenceDefinition evidence, string where)
            {
                Evidence = evidence;
                Where = where;
            }
        }

        public sealed class Place
        {
            public string Name;
            public string Note;
        }

        static readonly List<Entry> entries = new List<Entry>();
        static readonly List<Place> places = new List<Place>();

        static readonly HashSet<string> unreadEvidence = new HashSet<string>();
        static readonly HashSet<string> unreadPlaces = new HashSet<string>();
        public static bool HasUnreadEvidence => unreadEvidence.Count > 0;
        public static bool HasUnreadPlaces => unreadPlaces.Count > 0;
        public static bool IsUnread(EvidenceDefinition evidence) => unreadEvidence.Contains(evidence.Id);
        public static bool IsUnread(Place place) => unreadPlaces.Contains(place.Name);
        public static void MarkRead(EvidenceDefinition evidence) => unreadEvidence.Remove(evidence.Id);
        public static void MarkRead(Place place) => unreadPlaces.Remove(place.Name);

        public static IReadOnlyList<Entry> Entries => entries;
        public static IReadOnlyList<Place> Places => places;
        public static string Objective { get; private set; } = "";

        public static event Action Changed;
        public static event Action<Entry> EntryAdded;

        public static bool Has(EvidenceDefinition evidence) => entries.Exists(entry => entry.Evidence == evidence);

        /// <summary>Anota una prueba. Devuelve false si ya estaba: nada se anota dos veces.</summary>
        public static bool Record(EvidenceDefinition evidence, string where)
        {
            if (evidence == null || Has(evidence)) return false;
            var entry = new Entry(evidence, where);
            entries.Add(entry);
            unreadEvidence.Add(evidence.Id);
            EntryAdded?.Invoke(entry);
            Changed?.Invoke();
            return true;
        }

        public static void SetObjective(string text)
        {
            if (string.IsNullOrEmpty(text) || text == Objective) return;
            Objective = text;
            Changed?.Invoke();
        }

        /// <summary>Añade un lugar o actualiza su nota (lo que se sabe de él ahora).</summary>
        public static void NotePlace(string name, string note)
        {
            Place place = places.Find(candidate => candidate.Name == name);
            if (place == null || place.Note != note) unreadPlaces.Add(name);
            if (place == null) places.Add(new Place { Name = name, Note = note });
            else place.Note = note;
            Changed?.Invoke();
        }

        public static void Export(List<string> evidenceIds, List<string> wheres, List<string> placeNames, List<string> placeNotes, List<string> unreadIds = null, List<string> unreadNames = null)
        {
            foreach (Entry entry in entries)
            {
                evidenceIds.Add(entry.Evidence.Id);
                wheres.Add(entry.Where);
                if (IsUnread(entry.Evidence)) unreadIds?.Add(entry.Evidence.Id);
            }
            foreach (Place place in places)
            {
                placeNames.Add(place.Name);
                placeNotes.Add(place.Note);
                if (IsUnread(place)) unreadNames?.Add(place.Name);
            }
        }

        public static void Import(IList<string> evidenceIds, IList<string> wheres, string objective, IList<string> placeNames, IList<string> placeNotes, Func<string, EvidenceDefinition> resolve, IList<string> unreadIds = null, IList<string> unreadNames = null)
        {
            entries.Clear();
            places.Clear();
            unreadEvidence.Clear();
            unreadPlaces.Clear();
            for (int i = 0; i < evidenceIds.Count; i++)
            {
                EvidenceDefinition evidence = resolve(evidenceIds[i]);
                if (evidence != null) entries.Add(new Entry(evidence, i < wheres.Count ? wheres[i] : ""));
            }
            if (unreadIds != null) unreadEvidence.UnionWith(unreadIds);
            unreadEvidence.IntersectWith(entries.ConvertAll(entry => entry.Evidence.Id));
            Objective = objective ?? "";
            for (int i = 0; i < placeNames.Count; i++) places.Add(new Place { Name = placeNames[i], Note = i < placeNotes.Count ? placeNotes[i] : "" });
            if (unreadNames != null) unreadPlaces.UnionWith(unreadNames);
            unreadPlaces.IntersectWith(places.ConvertAll(place => place.Name));
            Changed?.Invoke();
        }

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        static void ResetOnEnterPlayMode()
        {
            entries.Clear();
            places.Clear();
            unreadEvidence.Clear();
            unreadPlaces.Clear();
            Objective = "";
            Changed = null;
            EntryAdded = null;
        }
    }
}
