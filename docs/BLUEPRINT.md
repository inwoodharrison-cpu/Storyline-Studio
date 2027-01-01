# Video blueprint (from the owner's reference account, format only)

Studied: one full reel with sound, and about 20 thumbnails on the profile page (signed out), 31 December 2026.
We copy how the videos are built. Jokes, characters and designs are our own.

## What the reference does that we had missed
Compared side by side with our own videos, frame by frame:
- The host is always physically busy with the thing. He never stands next to it.
- One ordinary thing does one impossible thing, and nobody is surprised.
- Every line is a new picture. Sizes, numbers and people change each time.
- Soft, even, bright light. Matte skin. Clean backgrounds, often a single colour.
- No talking mouth. The voice is a narrator, the eyebrows do the acting.
- Captions stay in one place, lower middle.

## How we stage it (studio/gags.py)
hold, carry, giant, legs, help, crowd, swarm, bed, pile. A different one for every line.

## Our host
Sunny: yellow bobble hat with a huge white pom-pom, coral roll-neck, heavy black brows, big nose.
His outline must be recognisable as a thumbnail. He is ours: never copy the reference's character, jokes or lines.

## Script shape
1. What to do if [ordinary thing] [impossible thing].
2. Don't [obvious move], because [daft reason that follows].
3. Don't [next move] either.
4. Instead, [one small odd job].
5. It works far too well, with an exact number or day.
6. Flat last instruction about the same thing.

## Editing (studio/cutting.py), measured from the five films the owner picked, 31 December 2026
- Open on one unbroken flight of 3 to 4 seconds, from high and far away down to the host. No cut before it lands.
- After that, plain cuts every 1 to 2 seconds, always on the edge of a word. No fades, flashes, wipes, whooshes or blur.
- Every cut shows something new: a different subject, a clearly different angle, or a clearly different size. If it would look nearly the same, glide instead of cutting.
- The camera is never still. A slow push in, 4 to 9 per cent a second.
- Show the thing the words are about, as they are said. When there is a screen, go close enough to read it.
- Captions are one or two words, white, with the word that matters in yellow. They sit under the messages on a phone, never over them.
- End on a face that has just realised something.

## Opening line and tone (studio/style.py, studio/ideas.py)
- Every video starts with the same short line, two to five words, that is only ours. It runs straight into the new problem.
- Never "in this town", or anything close to it.
- Talk like a mate, not a professional. Swear once or twice if it gets the laugh and the owner has it switched on, never in line 1.

## Before anything is filmed
The owner reads the script and presses Film this one. A change they ask for on a finished video is already a yes.

## Second-by-second pictures
Every few words get their own picture (`studio/beats.py`), chosen by the storyboard agent from the actions in `studio/acts.py` and the older stagings. Each has its own sounds. `studio/gags.py` tests every shot (start, middle, end) by looking through the camera and swaps any that lose sight of the action.

## Filming speed
`poly_scene.quick` holds the fast settings, measured on the PC with `tools/speed_test.py`. `STORYLINE_CREWS` (default 3) sets how many Blenders film at once.

## Sharing the graphics card
Filming and writing take turns on one card. After every film the writer gets up to three scripts or twelve minutes (`writers_turn` in `tools/render_worker.py`) before the next film. There is no limit on how many videos can be at a station; the floor shows the one being worked on, with the rest in line behind it on the belt in the order they will be done.

## Lessons from the owner's reference recording (1 January)
- The words are picked because they can be seen: every few words is one thing being done to one real object (`SEE` and `unseen` in `studio/ideas.py`; `beats.unseen` is the check).
- Something happens in every picture, with a start and a finish. Nobody just stands holding the thing: with no action in the words he acts them out (`act`) or shows the object named (`show`).
- It happens where the words say (`beats.WHERE`).
- The thing is a character: `studio/life.py` gives it arms, shoes, a mouth, blinking, and a whole-body jolt on every sound, plus dust, loud lines and camera knocks.
- Spotless: no puddles, specks or haze outdoors, hardly any surface grain, soft sun, glow only on real lights.

## How hard the PC works
The owner chooses in Settings (`effort` in `studio/style.py`): `away` (default, two cameras, only after five minutes without a touch and never over a full-screen game), `gentle` (one camera with rests), `full` (three cameras), `off`. `guard` in `tools/render_worker.py` writes `data/worker/paused`, and Blender stops between two frames while that file exists, so nothing filmed is lost. Writing waits too, and the writers stop polishing once four scripts are waiting to be read.
