"""Where each line is filmed. The story decides; nothing moves just for the sake of it."""
from studio.things import NEAR


def assign(scenes):
    """Set scene["place"] to the storyboard's own location, or stay where the story already is."""
    previous = "kitchen"
    for scene in scenes:
        own = scene.get("location")
        scene["place"] = previous = own if own in NEAR else previous
    return scenes
