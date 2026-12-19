import json, os

HERE = os.path.dirname(os.path.abspath(__file__))
FOLDERS = [os.path.join(HERE, "anatomy_export", "data"),
           os.path.join(HERE, "anatomy-viewer", "public", "data")]

BATCH = {
 "long_head_of_biceps_brachii_r": {
  "function": "Bends the elbow and turns the forearm so the palm faces up (supination). Its long tendon runs through the shoulder joint, where it also helps keep the head of the humerus in its socket.",
  "nerve_supply": "Musculocutaneous nerve (C5-C6).",
  "blood_supply": "Muscular branches of the brachial artery.",
  "what_you_feel": "The bulge on the front of the upper arm when you bend the elbow with the palm facing up. Its tendon can be felt at the front of the elbow crease.",
  "clinical_notes": "The long head tendon at the shoulder can rupture, which makes the muscle bunch up into a lump in the upper arm (the 'Popeye' sign). The biceps reflex tests nerve roots C5-C6."},
 "short_head_of_biceps_brachii_r": {
  "function": "Bends the elbow and turns the forearm so the palm faces up (supination). It also helps lift the arm forward at the shoulder.",
  "nerve_supply": "Musculocutaneous nerve (C5-C6).",
  "blood_supply": "Muscular branches of the brachial artery.",
  "what_you_feel": "Part of the bulge on the front of the upper arm when you bend the elbow with the palm facing up.",
  "clinical_notes": "Shares the biceps tendon at the elbow with the long head. The biceps reflex tests nerve roots C5-C6."},
 "brachialis_muscle_r": {
  "function": "Bends the elbow whichever way the forearm is turned, so it is the main elbow flexor.",
  "nerve_supply": "Musculocutaneous nerve (C5-C6), with a small share from the radial nerve.",
  "blood_supply": "Brachial artery and the radial recurrent artery.",
  "what_you_feel": "Hard to feel because it lies under the biceps. It can be felt bulging at the side of the biceps in the lower upper arm when you bend the elbow.",
  "clinical_notes": "Because it works with the forearm in any position, it keeps bending the elbow even when the biceps is weak."},
 "coracobrachialis_muscle_r": {
  "function": "Lifts the arm forward and pulls it in toward the body at the shoulder.",
  "nerve_supply": "Musculocutaneous nerve (C5-C7).",
  "blood_supply": "Muscular branches of the brachial artery.",
  "what_you_feel": "Hard to feel on its own. It lies on the inner side of the upper arm, just in front of the armpit fold.",
  "clinical_notes": "The musculocutaneous nerve passes through this muscle, which makes it a useful landmark for finding that nerve.",
  "insertion": ["Humerus"]},
 "brachioradialis_muscle_r": {
  "function": "Bends the elbow, and works best when the forearm is held with the thumb pointing up.",
  "nerve_supply": "Radial nerve (C5-C6).",
  "blood_supply": "Radial recurrent artery.",
  "what_you_feel": "The rounded bulge on the thumb side of the forearm just below the elbow when you bend the elbow against resistance with the thumb up.",
  "clinical_notes": "Tapping its tendon near the wrist is used to test the brachioradialis reflex (C5-C6)."},
}

done = 0
for folder in FOLDERS:
    if not os.path.isdir(folder):
        print("skip (not found):", folder); continue
    for sid, fields in BATCH.items():
        path = os.path.join(folder, sid + ".json")
        if not os.path.isfile(path):
            print("missing:", path); continue
        with open(path, encoding="utf-8") as f:
            d = json.load(f)
        for k, v in fields.items():
            if not d.get(k):
                d[k] = v
        with open(path, "w", encoding="utf-8") as f:
            json.dump(d, f, ensure_ascii=False, indent=2)
        done += 1
print("updated", done, "files")
