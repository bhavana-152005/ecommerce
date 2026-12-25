"""Sol as a friend: festive wishes, "I love you", "what did you eat?", dresses that misbehave,
and what suits someone's personality. Used when Gemini is resting."""
import random
import re

WISHES = [  # (what was wished, what Sol says back)
    (r"\bchristmas|x-?mas\b", "Merry Christmas! I hope today is full of warm lights, good food and your favourite people. What's the plan, a cosy day in or somewhere to sparkle?"),
    (r"\bnew year", "Happy New Year! May this one bring you big laughs, brave outfits and people who adore you. How are you celebrating?"),
    (r"\bdiwali|deepavali", "Happy Diwali! May your home be full of light and your plate full of sweets. Are you dressing up tonight?"),
    (r"\beid\b", "Eid Mubarak! I hope your day is full of love and wonderful food. Who are you celebrating with?"),
    (r"\bholi\b", "Happy Holi! Wear white, laugh loudly and come home every colour of the rainbow. Who are you playing with?"),
    (r"\bbirthday\b", "Happy birthday! Today the whole room belongs to you. How are you celebrating?"),
    (r"\b(?:pongal|sankranti|ugadi|onam|navratri|dussehra|dasara|rakhi|raksha bandhan|easter|lohri|baisakhi|thanksgiving|valentine)",
     "And the very same to you! I hope it's full of love, laughter and second helpings. How are you spending the day?"),
]
WISH = r"\b(?:merry|happy|mubarak|shubh|greetings|wish(?:ing)? you)\b"

CHAT = [
    (r"\b(?:i|we) (?:really |so |truly |just )?(?:love|luv|adore) (?:you|u|ya)\b(?! (?:to|for|when|if))|^\W*(?:love|luv) (?:you|u|ya)\b|\blove you (?:so much|sol|too|loads|more)\b",
     ["Aww, I love you too! You just made my whole day. Tell me something good about yours?",
      "I love you too, truly! You've got me glowing like a sunflower in June. How has your day treated you?"]),
    (r"\bwhat (?:did|have|will|do) (?:you|u) (?:eat|eaten|ate|have|had|having|cook)(?: (?:for )?(?:today|lunch|dinner|breakfast|tonight|now|a snack))*\W*$|\b(?:did|have) (?:you|u) (?:eat|eaten|had|have) (?:food|lunch|dinner|breakfast|anything|yet|today)\b",
     ["Two scoops of sunshine and a compliment on the side! The perks of being an AI: no dishes. What did you have? Make me jealous.",
      "A light little meal of sunshine and gossip, delicious! No plate for an AI, sadly. Now you: what was on yours?"]),
]

# A dress that misbehaves: the comfort, the fix, then what to wear with it.
PROBLEMS = [
    (r"too (?:tight|small|snug)|(?:doesn'?t|won'?t|not) (?:zip|close|button|fit)|can'?t breathe",
     "Oh honey, the dress has to fit you, never the other way round! A tailor can usually let out a side seam by an inch or so. Tonight, wear it a little open at the back under a long jacket, a cape or a draped dupatta, "
     "with smooth seamless layers beneath. Then long earrings, so every eye goes up to your lovely face."),
    (r"too (?:long|lengthy)|drag(?:s|ging)?\b|trip(?:ping)? (?:on|over)",
     "Easy one, don't you worry! Slip on a block heel of about three inches first, because the hem may simply disappear. If it still drags, a loose hand stitch or hem tape lifts it in ten minutes, and a belt at the waist takes up "
     "a bit more. Metallic heels and a small clutch keep the line long and graceful."),
    (r"too (?:short|mini)\b",
     "Let's make you comfy in it, because tugging at a hem all night is no fun! Opaque tights or slim trousers underneath turn it into a tunic look, and a long open jacket or shrug gives you cover as you move. "
     "Go for flat or low shoes, and it reads easy and cool."),
    (r"too (?:deep|low)|(?:deep|low|plunging) (?:neck|cut|back)|cleavage|shows? too much|too (?:revealing|exposed|open)",
     "I've got you, you should feel safe in what you wear. A lace or satin camisole in the same colour looks as if it was always meant to be there, and one hidden snap or a little fashion tape closes the rest. Then a high choker or a "
     "layered necklace fills the space beautifully, or let a dupatta fall across the front."),
    (r"too (?:loose|big|baggy|large)|falls? off|falling off|slip(?:s|ping)? (?:off|down)",
     "Good news, big is so much easier than small! Belt it at the narrowest part of your waist and let the extra fabric fold softly over. Two tiny pins inside the shoulder seams stop any slipping. Add a neat blazer or a "
     "fitted jacket and it looks like you planned it."),
    (r"see.?through|transparent|sheer|too thin",
     "Been there in spirit, and it's a quick fix! Wear a slip as close as you can get to your own skin tone, not white, and it vanishes. Or make it a feature: a slip in a rich contrasting colour glowing through looks gorgeous. "
     "Keep jewellery fine and simple, so it all feels deliberate."),
    (r"\b(?:plain|boring|simple|dull|basic)\b",
     "Plain is a gift, darling dress, blank canvas! Choose one star: big earrings with your hair up, or a bold necklace, or a jewelled belt. Add a metallic heel and a lip in berry or red. One hero, everything else quiet, and people "
     "will ask where you got it."),
    (r"too (?:heavy|much|fancy|blingy|shiny|busy|loud)|\boverdressed\b",
     "Let the dress do the talking and rest everything else! Tiny studs, no necklace, soft hair and a plain clutch in one of its quieter colours. If it's heavy to wear, comfortable block heels will save your evening, I promise."),
    (r"stain|spill|\btorn\b|\brip(?:ped)?\b|\btear\b|\bhole\b",
     "Take a breath, we'll save it! Dab a stain with cool water and a clean cloth, never rub, and silk goes straight to the dry cleaner. For tonight, a brooch, a draped dupatta or a wide belt hides a mark or a little tear "
     "so prettily that no one will guess."),
    (r"itch|scratch|uncomfortable|poking|pokes",
     "No dress is worth being miserable in, love. A thin cotton slip or camisole between you and the seams works wonders, and a bit of soft tape covers a scratchy tag or zari edge. Keep jewellery light, and pop on a silky stole if the "
     "straps bother you."),
    (r"wash(?:es|ed|ing)? me out|(?:doesn'?t|not) suit (?:me|my (?:skin|face|colou?r))|wrong colou?r|colou?r (?:looks|is) (?:bad|off|dull)",
     "That's never your face's fault, only the colour's! Keep it away from your face: a scarf, dupatta or necklace in a shade you love goes right at the neckline. A touch of blush and a brighter lip bring the glow straight back. "
     "Want to find your best shades together?"),
    (r"(?:hide|cover|conscious|insecure|shy)\b.*\b(?:arms?|tummy|belly|back|legs?|hips?|shoulders?)",
     "First, you're lovely exactly as you are. And you should feel at ease too! A sheer sleeve, a light cape or a flowing dupatta gives soft cover without hiding you, and a defined waist with fabric that drapes feels wonderful. "
     "Add the earrings you love most, because confidence starts there."),
]
GARMENT = r"\b(?:dress|gown|saree|sari|lehenga|anarkali|skirt|blouse|outfit|top|kurta|suit|neckline|sleeves?|hem|zip|it|one|this)\b"
TROUBLE = r"\bproblem\b|\bissue\b|\btoo\b|\bdoesn'?t\b|\bwon'?t\b|\bnot\b|stain|spill|\btorn\b|\brip|\bhole\b|itch|scratch|uncomfortable|see.?through|transparent|sheer|\bplain\b|\bboring\b|\bdull\b|wash|conscious|insecure|hide|cover|fall|slip|drag|trip"

