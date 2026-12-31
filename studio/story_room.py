"""Original short-comedy editorial room.

These are written one by one, not reconstructed clips or model-generated
performance predictions. Storyboards are deliberately limited to supported
locations, cast IDs, actions and props. Visual directions still require real
shot review: the generic renderer's pose/prop templates are not proof that
custom blocking, contact, labels, or a joke's reveal have been animated.
"""
from __future__ import annotations
from copy import deepcopy
import re

MODE = "curated_original_story_room"


def _beat(title, narration, visual, seconds, kind, location, action, *props, cast="dex"):
    return {"title":title,"narration":narration,"visual":visual,"seconds":seconds,
            "scene_type":kind,"location":location,"action":action,
            "character":cast,"props":list(props)}


def _story(ident,title,premise,mechanism,first_frame,scenes,render_note):
    return {"id":ident,"title":title,"premise":premise,"comic_mechanism":mechanism,
            "first_frame":first_frame,"scenes":scenes,"render_note":render_note,
            "duration_seconds":sum(s["seconds"] for s in scenes)}


STORIES=(
_story("luggage-groceries","My banana got priority boarding",
    "A man refuses the supermarket bag charge, buys a used suitcase instead, and accidentally has his shopping treated as airline luggage.",
    "A mundane money-saving trick follows airline baggage rules to an inconvenient destination.",
    "A single banana is visibly beside a full-size wheeled suitcase at a supermarket checkout.",
    [
      _beat("A massive workaround","My banana just got priority boarding.","Opening wide, immediately foreground the suitcase and single banana beside the checkout; Dex looks entirely sensible.",3,"intro","shop","point","suitcase","banana","checkout"),
      _beat("The ten-pence bag","They wanted ten pence for a bag. The suitcase was already mine. Financial genius.","Hold Dex's proud expression beside the suitcase and receipt, while the trivial purchase remains obvious.",5,"object","shop","point","suitcase","receipt","banana"),
      _beat("The upgrade","The bloke at the till said my shopping exceeded the hand-luggage allowance.","Establish the absurd rule with a supermarket checkout and suitcase; Dex reacts, rather than adding a fake airline worker.",5,"reaction","shop","react","checkout","suitcase"),
      _beat("It actually goes","Twenty minutes later, my banana was on a flight to Malaga.","Match-cut to the distinctive yellow banana as the cabin shot foregrounds it; cut to the airliner on the runway if needed during finishing.",5,"escalation","aircraft_cabin","point","banana",cast="none"),
      _beat("Arrivals","I went to baggage reclaim. Suitcase came out. Nothing inside.","The suitcase advances across the baggage conveyor without the banana; Dex points at the empty delivery.",5,"inspection","baggage_claim","conveyor","suitcase"),
      _beat("The holiday","Apparently the banana's got the window seat. I've got a receipt for two emergency onions.","Kitchen payoff: Dex looks from the ordinary onions to the receipt. Don't show the banana here.",5,"resolution","kitchen","sulk","onion","receipt"),
    ],"Require clear suitcase vs banana continuity. The cabin cutaway is an object shot, not an actual composite of luggage boarding; verify camera framing and animate actual contact or edits before export."),
_story("service-bell-loop","The service bell has a service bell",
    "A customer rings a service bell and discovers that every supposedly helpful bell summons another bell instead of a human.",
    "Recursive customer-service outsourcing: a literal bell chain ends at the customer's own door.",
    "A desk service bell is in extreme foreground while Dex waits behind it.",
    [
      _beat("Ring for help","This shop has outsourced ringing the bell.","On frame one, isolate the desk bell and Dex's expectant stare.",3,"intro","shop","point","bell"),
      _beat("Someone arrives","I rang it. The manager appeared with another bell.","Cut to a second service point in a station-style public waiting room; stage another bell with a receipt.",5,"object","station","point","bell","receipt"),
      _beat("Escalate it","Apparently my bell had raised a ticket with his bell.","Show Dex inspecting the receipt beside the bell; he must look annoyed, not amazed.",5,"inspection","station","react","bell","receipt"),
      _beat("The outsourcing","I asked for an actual human. They said the bell was working remotely.","Dex stands at a freestanding door outside; the bell is now beside the door. A location change makes the gag visible.",6,"escalation","street","point","door","bell"),
      _beat("I thought I'd escaped","I went home, made dinner. Then I heard a ding.","Kitchen scene with the bell next to the onions; hold an uncomfortable silence after the line.",5,"reaction","kitchen","react","bell","onion"),
      _beat("The final department","It's a customer at my front door. Apparently the ticket's been escalated to me.","Return to the door and bell. Dex's resigned face is the final beat.",5,"resolution","street","sulk","door","bell"),
    ],"Edit the service bell sound separately only with original or authorised effects. The rig does not yet animate real button contact; direct the close-up and cut for the cause-and-effect."),
_story("parcel-time","Next-day delivery, but backwards",
    "A parcel arrives a day before it was ordered, so its recipient tries to return it without breaking the delivery timeline.",
    "A customer-service time paradox with a specific visual anchor: clock, parcel and receipt.",
    "A mysterious parcel with a clock directly beside it, waiting behind a front door.",
    [
      _beat("Wrong day","My parcel came before I ordered it.","First frame: parcel and clock on the doorstep with Dex beside them; show the absurd setup straight away.",3,"intro","street","react","door","parcel","clock"),
      _beat("The evidence","It arrived Tuesday. Receipt says Thursday. Fair enough, very efficient.","Close-up the receipt and parcel in the kitchen. A custom editorial date insert is needed for the exact days.",6,"object","kitchen","point","receipt","parcel","clock"),
      _beat("The complaint","I went to return it on Wednesday. They said it hadn't been dispatched yet.","Cut to a public service counter with parcel and receipt; Dex points at the object that plainly exists.",6,"inspection","station","point","parcel","receipt"),
      _beat("The rule","I said it's right here. They said stop opening future parcels.","Hold a dry reaction close-up in the portrait setup with a recognisable parcel in the foreground; verify both fit.",5,"reaction","portrait","react","parcel"),
      _beat("Problem solved","They took the parcel and gave me the clock instead. Said they'd refunded my delivery time.","The station counter now has only the conspicuous clock and receipt. No box remains.",6,"escalation","station","point","clock","receipt"),
      _beat("The next order","Anyway, I haven't ordered anything yet. There's another parcel outside.","Return to the same door with the parcel and clock. Hold on Dex, who knows this will happen again.",5,"resolution","street","sulk","door","parcel"),
    ],"Render the dates as an original two-shot editorial insert; the generic receipt/clock model does not display custom dates. Do not claim the visual timeline is clear without that insert."),
_story("portable-parking","I own exactly one parking space",
    "A man buys a portable traffic cone believing he has found the cheapest way to reserve a private parking space.",
    "Literal ownership versus the rights a traffic cone pretends to grant.",
    "One bright orange road cone on a street; Dex gestures at it like a luxury property.",
    [
      _beat("Property ladder","I bought a parking space for twelve quid.","One conspicuous traffic cone in the middle of the road and Dex proudly presenting it, no fake car needed.",3,"intro","street","point","warning_cone"),
      _beat("The product","Well. I bought a cone. Same thing, according to every road in Britain.","Reveal the cone with the sales receipt at the shop. Dex delivers the distinction without a smile.",6,"object","shop","point","warning_cone","receipt"),
      _beat("Mobile assets","I realised I could move the space with me. Shopping? Space. Work? Space.","Move through distinct locations using the same cone as the visual match cut; no teleport effect or new vehicle required.",6,"escalation","station","point","warning_cone"),
      _beat("It comes home","I put it in front of my own door while I made lunch.","At the freestanding front door, place the cone in the entry sightline. A cut clearly establishes home.",5,"inspection","street","point","door","warning_cone"),
      _beat("The fine","Came outside. Council ticket on it. Unauthorised obstruction of my parking space.","Show cone with receipt-sized paper, not an actual fictitious council document. Hold Dex's incredulous reaction.",6,"reaction","street","react","warning_cone","receipt"),
      _beat("Ownership","They've taken the space. I still own the cone. It's parked in my kitchen.","Final grounded shot: lone orange cone by the kitchen counter while Dex makes no progress.",5,"resolution","kitchen","sulk","warning_cone"),
    ],"The paper is a neutral prop; use original overlay for the satirical ticket and avoid real council branding. Establish each location with clean cuts."),
_story("carry-on-cloud","The suitcase with a hundred millilitres of rain",
    "A man tries to take a personal forecast on a budget flight and discovers a small rain cloud exceeds the liquids allowance.",
    "Airport rules applied literally to impossible weather, culminating in a lonely flight and a weather-filled bag.",
    "A dark little cloud is visibly hovering over a suitcase at the airport.",
    [
      _beat("The confiscation","Airport security confiscated my weather.","First picture: distinct rain cloud visibly above a suitcase. Dex reacts; establish the absurd premise immediately.",3,"intro","station","react","suitcase","storm_cloud"),
      _beat("A practical objection","I bought a personal forecast. They said that cloud holds more than a hundred millilitres.","Angle to include cloud, suitcase and receipt. Play the explanation very straight; don't represent a real security process.",6,"object","station","point","storm_cloud","suitcase","receipt"),
      _beat("A solution","So I left the cloud in my hold luggage and took just the umbrella.","Match-cut to the umbrella inside the cabin; Dex has it but no cloud. Keep the recognisable yellow umbrella.",5,"inspection","aircraft_cabin","point","umbrella"),
      _beat("It's in there","On landing I watched my suitcase come down the conveyor with its own tiny thunderstorm.","Suitcase moves on the belt. Frame the storm cloud above it; the authored contact/positioning needs review.",6,"escalation","baggage_claim","conveyor","suitcase","storm_cloud"),
      _beat("Forecast","Everyone else's luggage was fine. Mine had a flood warning.","Exterior-station or arrivals cutaway to the dark cloud, bag, and Dex displaying the unused umbrella.",5,"reaction","street","react","storm_cloud","suitcase","umbrella"),
      _beat("Home and dry","I unpacked it in the kitchen. The weather's gone abroad. The rain stayed with me.","End on the cloud over the suitcase in the kitchen with a resigned Dex; emphasise the umbrella still present.",5,"resolution","kitchen","sulk","storm_cloud","umbrella"),
    ],"Weather and baggage are supported props, but this needs physically coherent rain and the same cloud silhouette across cuts. Avoid any suggestion of footage documenting real airport incidents."),
_story("no-tears-onion","The onion that charges me for crying",
    "A supermarket sells an onion that claims not to cause tears, then reveals its business model is charging per tear.",
    "A subscription economy joke that follows the literal product disclaimer into a surprisingly profitable position.",
    "Dex stands beside a pile of onions and a receipt at the supermarket.",
    [
      _beat("An expensive onion","My onion charges me for crying.","Onions and receipt are obvious on frame one, with Dex proudly presenting his purchase.",3,"intro","shop","point","onion","receipt"),
      _beat("Read the small print","It doesn't stop you crying. It just charges you a pound every time you do.","Kitchen cut with the onion and receipt; reveal the premise through performance and a clearly readable editorial caption.",6,"object","kitchen","react","onion","receipt"),
      _beat("The invoice spirals","I made dinner. By the second onion I'd accidentally gone on a monthly plan.","Establish more expensive looking receipt beside onions and Dex's disbelieving pose.",5,"escalation","kitchen","react","onion","receipt"),
      _beat("Entrepreneur","Put the onion beside my front door on Sunday night. Everyone walking past had work tomorrow.","Place onions by the freestanding door. Street context is important; do not populate false crowd animations.",7,"inspection","street","point","door","onion"),
      _beat("The investment","By Monday it had paid off the mortgage.","Return to the kitchen. Onion beside receipt; give the protagonist's reaction a little space.",4,"reaction","kitchen","react","onion","receipt"),
      _beat("The result","It's the only thing in this kitchen that can afford a house.","Static final frame of onion by the worktop with Dex's long, resentful look.",5,"resolution","kitchen","sulk","onion"),
    ],"Actual crying, chopping, subscription text and street background characters are not guaranteed by the typed renderer. Show readable reaction and original inserts; check that the onion has no unsupported facial animation."),
_story("dual-aspect-door","The cheapest flat in London",
    "A rental advert offers a studio flat with private entrance, which turns out to be a movable door in the street.",
    "Property-agent euphemisms translated into literal geometry.",
    "A fully freestanding front door on a pavement with no attached house, framed to show both sides.",
    [
      _beat("The viewing","Found the cheapest flat in London.","Wide street shot: a solitary front door with visible empty space on both sides; avoid framing it like a normal doorway.",3,"intro","street","point","door"),
      _beat("The explanation","Private entrance, no neighbours, plenty of natural light. It was a door on the pavement.","Cut around the same unmistakable door; Dex demonstrates the complete absence of walls.",6,"object","street","point","door"),
      _beat("The terminology","I asked where the rest of the flat was. He said it was open-plan.","Reaction shot back on the street. Leave generous negative space around the door; the absence is the joke.",5,"reaction","street","react","door"),
      _beat("The amenities","I moved the door to my kitchen. Now it's a one-bed with excellent access to the kitchen.","Kitchen wide with the same door against the counter, visibly out of place. Dex regards it as an improvement.",6,"escalation","kitchen","point","door"),
      _beat("Transport links","Took it to the station. Amazing transport links, apparently.","Station match-cut on the same door in an absurd waiting-room position.",5,"inspection","station","point","door"),
      _beat("The catch","Great price. If you walk through the wrong side, you're homeless.","Return to the street-wide visual and then hold Dex's dry look at the door.",5,"resolution","street","sulk","door"),
    ],"The door must read as freestanding. A specific wide angle is essential; generic close-up camera cannot convey this punchline."),
_story("express-speed","Six points on my clubcard",
    "A customer interprets the express checkout as a literal fast lane and receives what looks like a speeding penalty instead of loyalty points.",
    "Literal retail vocabulary follows road rules into a one-line loyalty-point reversal.",
    "A shopping basket approaching an express checkout with a miniature road cone.",
    [
      _beat("Too quick","I got done for speeding in the supermarket.","First frame pairs the checkout and traffic cone with Dex's shopping basket; immediately clear, no real vehicle needed.",3,"intro","shop","react","checkout","warning_cone","basket"),
      _beat("The instruction","It said express lane. I expressed. Apparently they meant fewer items.","Dex gestures towards a basket and checkout, then hold a moment on the logic.",5,"object","shop","scan","checkout","basket","banana"),
      _beat("The evidence","They've put cones around my basket and printed an incident report.","Cone, solitary shopping basket and receipt fill the frame; Dex points at the shopping roadblock.",5,"inspection","shop","point","warning_cone","basket","receipt"),
      _beat("An appeal","Got outside. I thought the basket was exempt because it's got no engine.","Street cut with the basket and cone; Dex reacts to the literal absurdity.",5,"reaction","street","react","basket","warning_cone"),
      _beat("Points","They said no. Six points, no discount.","Shop returns to the familiar checkout and receipt. Cut timing should set up the word 'points'.",4,"escalation","shop","point","receipt","checkout"),
      _beat("The loophole","On my clubcard. Still not enough for a free meal deal.","Kitchen final: an unsatisfying lone banana beside the receipt; Dex has lost the reward he wanted.",5,"resolution","kitchen","sulk","banana","receipt"),
    ],"A custom express-lane label and penalty text are editorial inserts, not implied generated UI. Do not use real supermarket names or logos."),
_story("this-way-up","The parcel took 'this way up' literally",
    "A cardboard parcel labelled this way up goes progressively higher, until the sender must collect it from an airport.",
    "One simple visual rule becomes increasingly literal each cut, ending in an absurdly mundane delivery notice.",
    "A mystery parcel with a conspicuous cloud far above it; an original upward arrow is an editorial title.",
    [
      _beat("A bad label","Never write 'this way up' too enthusiastically.","Show the parcel and a clear original upward-arrow insert in frame one. Dex points at it.",4,"intro","kitchen","point","parcel"),
      _beat("It leaves","I watched it get collected. Then it carried on upwards.","Street cut: parcel below a floating cloud, camera angle suggests the eye should follow the vertical direction.",5,"object","street","point","parcel","cloud"),
      _beat("Tracking","Tracking just said: above you. I went to the station. Still above me.","Station scene with the parcel/cloud composition, Dex responding to the absurd delivery update.",6,"reaction","station","react","parcel","cloud"),
      _beat("Really high","Eventually the parcel company said I'd need to collect it from arrivals.","Airliner establishing shot on the runway, with a scene cut before arriving at the belt.",5,"escalation","runway","takeoff","airliner",cast="none"),
      _beat("The return","I found it on the conveyor. Properly handled, apparently. Not a mark on it.","Baggage claim. Frame the box prominently beside the belt; Dex reacts. The parcel must be visibly on the belt in final production.",6,"inspection","baggage_claim","point","parcel"),
      _beat("The delivery update","Took it home. Tracking says it's still out for delivery. It's just out there.","Kitchen then street cut on the same parcel near the door; Dex looks up helplessly at the cloud.",5,"resolution","street","react","door","cloud","parcel"),
    ],"The vertical parcel movement, arrow, custom tracking messages and belt contact need actual authored shots/effects. A generic pose and static parcel alone would fail this joke; do not approve until checked."),
_story("snooze-cone","My alarm clock put me on snooze",
    "A man hits snooze one too many times and the alarm clock starts blocking his day instead.",
    "Role reversal: the person is treated as the alarm that needs delaying.",
    "Dex looks at a conspicuously large alarm clock beside a door.",
    [
      _beat("A reversal","My alarm clock put me on snooze.","First shot pairs clock and door so the viewer sees a normal object behaving like a person in charge.",3,"intro","kitchen","react","clock"),
      _beat("The start","I tried leaving for work. Clock showed seven. A warning cone was in front of the door.","Cut to the front door, cone and clock. Dex points at the bizarre obstruction.",6,"object","street","point","door","warning_cone","clock"),
      _beat("Nine more minutes","Waited nine minutes. Went back out. Cone hadn't moved.","Return to the identical location and framing; repeat the cone composition deliberately, with a more annoyed Dex.",5,"reaction","street","react","door","warning_cone"),
      _beat("A replacement","Bought a second alarm clock. Asked it to get me out of the house.","Store shot with clock and receipt. Dex displays his new purchase as the answer to the problem.",6,"inspection","shop","point","clock","receipt"),
      _beat("They team up","They've started taking it in turns. Whenever one lets me out, the other puts the cone back.","Match-cut to cone, door, and clock; depict the repeated action with editorial cuts, not imaginary extra assets.",6,"escalation","street","react","door","warning_cone","clock"),
      _beat("Workaround","I now work nights. The clock has requested a duvet.","End at the kitchen with only the alarm clock. Hold Dex's exhausted expression and don't show an unsupported duvet.",5,"resolution","kitchen","sulk","clock"),
    ],"The existing clock face is fixed; show changes with a custom clock insert or use narration without pretending the hands animate. The door-cone sightline must be clear."),
_story("paper-bananas","The two-for-one that exists only on paper",
    "A supermarket's two-for-one deal provides just one real banana and a second digital entitlement printed on a receipt.",
    "The illusion of a purchase becomes literally paper-only, ending in a consumer-health joke.",
    "One banana and one disproportionately large receipt in frame one.",
    [
      _beat("The deal","I bought two bananas. Got one and a receipt for the other.","Close, simple foreground: real banana on one side, receipt on the other. Dex's expression is a blank stare.",5,"intro","shop","point","banana","receipt","checkout"),
      _beat("The substitution","They said it's environmentally friendly. The second banana's paperless. Except the paper.","Still at the till, isolate the receipt with the banana. Leave a beat between the two sentences.",6,"object","shop","react","banana","receipt"),
      _beat("What am I eating?","Went home. Tried putting the receipt in my lunch. That's apparently not covered by the offer.","Kitchen with receipt beside the basket and actual banana. No ingestion; cut before any physical gag.",6,"reaction","kitchen","react","basket","receipt","banana"),
      _beat("The appeal","Went back for a refund. They made me queue outside for a banana that doesn't exist.","Street-side shot with empty basket and receipt; the protagonist looks at it with complete resignation.",5,"inspection","street","sulk","basket","receipt"),
      _beat("Return policy","They said they can exchange my second banana for two more paper bananas.","Back at the shop, show checkout and receipt; only the paper is present in the foreground.",5,"escalation","shop","point","receipt","checkout"),
      _beat("The payoff","I've now got a lifetime supply of bananas. On paper. And a very real potassium deficiency.","Final kitchen shot with just the receipt, empty basket and Dex's resigned face.",5,"resolution","kitchen","sulk","receipt","basket"),
    ],"The larger receipt and empty basket carry the visual joke; don't depict eating paper or medical diagnosis as fact. This is unmistakably fictional exaggeration."),
_story("lost-property-weather","I claimed the wrong lost property",
    "A traveller brings home the wrong object from lost property: not his umbrella, but the rain he associated with losing it.",
    "Ownership mismatch between an ordinary useful object and its impossible environmental counterpart.",
    "An ordinary umbrella on one side of Dex, a tiny storm cloud on the other.",
    [
      _beat("The mistake","I lost an umbrella. Got the rain back instead.","Show umbrella and small storm cloud at the station, visually distinct immediately.",4,"intro","station","react","umbrella","storm_cloud"),
      _beat("The conversation","They asked for a description. I said yellow handle, very wet. Apparently 'very wet' was enough.","Cut to Dex pointing at the cloud and evidence receipt; the umbrella is absent.",6,"object","station","point","storm_cloud","receipt"),
      _beat("The commute","It followed me all the way down the street. Nobody else was getting rained on.","Exterior cloud/Dex composition; rain must be localised to the cloud, not a full-screen weather effect.",6,"escalation","street","react","storm_cloud"),
      _beat("Home","I put it in the kitchen and went back to collect the actual umbrella.","Show the cloud above the kitchen counter and match-cut back to the station umbrella.",5,"inspection","kitchen","point","storm_cloud"),
      _beat("The recovery","They'd already sent my umbrella away. Apparently it belonged to a cloud.","Station with an empty spot beside the bell. The cloud is visually absent here; Dex regrets the decision.",5,"reaction","station","react","bell"),
      _beat("The new arrangement","It's fine. I've bought a second umbrella. It's for doing the washing up.","Kitchen final with the umbrella directly under the storm cloud. Hold on the ordinary onion and absurd practical solution.",5,"resolution","kitchen","sulk","umbrella","storm_cloud","onion"),
    ],"The joke depends on the same recognisable cloud and umbrella moving between locations. Author exact cloud-over-umbrella blocking and register rain correctly before approval."),
)


