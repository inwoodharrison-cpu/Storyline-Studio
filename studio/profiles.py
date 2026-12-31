"""Character and place profiles: what each looks like all the way round, and what it is good for.

The storyboard and writing agents read these as words. The matching picture sheets are in docs/reference
and on the site under Cast and sets.
"""
CHARACTERS = {
    "lead": {"name": "Sunny, the host", "look": "Yellow bobble hat with a huge white pom-pom, thick black eyebrows, big nose, coral roll-neck, blue trousers. From behind: hat, pom-pom and a bare neck",
             "use": "In every video. Never surprised, never smiles; only the eyebrows move"},
    "grump": {"name": "The grump", "look": "Short old man, green flat cap, big white walrus moustache, brown shirt. From the side the moustache and cap peak stick out",
              "use": "Complains, disapproves, was here first. Neighbours, dads, queues"},
    "showman": {"name": "The showman", "look": "Silver quiff, purple shirt, gold bow tie, deep tan. From the side the quiff juts forward",
                "use": "Sells you something or takes over. Managers, estate agents, presenters"},
    "dame": {"name": "The dame", "look": "Towering ginger beehive, glasses, pearls, gold earrings, pink top. From behind she is mostly hair",
             "use": "Knows your business. Landladies, receptionists, nosy neighbours"},
    "beanpole": {"name": "The beanpole", "look": "Very tall and thin, black curls, glasses, yellow shirt, red bow tie. Always head and shoulders above the rest",
                 "use": "Follows the rules exactly. Traffic wardens, council officers, librarians"},
}
CREW = {"research": "Robin, researcher", "writer": "Wren, writer", "storyboard": "Sketch, storyboard artist", "reviewer": "Quinn, reviewer", "renderer": "Ray, camera",
        "scheduler": "Skye, scheduler", "publisher": "Piper, publisher", "analytics": "Nova, results"}
CHARACTERS.update({k: {"name": v, "look": "Studio crew", "use": "Works on the factory floor, not in the videos"} for k, v in CREW.items()})

PLACES = {
    "kitchen": "Yellow walls, green cupboards, red and cream floor tiles, window with red curtains. Warm. Good for food, appliances and mornings. Strong from above because of the floor.",
    "shop": "Yellow walls, shelves of bright goods, red Fresh & Cheap sign, bunting. Good for queues, managers and prices. Goods fill the frame from every side.",
    "street": "Terraced houses, trees, red post box, blue sky, road in front. Good for neighbours, police, anything too big for indoors. Best for things as big as a house.",
    "parking": "The same street at sunset with lit windows. Good for coming home, tickets, arguments about a space.",
    "station": "Dark teal waiting room, yellow seats, big clock, Wait Here and Take a Ticket posters. Good for queues, forms, officials. The clock sells any joke about time.",
    "bedroom": "Dark blue at night, wooden bed, moon in the window. Good for waking up to something. Darkest set, so keep the thing bright and close.",
    "field": "Green hills, fence, trees, open sky. Good for escapes, chases and things that will not fit in town. Emptiest set, so use it for one big thing.",
    "laundry": "Mint walls, a row of washing machines, coloured clothes on a rail. Good for clothes, socks and waiting.",
}


def for_storyboard():
    """The reference sheets in words, for an agent that cannot see pictures."""
    cast = "\n".join(f"- {k}: {CHARACTERS[k]['look']}. {CHARACTERS[k]['use']}." for k in ("lead", "grump", "showman", "dame", "beanpole"))
    return ("CHARACTER SHEETS\n" + cast + "\nPLACE SHEETS. Every place can be filmed from the front, left, right, above, low down, close and wide.\n"
            + "\n".join(f"- {k}: {v}" for k, v in PLACES.items()) + "\n")
