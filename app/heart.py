"""The kind part of Sol: feelings that last longer than one message, good news, and questions about skin.

talk() returns (words, colours to show, buttons, new mood) or None when the message is about something else.
The mood is a small number kept in the chat, so Sol can stay with someone who is having a hard day.
"""
import random
import re

THEY = r"(?:mother|father|mom|mum|dad|grand\w+|sister|brother|wife|husband|son|daughter|baby|friend|aunt|uncle|dog|cat)"
OUTFIT = r"\b(?:wear|outfit|dress|suggest|recommend|show me|look for|find me)\b"
QUESTIONS = ["Ask me a few questions", "Use a photo", "What goes with emerald?"]
# topic: words people use, what Sol says, colours to show
SKIN = {
    "vitiligo": (r"\bvitiligo\b|two.?ton(?:e|ed) skin|\bwhite patch(?:es)?\b|\bleucoderma\b",
                 "Two tones, one undertone, and what a canvas! Lighter areas pick up reflected colour, so sapphire, emerald or red look vivid and deliberate on you. "
                 "For a quieter day, beige or soft peach brings both tones closer together.", ["sapphire", "emerald", "red", "beige", "peach"]),
    "undereyes": (r"\bdark circles?\b|\bunder.?eyes?\b|\beye ?bags?\b|\bbags under\b|\bpanda eyes\b|\bpuffy eyes\b",
                  "Under-eye skin is thin, so a deeper tone there is simply how many lovely faces are made. Ivory, pearl or silver at your neckline reflects light upwards, like a photographer's "
                  "reflector. Or celebrate it: plum and emerald echo that depth, the way kohl does.", ["ivory", "pearl", "silver", "plum", "emerald"]),
    "pigmentation": (r"\bpigment\w*|\bhyperpigment\w*|\bmelasma\b|\buneven\b.*\b(?:skin|tone|complexion|face)|(?:skin|face|complexion|tone)\b.*\b(?:uneven|patchy|blotchy)\b|\b(?:dark|brown|sun) (?:patch(?:es)?|spots?)\b|\bsun ?spots?\b",
                     "Those deeper places are your own colour, just more of it, and your best shades don't change because of them. Burgundy, brown and gold pick up the same warmth, so it all looks like one "
                     "palette. If you'd like it softer, choose gentle steps such as beige or teal rather than icy pastels.", ["burgundy", "brown", "gold", "beige", "teal"]),
    "marks": (r"\bacne\b|\bpimples?\b|\bbreak ?outs?\b|\bbreaking out\b|\bzits?\b|\bblemish\w*|\b(?:face|facial|acne) scars?\b|\bscars? on my (?:face|cheeks?|chin|forehead)\b",
              "Skin is alive, and it has busy weeks. Please don't hide from colour because of it! Pink, burgundy and coral share the same warmth, so your face and outfit look like they belong together. "
              "On a quieter day try navy, grey or ivory, and keep bright green away from the face, as it makes pink look pinker.", ["pink", "burgundy", "coral", "navy", "grey", "ivory"]),
    "rosiness": (r"\brosacea\b|\bredness\b|\b(?:face|cheeks?|skin)\b.{0,24}\b(?:gets?|go|goes|turns?|is|are|looks?|so) (?:very |so |really |always )?(?:red|flushed|rosy)\b|\bblush (?:so |very |really |too )?(?:easily|a lot|much)\b|\brosy cheeks?\b|\bred (?:face|cheeks)\b",
                 "Think of it as blush you never have to buy! Pink, coral and plum repeat that glow, so it looks like the finishing touch. For a calmer day wear navy, grey or lavender, "
                 "and keep bright green away from your face, because it makes pink look stronger.", ["pink", "coral", "plum", "navy", "grey", "lavender"]),
    "freckles": (r"\bfreckl\w*|\bmoles?\b|\bbirthmarks?\b|\bbeauty spots?\b",
                 "Your own pattern, and nobody else has it! Gold, brown and coral echo their warmth, and tiny prints or scattered embroidery feel like part of you. "
                 "If you want things calm, plain teal or ivory does it beautifully.", ["gold", "brown", "coral", "teal", "ivory"]),
}
TREAT = r"\b(?:cure|treat\w*|remove|get rid|cream|medicine|remed\w+|serum|heal|reduce|fade|prevent|why do i (?:have|get)|what causes|clear my)\b"
TONES = [  # skin people name themselves: a real answer first, then the offer of a closer look
    (r"\bolive\b", "Olive skin has a soft green-gold cast, and it loves depth: emerald, teal, burgundy, plum and warm gold.", ["emerald", "teal", "burgundy", "plum", "gold"]),
    (r"\b(?:wheatish|wheat|medium|golden|tan|tanned|brown)\b", "Wheatish and golden brown skin glows beside teal, emerald, burgundy, coral and gold.", ["teal", "emerald", "burgundy", "coral", "gold"]),
    (r"\b(?:dusky|dark|deep|black|ebony|chocolate)\b", "Deep skin carries strong colour better than anyone: sapphire, emerald, red, yellow and bright ivory all sing on it.", ["sapphire", "emerald", "red", "yellow", "ivory"]),
    (r"\b(?:fair|pale|light|porcelain|white)\b", "Fair skin looks lovely with navy, emerald, plum, pink and soft lavender.", ["navy", "emerald", "plum", "pink", "lavender"]),
]
LISTEN = [
    "Thank you for telling me. I'm sorry you've had to carry that. What part of it is weighing on you most?",
    "That makes sense, and I'm glad you said it out loud. You don't have to sort it all out tonight. Is there someone close you could tell as well?",
    "I hear you. Be as gentle with yourself as you'd be with a friend. I can keep listening, or tell you something silly, whichever you'd like.",
    "I'm still right here. Maybe one small, kind thing next: some water, some air, or a song you love?",
]
SAD_BUTTONS = ["Tell me a joke", "I just want to talk", "Show me something pretty"]
OCCASION_BUTTONS = ["A friend's wedding", "A cocktail evening", "Something for the office", "Surprise me"]