def _norm(s):
    return " ".join(re.findall(r"[a-z0-9]+",str(s).casefold()))


def _find(story_id):
    return next((story for story in STORIES if story["id"]==story_id),None)


def list_ideas(source_ids=(), used=(), limit=10):
    """Return unclaimed editorial ideas, compatible with the existing picker."""
    if type(limit) is not int or not 1<=limit<=len(STORIES):
        raise ValueError("Choose a valid number of story-room ideas.")
    blocked={_norm(value) for value in used}
    ids=list(dict.fromkeys(source_ids))
    result=[]
    for story in STORIES:
        if {_norm(story[k]) for k in ("id","title","premise")}&blocked:
            continue
        scenes=story["scenes"]
        result.append({"id":story["id"],"title":story["title"],"premise":story["premise"],
                       "hook":scenes[0]["narration"],"steps":[s["narration"] for s in scenes[1:-1]],
                       "punchline":scenes[-1]["narration"],"first_frame":story["first_frame"],
                       "comic_mechanism":story["comic_mechanism"],
                       "duration_seconds":story["duration_seconds"],"source_ids":ids,
                       "generation_mode":MODE,"render_note":story["render_note"]})
        if len(result)>=limit:
            break
    return result


def script_for(title,premise=None,reason=None):
    """Return the matching editorial script, never substitute an unrelated idea."""
    # A creator may alter a title; the retained premise is authoritative.
    # Never silently overwrite an edited premise just because its title matches.
    story=next((s for s in STORIES if (_norm(premise)==_norm(s["premise"]) if premise is not None
                                      else _norm(title)==_norm(s["title"]))),None)
    if story is None:
        return None
    scenes=deepcopy(story["scenes"])
    return {"generation_mode":MODE,"story_id":story["id"],"fallback_reason":reason,
            "narration":" ".join(s["narration"] for s in scenes),"scenes":scenes,
            "duration_seconds":story["duration_seconds"],"first_frame":story["first_frame"],
            "comic_mechanism":story["comic_mechanism"],"render_note":story["render_note"],
            "note":"Independent authored original comedy. Human humour and final shot review required; no audience prediction or claim of technical visual completion."}


def episode_payload(story_id,source_ids=()):
    story=_find(story_id)
    if story is None:
        raise ValueError("Unknown curated story ID.")
    return {"title":story["title"],"premise":story["premise"],"source_ids":list(dict.fromkeys(source_ids)),
            "custom_storyboard":{"scenes":deepcopy(story["scenes"])}}
