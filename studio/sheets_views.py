"""Which pictures a reference sheet holds."""
TURN = (("front", 0), ("front left", 45), ("left", 90), ("back left", 135), ("back", 180), ("back right", 225), ("right", 270), ("front right", 315))
FACES = (("face", 0, "idle", 0), ("three quarter", 40, "idle", 0), ("profile", 90, "idle", 0), ("annoyed", 0, "react", 0))
# name, angle round the middle of the set, distance, camera height, aim height, lens
PLACE_VIEWS = (("front", 0, 5.4, 1.6, 1.1, 32), ("from the left", -38, 4.9, 1.5, 1.1, 32), ("from the right", 36, 4.9, 1.6, 1.1, 32),
               ("from above", 0, 4.6, 3.4, .8, 32), ("from low down", -14, 4.6, .35, 1.4, 30), ("behind the host", 0, 3.4, 1.6, 1.3, 58))