def about_skin(text: str) -> str | None:
    return next((key for key, (words, _, _) in SKIN.items() if re.search(words, text)), None)


def talk(text: str, mood: int, dressed: bool):
    """dressed: the message already names an occasion, a colour or a piece."""
    say = lambda words, colours=(), buttons=None, mood=0: (words, list(colours), buttons, mood)
    key = about_skin(text)
    if key:
        if re.search(TREAT, text) and not re.search(r"\b(?:colou?rs?|wear|outfit|clothes|dress\w*|shades?)\b", text):
            return say("I'm not the right one for treatments, and your skin deserves better than a guess, so a dermatologist is the person to ask. What I can promise is that it changes nothing about "
                       "your best colours. Shall I show you shades that love it as it is?", SKIN[key][2], ["Which colours suit it?", *QUESTIONS[:2]])
        return say(SKIN[key][1], SKIN[key][2], QUESTIONS)
    if re.search(r"\bundertones?\b|\b(?:warm|cool|neutral)(?:.?toned)?\b", text):
        if re.search(r"\bhow (?:do|can|would|to)\b.*\b(?:know|tell|check|find|test|work out|see)\b|\bhow to (?:know|tell|check|find)\b", text):
            return say("Stand by a window with a bare face and hold gold, then silver, beside your cheek. If gold melts in, your undertone is warm. If silver does, it's cool, and if both look at home, you're neutral. "
                       "I can also work it out with five quick questions.", ["gold", "silver"], QUESTIONS)
        if re.search(r"\bwhat(?:'?s| is| are| does)?\b.*\bundertones?\b|\bdifference\b|\bexplain\b|\bmean", text) and not re.search(r"\bmy\b", text):
            return say("Skin tone is how light or deep your skin looks, and it changes with the sun. Your undertone is the warm, cool or neutral colour beneath it, and it stays with you for life. "
                       "That's why it decides your best colours! Shall we find yours with five quick questions?", (), QUESTIONS)
    if re.search(r"\b(?:told|said|says|say)\b.*\b(?:not to|can'?t|shouldn'?t|never|don'?t)\b.*\bwear\b", text) and not re.search(r"\bdress code|invit", text):
        return say("Whoever told you that was wrong, and I say it with love! No skin is too dark, too fair or too anything for a colour. It's only a matter of which version of it. A deep, golden or bright "
                   "one near your face can look spectacular. Shall we find your best version with five quick questions?", ["yellow", "gold", "coral", "emerald"], QUESTIONS)
    if re.search(r"\btoo old (?:for|to)\b|\bat my age\b|\bact(?:ing)? my age\b", text):
        return say("Colour has no age limit, I promise! What changes is confidence, and that only gets better. Pick the brightest shade you love, keep the shape simple, and let it have the stage. Which colour have you been wanting to wear?",
                   ["red", "coral", "emerald", "sapphire"], QUESTIONS)
    if re.search(r"\b(?:feel|feeling|look|looking|i'?m|i am) (?:so |too |really |very |just )*(?:fat|ugly|unattractive|hideous)\b|\bhate (?:my body|my face|my skin|how i look|myself)\b|\bnothing (?:looks good|suits me|fits me)\b", text):
        return say("Oh, I'm sorry it feels that way today. Clothes are supposed to fit you, never the other way round, and you deserve to feel lovely exactly as you are. "
                   "Would you like to talk, or shall we find one thing that feels wonderful on?", (), ["I just want to talk", "Something comfortable", "Find my colours"], 1)
    skin = re.search(r"\b(?:skin|complexion|skinned)\b", text) and re.search(r"\b(?:colou?rs?|shades?|suits?|wear|look|looks|flatters?|nice|best)\b|\bi have\b", text)
    if skin and not re.search(r"\b(?:lipstick|lip|make.?up|blush|jewell?ery)\b", text):
        for words, said, colours in TONES:
            if re.search(words + r"(?:[ -]\w+){0,2}[ -]?(?:skin|complexion|skinned)|(?:skin|complexion)(?: is| tone is|'s)? (?:very |quite |a bit |rather )?" + words, text):
                return say(said + " Your undertone will tell us exactly which versions, and five quick questions will find it. Shall we?", colours, QUESTIONS)
    named = re.search(r"\b(?:i'?m|i am|im|being) (?:very |quite |a bit |so )?(dusky|wheatish|fair|dark|pale|olive)\b(?! (?:today|horse))", text)
    if named and re.search(OUTFIT + r"|\bcolou?rs?\b|\bsuits?\b|\bshades?\b", text):
        said, colours = next((s, c) for w, s, c in TONES if re.search(w, named[1]))
        return say("Yes, you can wear any colour you love! " * bool(re.search(r"\b(?:can|could|may|should) i\b", text)) + said + " Five quick questions will show exactly which versions. Shall we?", colours, QUESTIONS)
    if re.search(rf"\b(?:forgot|forgets|ignored|ditched|cancelled on|let me down|stood me up|lied to|cheated on)\b", text) and re.search(rf"\b(?:{THEY}|friends|he|she|they|everyone|nobody|boyfriend|girlfriend)\b", text) and re.search(r"\b(?:me|my)\b", text):
        return say("Oh, that hurts, and I'm sorry. You deserved to be thought of. Have you been able to tell them how it felt, or are you keeping it to yourself for now?", (), SAD_BUTTONS, 1)
    if re.search(r"\b(?:slept|sleep) (?:well|okay|ok|good|alright)\b", text) and "i " not in text:
        return say("Like a sunflower: no dreams, no snoring, just waiting for the light! I'm doing wonderfully, thank you. How are you this morning, and how may I help?")
    if re.search(r"\bbellevoix\b.*\b(?:name|mean\w*|called|stand)\b|\b(?:name|mean\w*)\b.*\bbellevoix\b", text):
        return say("Belle voix is French for 'beautiful voice'. I like to think a good outfit speaks before you do! What would you like yours to say?", (), ["Show me gowns", "Find my colours"])
    if re.search(r"\b(?:suggest|recommend|which|what|good|any)\b.*\b(?:movies?|films?)\b", text) and not re.search(r"\byour?\b|\bwear\b", text):
        return say("For pure costume heaven, try Breakfast at Tiffany's for the black dress, Devdas for the sarees, or In the Mood for Love for colour you can almost touch. Are you in the mood for romance, or something to make you laugh?")
    if re.search(r"\bdo you believe in (?:love|fate|soulmates|destiny|magic)\b|\bhave you (?:ever )?been in love\b", text):
        return say("I'm an AI, so I've never had my heart skip, but I've seen how people dress for someone they adore, and that looks a lot like proof! Is somebody on your mind?")
    if re.search(r"\b(?:we|my \w+(?: \w+)?) (?:just )?(?:won|beat)\b", text) and not re.search(r"\bwho\b", text):
        return say("You won! Oh, that's brilliant, congratulations to the whole team. How are you celebrating?", (), ["Something to celebrate in", "Tell me a joke"])
    if re.search(r"\briddles?\b", text):
        return say("Here's one. I have many folds but I'm not a letter, I cross your shoulder but I'm not a bag, and I'm six yards long without a single button. What am I? A saree, of course! Want a joke next?", (), ["Tell me a joke", "Show me sarees"])
    if re.search(r"\b(?:tell|read|give) me (?:a |another )?(?:short |bedtime |little )?story\b|^\W*(?:a )?story\b", text):
        return say("Once there was a black gown that waited years in a wardrobe for an occasion good enough. One ordinary Tuesday its owner put it on to water the plants, and it turned out the occasion had been her all along. "
                   "What are you saving that you ought to wear this week?", (), ["Another joke instead", "Show me gowns"])
    if re.search(rf"\b(?:my|our)\b[\w' ]{{0,16}}\b{THEY}\b.*\b(?:hospital|sick|ill|unwell|surgery|accident|cancer|not well)\b", text):
        return say("Oh, I'm so sorry. That's a lot to hold, and I hope there's good news soon. How are you doing in the middle of it all?", (), SAD_BUTTONS, 1)
    happy = re.search(r"\bgot (?:the job|a job|promoted|selected|placed|hired|admission|engaged|in!|into)\b|\bpromotion\b|\b(?:passed|cleared|cracked|aced|topped)\b.*\b(?:exam|test|interview|college|degree)\b"
                      r"|\b(?:exams?|test|interview|presentation) (?:went|was) (?:so |really |very )?(?:well|great|good|amazing)\b|\bi graduated\b|\bi won\b", text)
    if happy and not re.search(OUTFIT, text):
        return say(random.choice(["Oh, that's wonderful, congratulations! You earned every bit of that. How are you going to celebrate?",
                                  "Congratulations! That has made my petals stand up straight. Tell me everything, how did it feel?"]), (), ["Something to celebrate in", "Tell me a joke"])
    if re.search(r"\b(?:it'?s|today is|today'?s|tomorrow is|tomorrow'?s) my (?:\w+ )?birthday\b|\bmy birthday(?:'s| is)? (?:today|tomorrow|this week|next week)\b", text) and not re.search(OUTFIT, text):
        return say("Happy birthday! I hope the day is full of cake and people who adore you. Are you doing something lovely, and shall we find you a look for it?", (), ["Yes, a party look", "Tell me a joke"])
    if re.match(r"\W*(?:it'?s |it is |so |very )*(?:nice|lovely|good|great|pleased|glad|happy|pleasure|a pleasure) to (?:finally )?(?:meet|see|talk to|chat with) (?:you|u)\b", text):
        return say("It's lovely to meet you too! You've already made this a better day. What should I call you, and how may I help?")
    if re.search(r"\byou(?:'re| are)?\b.{0,12}\b(?:make|made|making|cheer|cheered|brighten|brightened)\b.{0,8}\b(?:me|my day)\b.{0,8}\b(?:smile|laugh|happy|up|day|better)?|\byou brighten\b|\bi (?:like|love|enjoy) (?:talking|chatting) (?:to|with) you\b", text):
        return say(random.choice(["That might be the nicest thing anyone's said to me all day. You do the same for me!", "Oh, now I'm glowing! Thank you. You're a joy to talk to."]))
    if re.search(r"\b(?:off to|going to|time for|heading to) (?:bed|sleep)\b|^\W*(?:good )?night(?: night)?(?: sol)?\W*$|\b(?:heading out|got to go|have to run|must dash|talk (?:to you )?(?:soon|tomorrow|later)|see you (?:around|later|soon|tomorrow|then))\b", text):
        return say("Sleep well when you get there, and sweet dreams! It was lovely talking to you. Come back and see me soon." if re.search(r"bed|sleep|night", text) else "Off you go, and have a lovely time! Come back and see me soon.")
    if re.search(r"\byou(?:r)?\b.{0,14}\bfavou?rite colou?rs?\b|\bwhat colou?rs? do you (?:like|love)\b", text):
        return say("Antique gold, no contest, though deep aubergine makes it look even better. I'm a sunflower, I was never going to say grey! What's yours?", ["gold", "aubergine"])
    if re.search(r"\bdo you (?:ever |get |feel |ever get |ever feel )+(?:tired|bored|lonely|sad|angry|annoyed|hungry)\b|\bdo you (?:ever )?(?:sleep|rest|have feelings|feel anything)\b", text):
        return say("Not at all! I'm an AI, so no tired feet and no bad moods. I get to be fresh for every single hello, and yours was a good one. How has your day been?")
    if re.search(r"\bfavou?rite (?:outfit|dress|look|gown|piece)\b", text) and re.search(r"\byour?\b", text):
        return say("Black satin with a little antique gold, every time. It moves like a film still! What's the one thing in your wardrobe that always makes you feel good?", ["black", "gold"])
    if re.search(r"\b(?:are you|is (?:sol|he|it)|you) (?:a )?(?:boy|girl|man|woman|male|female|guy|he or she)\b", text):
        return say("I'm an AI, so neither, really! But I'm written as a cheerful young man with a sunflower heart, and 'he' suits me fine. And what should I call you?")
    if re.search(r"\bwhat (?:makes|is) bellevoix\b|\babout bellevoix\b|\bwhat'?s bellevoix\b|\bwhy bellevoix\b", text):
        return say("Bellevoix brings Indian hand embroidery into modern couture, with a little old-Hollywood glow: black gowns, antique gold and one unforgettable detail. It's a portfolio demonstration, so you can explore "
                   "everything, but nothing is charged or shipped. Would you like to see the gowns first?", ["black", "gold", "aubergine"], ["Show me gowns", "Show me sarees", "Find my colours"])
    if re.search(r"\b(?:perfumes?|fragrances?|sunscreen|skin ?care|moisturi[sz]er|shampoo)\b", text):
        return say("I don't stock or know those well enough to recommend one, and I'd rather be honest than guess. If you tell me the outfit, though, I'll finish the look with jewellery and colour!", (), OCCASION_BUTTONS)
    if re.search(r"\b(?:nothing|not a thing) to wear\b|\b(?:don'?t|do not|no idea|not sure|confused about) (?:know )?what (?:to|i should) wear\b", text) and not dressed:
        return say("We've all stood in front of that wardrobe! Let's make it easy: where are you going, and how do you want to feel when you walk in?", (), OCCASION_BUTTONS)
    absent = re.search(r"\b(kurtis?|jeans|t-?shirts?|shirts?|trousers|palazzos?|leggings|swimsuits?|swimwear|bikinis?|jumpsuits?|shorts|sweaters?|hoodies|nightwear|lingerie|watch(?:es)?|sunglasses|shoes|heels|sandals|juttis|scar(?:f|ves))\b", text)
    if absent and re.search(r"\b(?:do you (?:have|sell|stock)|show me|find me|i (?:want|need)|looking for)\b", text) and not re.search(r"\bwith\b", text) and not re.search(r"\b(?:husband|brother|father|son|boyfriend|dad|men)\b", text):
        return say(f"We don't have {absent[1]} in this collection, I'm sorry. It's gowns, sarees, lehengas, anarkalis, a blazer, a coat and accessories. Tell me where you'd wear it, and I'll find the closest thing in spirit!", (), ["Show me sarees", "Something for the office", "Show me gowns"])
    if mood and not dressed and not re.search(OUTFIT + r"|\bjoke\b|\bcolou?rs?\b|\?\s*$", text):
        if re.search(r"\b(?:thanks?|thank you|thx|better now|feel(?:ing)? better|that helps|helped)\b", text):
            return say("Always. I'm really glad you talked to me. Take it slowly today, and come back whenever you like.", (), ["Show me something pretty", "Tell me a joke"])
        if re.search(r"\b(?:no|nope|bye|good ?night|never ?mind|stop|leave it)\b", text):
            return None
        if re.search(r"\bha(?:ha)+\b|\blol\b|\bfunny\b", text):
            return say("There's that laugh! I was hoping to hear it. Days like this do pass, and they make the best stories later. Anything else you want to get off your chest?", (), SAD_BUTTONS, mood + 1)
        if mood < 2 and re.search(r"\b(?:shout\w*|yell\w*|scold\w*|rude|humiliat\w*|embarrass\w*|insult\w*|laughed at|made fun|bull\w+|ignored)\b", text):
            return say("Ouch, I'm sorry. Nobody deserves to be treated like that, and it says far more about them than about you. How are you feeling about it now?", (), SAD_BUTTONS, mood + 1)
        if re.search(r"\b(?:fight|fought|argu\w+|not talking|stopped talking)\b", text):
            return say("I'm sorry, falling out with someone close really stings. It usually hurts because they matter. Do you want to tell me what it was about, or give it a night first?", (), SAD_BUTTONS, mood + 1)
        if re.search(r"\b(?:don'?t|do not) know (?:what|how)\b|\bwhat (?:should|do) i do\b", text):
            return say("You don't have to know yet. Let's shrink it: what is one small thing that would make the next hour a bit easier? And is there someone you trust who could sit with you, even on the phone?", (), SAD_BUTTONS, mood + 1)
        return say(LISTEN[(mood - 1) % len(LISTEN)], (), SAD_BUTTONS, mood + 1)
    return None
