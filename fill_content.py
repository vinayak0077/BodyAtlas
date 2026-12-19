import json, os

HERE = os.path.dirname(os.path.abspath(__file__))
FOLDERS = [os.path.join(HERE, "anatomy_export", "data"),
           os.path.join(HERE, "anatomy-viewer", "public", "data")]

BATCH = {
 "clavicle_r": {
  "function": "Acts as a strut that holds the shoulder away from the chest wall, passes forces from the arm to the trunk, and protects the nerves and vessels that run beneath it to the arm.",
  "what_you_feel": "The whole bone is easy to feel just under the skin, running from the breastbone at the base of the neck out to the tip of the shoulder.",
  "clinical_notes": "One of the most commonly broken bones, usually after a fall onto the shoulder or an outstretched arm. The middle third is the most common break site."},
 "scapula_r": {
  "function": "Connects the arm to the trunk through the clavicle and the humerus, and gives broad attachment surfaces for many muscles that move the shoulder and arm.",
  "what_you_feel": "The ridge across the back of the shoulder blade (the spine) and the bony tip of the shoulder (the acromion) can be felt, and the lower tip of the blade can be felt on the upper back when the arm moves.",
  "clinical_notes": "Fractures are uncommon because muscle covers the bone well. If the nerve to the serratus anterior muscle (long thoracic nerve) is injured, the shoulder blade sticks out from the back, called winging."},
 "humerus_r": {
  "function": "Forms the skeleton of the upper arm, joining the shoulder joint above and the elbow joint below, and gives attachment to muscles of the shoulder and arm.",
  "what_you_feel": "The upper end can be felt in the armpit and at the side of the shoulder, and the two bony bumps (epicondyles) can be felt on either side of the elbow.",
  "clinical_notes": "Breaks are common near the shoulder end, especially in older adults, and along the shaft. The radial nerve runs along the shaft and can be injured in shaft fractures."},
 "radius_r": {
  "function": "The forearm bone on the thumb side. It rotates around the ulna so the palm can face up or down, and it carries most of the load from the hand at the wrist.",
  "what_you_feel": "The lower end can be felt on the thumb side of the wrist, and the rounded head can be felt turning just below the outer side of the elbow when you rotate your forearm.",
  "clinical_notes": "Fractures of the lower end (such as a Colles fracture) are very common after a fall onto an outstretched hand."},
 "ulna_r": {
  "function": "The forearm bone on the little-finger side. It forms the main hinge of the elbow with the humerus and stays fixed while the radius rotates around it.",
  "what_you_feel": "The pointed bone at the back of the elbow (the olecranon) and the whole edge of the forearm down to the small knob at the wrist on the little-finger side can be felt under the skin.",
  "clinical_notes": "Olecranon fractures follow a direct blow or fall on the elbow. A break of the ulna shaft is often paired with a break or dislocation of the radius."},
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
