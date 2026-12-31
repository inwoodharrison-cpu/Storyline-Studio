import unittest
from studio.point import name, understand

PHONE = {"narration": "Your phone says it is in your house.", "props": ["phone"], "location": "station",
         "screen": {"app": "chat", "name": "Phone", "messages": [{"from": "me", "text": "Where are you?"}, {"from": "Phone", "text": "On the bus"}]}}
MUG = {"narration": "You argue with your mug of tea.", "props": ["mug"], "location": "kitchen", "staging": "hold"}


class PointTest(unittest.TestCase):
    def test_a_new_message_goes_on_the_phone(self):
        for text in ("make it say I'm in your house", "Jarvis, it should say “I'm in your house” instead", "change the message to I'm in your house"):
            screen = understand(text, "thing", PHONE)["screen"]
            self.assertEqual([m["text"] for m in screen["messages"]], ["Where are you?", "I'm in your house"], text)
        self.assertEqual(PHONE["screen"]["messages"][1]["text"], "On the bus")

    def test_the_thing_the_place_the_camera_and_the_person(self):
        for text, target, want in (("make it a toaster", "thing", {"thing": "toaster"}), ("swap the phone for a toaster", "thing", {"thing": "toaster"}),
                                   ("change this to a kitchen", "place", {"location": "kitchen"}), ("move him to the train station", "host", {"location": "station"}),
                                   ("in the car park", "place", {"location": "parking"}), ("get closer", None, None), ("closer please", "host", {"view": "close"}),
                                   ("zoom in", "host", {"view": "close"}), ("zoom out", "place", {"view": "wide"}), ("from above", None, {"view": "above"}),
                                   ("make her an old man", "guest", {"who": "grump"}), ("swap him for the tall man", "guest", {"who": "beanpole"})):
            if want:
                self.assertEqual(understand(text, target, PHONE), want, text)

    def test_new_words_for_the_line(self):
        self.assertEqual(understand("make it say you argue with your bloody mug", "words", MUG), {"line": "You argue with your bloody mug."})

    def test_anything_it_does_not_fully_understand_goes_to_the_writer(self):
        for text in ("make it a toaster that is on fire", "make this funnier", "he looks bored, make him angry", "I don't like it", "the phone is too small", "make him run to the kitchen crying", "make it say no"):
            self.assertIsNone(understand(text, "words" if "say no" in text else "thing", MUG), text)

    def test_names(self):
        self.assertEqual(name("thing", PHONE), "the phone")
        self.assertEqual(name("place", MUG), "the background (kitchen)")


if __name__ == "__main__":
    unittest.main()
