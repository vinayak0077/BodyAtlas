import json, os

HERE = os.path.dirname(os.path.abspath(__file__))
FOLDERS = [os.path.join(HERE, "anatomy_export", "data"),
           os.path.join(HERE, "anatomy-viewer", "public", "data")]

BATCH = {
 "long_head_of_triceps_brachii_r": {
  "function": "Straightens the elbow. Because it crosses the shoulder joint, it also pulls the raised arm back down and in toward the body.",
  "nerve_supply": "Radial nerve (C6-C8).", "blood_supply": "Deep brachial artery (profunda brachii).",
  "what_you_feel": "The large bulk on the back of the upper arm, which tightens when you straighten the elbow against resistance.",
  "clinical_notes": "The triceps reflex tests nerve roots C7-C8."},
 "lateral_head_of_triceps_brachii_r": {
  "function": "Straightens the elbow, and is mainly used for strong, forceful extension.",
  "nerve_supply": "Radial nerve (C6-C8).", "blood_supply": "Deep brachial artery (profunda brachii).",
  "what_you_feel": "The outer part of the bulk on the back of the upper arm, which tightens when you straighten the elbow against resistance.",
  "clinical_notes": "The triceps reflex tests nerve roots C7-C8."},
 "medial_head_of_triceps_brachii_r": {
  "function": "Straightens the elbow, and is active in both light and strong extension.",
  "nerve_supply": "Radial nerve (C6-C8).", "blood_supply": "Deep brachial artery (profunda brachii).",
  "what_you_feel": "Lies deep to the other two heads, so it is hard to feel. Its lower part can be felt on either side of the triceps tendon just above the elbow.",
  "clinical_notes": "The triceps reflex tests nerve roots C7-C8."},
 "anconeus_muscle_r": {
  "function": "Helps the triceps straighten the elbow and steadies the elbow joint.",
  "nerve_supply": "Radial nerve (C7-C8).",
  "blood_supply": "Middle collateral artery and the posterior interosseous recurrent artery.",
  "what_you_feel": "A small triangular muscle on the back of the elbow, just beside the bony point of the elbow on the outer side."},
 "clavicular_part_of_deltoid_muscle_r": {
  "function": "Lifts the arm forward and turns it inward at the shoulder.",
  "nerve_supply": "Axillary nerve (C5-C6).", "blood_supply": "Posterior circumflex humeral artery, with branches from the thoracoacromial and deep brachial arteries.",
  "what_you_feel": "The front of the rounded shoulder, which tightens when you raise your arm forward.",
  "clinical_notes": "The axillary nerve can be injured in shoulder dislocations and breaks near the top of the humerus, which weakens the deltoid and flattens the rounded shoulder."},
 "acromial_part_of_deltoid_muscle_r": {
  "function": "Lifts the arm out to the side. It does most of the work once the arm is a little way from the body.",
  "nerve_supply": "Axillary nerve (C5-C6).", "blood_supply": "Posterior circumflex humeral artery, with branches from the thoracoacromial and deep brachial arteries.",
  "what_you_feel": "The middle of the rounded shoulder, which tightens when you raise your arm out to the side.",
  "clinical_notes": "The axillary nerve can be injured in shoulder dislocations and breaks near the top of the humerus, which weakens the deltoid and flattens the rounded shoulder. It is also a common site for injections in the upper arm."},
 "scapular_spinal_part_of_deltoid_muscle_r": {
  "function": "Pulls the arm backward and turns it outward at the shoulder.",
  "nerve_supply": "Axillary nerve (C5-C6).", "blood_supply": "Posterior circumflex humeral artery, with branches from the thoracoacromial and deep brachial arteries.",
  "what_you_feel": "The back of the rounded shoulder, which tightens when you pull your arm backward against resistance.",
  "clinical_notes": "The axillary nerve can be injured in shoulder dislocations and breaks near the top of the humerus, which weakens the deltoid and flattens the rounded shoulder."},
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