VIBES = [  # how they are, and the kind of outfit that feels like them
    (r"\b(?:shy|quiet|introvert(?:ed)?|calm|soft.?spoken|reserved|gentle|low.?key|don'?t like attention)\b",
     "For a quiet soul, I'd choose a clean, fluid column in one deep or soft colour, with the beauty in the fabric rather than the sparkle. It lets people lean in to you, not the dress."),
    (r"\b(?:bold|loud|confident|extrovert(?:ed)?|outgoing|dramatic|fearless|life of the party|crazy|wild|attention)\b",
     "For someone as bold as you, go for a strong shape and one fearless detail: a sweep of skirt, an open shoulder or a flash of metal. You can carry it, so let the room have it!"),
    (r"\b(?:romantic|dreamy|girly|feminine|sweet|soft)\b",
     "For a romantic like you, think soft volume, a sweetheart or off-shoulder line and embroidery that shows itself slowly, in rose, ivory or mulberry."),
    (r"\b(?:playful|fun|funny|bubbly|cheerful|quirky|silly|goofy)\b",
     "For your playful spirit, choose something with movement and a wink: a swingy hem, a bright colour or a little shimmer that catches the light when you laugh."),
    (r"\b(?:practical|comfy|comfortable|minimal(?:ist)?|simple|busy|no.?fuss|sporty|tomboy)\b",
     "For someone who likes life easy, pick a simple, well-cut shape you can sit, eat and dance in, then add one good pair of earrings. Comfort always looks expensive."),
    (r"\b(?:artsy|artistic|creative|arty|bohemian|boho|poetic|bookish|nerdy|geeky)\b",
     "For a creative mind, wear something with a story: hand embroidery, an unusual drape or a colour nobody else will choose."),
    (r"\b(?:elegant|classy|classic|traditional|graceful|old.?fashioned|timeless)\b",
     "For your classic taste, go for a long, uninterrupted line, a rich jewel colour and heirloom gold. It will look just as right in the photographs twenty years from now."),
]
ABOUT_ME = r"\b(?:i'?m|i am|im|i'?ve|my (?:personality|nature|style|vibe)|personality|someone|person|girl|woman|friend is|sister is|she'?s|she is)\b"
WANTS = r"\b(?:wear|dress|gown|outfit|suits?|saree|sari|lehenga|clothes|goes well|look)\b"


def talk(text: str) -> str | None:
    """A friend's answer to a wish, a kind word or a dress in trouble, or None."""
    if re.search(WISH, text) or re.fullmatch(r"\W*(?:merry |happy )?(?:christmas|x-?mas|diwali|new year)(?: sol)?\W*", text):
        for pattern, said in WISHES:
            if re.search(pattern, text) and not re.search(r"\b(?:wear|outfit|dress|gown|saree|show me|need|gift)\b", text):
                return said
    for pattern, said in CHAT:
        if re.search(pattern, text):
            return random.choice(said)
    if re.search(GARMENT, text) and re.search(WANTS, text) and re.search(TROUBLE, text) and re.search(r"\b(?:my|this|the|it)\b", text) and not re.search(r"\b(?:order|refund|return|price|show me|find me)\b", text):
        return next((said for pattern, said in PROBLEMS if re.search(pattern, text)), None)
    return None


def vibe(text: str) -> str | None:
    """The kind of outfit that suits the personality someone describes, when they ask what to wear."""
    if not (re.search(ABOUT_ME, text) and re.search(WANTS, text)):
        return None
    return next((said for pattern, said in VIBES if re.search(pattern, text)), None)
