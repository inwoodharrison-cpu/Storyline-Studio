"""Every line gets its own place: follow what is said, and never sit in one room."""
import re

WORDS = (
    ("bedroom", r"bed|pillow|duvet|sleep|woke|wake|night|alarm|dream"),
    ("laundry", r"dry clean|laundr|washing|shirt|sheet|sock|coat|clothes"),
    ("field", r"field|grass|farm|garden|park|cow|sheep|tree|hill|countryside"),
    ("kitchen", r"kitchen|kettle|fridge|cereal|cornflakes|toast|tea|cook|egg|onion"),
    ("shop", r"shop|supermarket|till|checkout|aisle|trolley|banana|price"),
    ("parking", r"car park|parking|ticket|warden|meter"),
    ("street", r"road|street|lorry|van|traffic|pavement|doorstep|parcel|bus"),
    ("station", r"train|station|platform|queue|waiting room|office|manager"),
)
ROTATION = ("shop", "bedroom", "street", "kitchen", "field", "laundry", "station", "parking")


def assign(scenes):
    """Set scene["place"]. What the line mentions wins; otherwise keep moving on."""
    previous, turn = None, 0
    for scene in scenes:
        said = (scene.get("narration") or "").lower()
        place = next((p for p, pattern in WORDS if p != previous and re.search(rf"\b(?:{pattern})", said)), None)
        if not place:
            own = scene.get("location")
            place = own if own in ROTATION and own != previous and previous is None else None
        while not place or place == previous:
            place = ROTATION[turn % len(ROTATION)]
            turn += 1
        scene["place"] = previous = place
    return scenes
