"""What Sol knows beyond the shop.

GLOSSARY   fashion terms, people and dress codes, explained the way a good stylist would
exact()    answers that can be worked out: sums, conversions, time, dates, a coin, a die
EVERYDAY   everything else people ask, each with a reply that fits the question. Where Sol cannot
           know the answer (news, scores, prices, medical advice) he says so instead of guessing.
"""
import ast
import operator
import random
import re
from datetime import datetime, timedelta, timezone

INDIA = timezone(timedelta(hours=5, minutes=30))

# (words that name it, explanation)
GLOSSARY = [
    (r"zardo[zs]i", "Zardozi is raised hand embroidery in gold or silver-toned metal thread, often with sequins and beads. It came to India with Persian roots and flourished "
     "under the Mughals. Because the work is heavy and bright, keep the rest of the look quiet."),
    (r"\bzari\b", "Zari is metallic thread, traditionally fine silver or gold wound around silk, woven into borders and brocades. Store it in cotton, never plastic, so it doesn't tarnish."),
    (r"banarasi|benarasi", "A Banarasi is a silk brocade from Varanasi, known for dense zari and Mughal-inspired florals. It has real presence, so one is plenty: simple blouse, low bun, good earrings."),
    (r"kan(?:jee|chi|ji)(?:varam|puram)", "A Kanjeevaram is a heavy mulberry-silk saree from Kanchipuram in Tamil Nadu, famous for its strong borders in contrasting colours. It drapes in crisp, sculptural folds."),
    (r"chanderi", "Chanderi is a light, sheer weave from Madhya Pradesh, usually silk with cotton, with a soft glow. It's lovely for daytime functions when a heavy silk would be too much."),
    (r"chikan(?:kari)?\b", "Chikankari is delicate hand embroidery from Lucknow, traditionally white thread on fine white cloth. It's elegance in a whisper, perfect for hot afternoons."),
    (r"bandh(?:ani|ej)", "Bandhani is tie-dye from Gujarat and Rajasthan: tiny pinches of cloth are tied by hand before dyeing, leaving patterns of dots. It brings joy to a festive look without any heavy work."),
    (r"\bikat\b", "Ikat means the threads are tied and dyed before weaving, so the pattern has softly blurred edges. It reads modern and artistic, so pair it with plain pieces."),
    (r"phulkari", "Phulkari means flower work: bright silk-thread embroidery from Punjab, traditionally on shawls and dupattas. Let it be the colour in an otherwise plain outfit."),
    (r"gota ?patti", "Gota patti is appliqué in shiny ribbon, a Rajasthani craft. It gives plenty of glitter for very little weight, which is why it's loved for mehendi and haldi."),
    (r"pashmina", "Pashmina is very fine cashmere, combed from goats in the Himalayan region and spun into shawls that are warm but almost weightless."),
    (r"kundan", "Kundan is an Indian way of setting stones, often glass or gems, in highly refined gold foil. It looks regal and glows softly rather than sparkling. Wear it with silk and a simple neckline."),
    (r"polki", "Polki means uncut natural diamonds, used in their raw, flat form. They glimmer rather than sparkle, which gives an heirloom feel."),
    (r"meenakari", "Meenakari is coloured enamel fused onto metal, often hidden on the back of kundan pieces as a secret for the wearer."),
    (r"jhumkas?|jhumki", "Jhumkas are bell-shaped earrings, usually with tiny beads or pearls along the rim. If they're large, skip the necklace and put your hair up."),
    (r"maang ?tikka", "A maang tikka is a pendant worn on the hair parting so it rests on the forehead. It suits a centre parting and simple earrings."),
    (r"\bpotli\b", "A potli is a small drawstring pouch bag, often embroidered. It's the natural partner for a saree or lehenga."),
    (r"\bpallu\b", "The pallu is the loose, decorated end of a saree that falls over the shoulder. Pinned in pleats it looks neat; left open it looks romantic."),
    (r"anarkali", "An anarkali is a long, fitted top that flares out from the waist like a gown. It flatters nearly everyone and moves beautifully."),
    (r"\blehengas?\b", "A lehenga is a full, flared skirt worn with a short blouse and a dupatta. The skirt does the talking, so choose either the necklace or the earrings as the hero."),
    (r"satin.*silk|silk.*satin", "Silk is a fibre and satin is a weave, so they answer different questions. Satin can be woven from silk or from polyester. Silk satin breathes and has a soft, deep shine; "
     "polyester satin is shinier, warmer to wear and easier to look after."),
    (r"\bchiffon\b.*georgette|georgette.*chiffon", "Both are sheer and float, but chiffon is smoother and more transparent, while georgette is crinkled, slightly heavier and easier to drape. For your first saree, choose georgette."),
    (r"\bsatin\b", "Satin is a weave with a glossy face and a dull back, made from silk or synthetic thread. It catches light beautifully, so keep the shape simple and iron it from the inside."),
    (r"\borganza\b", "Organza is a thin, crisp, see-through fabric. It holds volume, so it's wonderful for sleeves and ruffles, and a little unforgiving if you like things clingy."),
    (r"\bgeorgette\b", "Georgette is a light, slightly crinkled fabric with a lovely fall. It's forgiving and easy to drape, which makes it a favourite for sarees."),
    (r"\bchiffon\b", "Chiffon is a light, sheer fabric that floats when you move. It's romantic and cool to wear, but it usually needs a lining."),
    (r"\bcrepe\b", "Crepe has a fine, pebbled surface and a fluid drape. It's matte, barely creases and always looks expensive."),
    (r"\bvelvet\b", "Velvet has a short, dense pile that drinks in light, so colours look deeper. Save it for evenings and winter, and never iron the pile."),
    (r"\btulle\b", "Tulle is fine netting, the stuff of ballet skirts and veils. Layers of it make volume without weight."),
    (r"\bbrocade\b", "Brocade is a rich fabric with a raised pattern woven in, often in metallic thread. It has enough personality on its own, so keep jewellery simple."),
    (r"\bbias[- ]?cut\b|cut on the bias", "Cut on the bias means the fabric is used diagonally, so it stretches and skims the body. Madeleine Vionnet made it famous, and old Hollywood adored it."),
    (r"sweetheart (?:neck(?:line)?)?", "A sweetheart neckline curves over the bust like the top of a heart. It's romantic, it frames the collarbones, and it loves a short necklace or none at all."),
    (r"\bhalter\b", "A halter fastens around the neck and leaves the shoulders bare. Wear your hair up, choose good earrings and skip the necklace."),
    (r"\bboat ?neck|bateau", "A boat neck runs straight across from shoulder to shoulder. It's elegant and widens the shoulder line, so let earrings do the work."),
    (r"\bmermaid\b|trumpet (?:gown|dress|skirt)", "A mermaid shape hugs the body to the knee, then flares. It's pure drama. Sit, walk and climb a step in it before you buy it!"),
    (r"\ba[- ]line\b", "An A-line is fitted at the waist and widens gently to the hem, like the letter A. It suits almost every figure."),
    (r"\bempire (?:waist|line)", "An empire waist sits just under the bust and lets the skirt fall long from there. It lengthens the legs and is very comfortable."),
    (r"\bsheath\b|\bcolumn (?:gown|dress)\b", "A column or sheath falls straight down with little flare. It's clean, modern and makes you look taller."),
    (r"\bpeplum\b", "A peplum is a short flared strip at the waist of a top or jacket. It marks the waist nicely; pair it with something slim below."),
    (r"\bwhite tie\b", "White tie is the most formal dress code there is: a full-length ball gown, usually with fine jewellery, and long gloves if you like. For men it means a tailcoat."),
    (r"\bblack tie\b", "Black tie means formal evening dress: a floor-length gown or a very polished long dress, with a tuxedo for men. In India, a fine silk saree or an elegant lehenga is just as right."),
    (r"\bcocktail (?:attire|dress code|dress)\b", "Cocktail attire sits between office and gala: a knee to midi-length dress, a sleek jumpsuit or a light saree. Add one bit of sparkle and stop there."),
    (r"\bsemi.?formal\b", "Semi-formal sits just below black tie: a knee-length or midi dress, an elegant jumpsuit or a light saree, with polished shoes. Save the full train and the tiara for another night."),
    (r"\bsmart casual\b", "Smart casual means relaxed but clearly considered: good trousers or dark denim, a crisp top, a blazer and clean shoes. If you'd wear it to the gym or a gala, it isn't smart casual."),
    (r"\bbusiness (?:formal|casual|professional)\b", "Business formal is a tailored suit or structured dress in a quiet colour. Business casual loosens that: a blazer with trousers, or a neat dress, and no trainers unless you know the office."),
    (r"\bdress codes?\b", "Dress codes, from strictest down: white tie, black tie, cocktail, smart casual, casual. Tell me which one is on your invitation and I'll translate it into an outfit."),
    (r"capsule wardrobe", "A capsule wardrobe is a small set of pieces that all work together, often around thirty. Start with two neutrals you love, add one accent colour, "
     "then buy only what goes with at least three things you own."),
    (r"haute couture", "Haute couture is clothing made to measure and largely by hand. In France the name is protected by law, and only approved houses may use it."),
    (r"pr[eê]t[- ]?[aà][- ]?porter|ready[- ]to[- ]wear", "Prêt-à-porter means ready-to-wear: designer clothes made in standard sizes, rather than fitted to one person like couture."),
    (r"\bfast fashion\b", "Fast fashion copies trends quickly and cheaply, usually at a cost to workers and the planet. The best answer is an old one: buy less, choose well and wear it often."),
    (r"sustainable fashion|slow fashion", "Sustainable fashion means clothes made with care for people and the planet, and worn for years. Handloom, repair, renting and re-wearing all count."),
    (r"little black dress|\blbd\b", "The little black dress is a simple black dress that works almost anywhere. Chanel made it chic in the 1920s and Audrey Hepburn made it immortal in Breakfast at Tiffany's."),
    (r"\bundertones?\b(?=.*(?:mean|is|what))", "Your undertone is the steady tint beneath your skin's surface: golden, rosy, or balanced between them. It doesn't change with a tan, and it decides which colours light you up. "
     "I can help you find yours with a few questions or a photo."),
    (r"\bcolou?r blocking\b", "Colour blocking means wearing two or three solid, contrasting colours together. Keep the shapes clean and let one colour lead."),
    (r"coco chanel|gabrielle chanel|\bchanel\b", "Gabrielle “Coco” Chanel, 1883 to 1971, was the French designer who freed women from corsets with jersey, tweed suits and the little black dress. Her lesson still holds: simplicity is a luxury."),
    (r"\bdior\b", "Christian Dior was the French designer whose 1947 New Look brought back tiny waists and full skirts after the war. If you like an hourglass shape, you like Dior."),
    (r"yves saint laurent|\bysl\b", "Yves Saint Laurent was the designer who put women in tuxedos with Le Smoking in 1966. He proved that tailoring can be as seductive as a gown."),
    (r"\bgivenchy\b", "Hubert de Givenchy was the French couturier who dressed Audrey Hepburn, on screen and off. His signature was clean lines and quiet confidence."),
    (r"audrey hepburn", "Audrey Hepburn was the film star who made simplicity glamorous: boat necks, slim trousers, ballet flats and Givenchy. Copy the restraint rather than the outfit."),
    (r"edith head", "Edith Head was Hollywood's great costume designer, with eight Academy Awards. She understood that clothes should tell you who someone is before they speak."),
    (r"sabyasachi", "Sabyasachi Mukherjee is a designer from Kolkata, known for opulent bridal wear, rich reds and a deep love of Indian handcraft."),
    (r"manish malhotra", "Manish Malhotra is a Mumbai designer who began as a film costume designer, known for glamorous, sparkling lehengas and sarees."),
    (r"ritu kumar", "Ritu Kumar is one of India's pioneering designers, celebrated for reviving traditional hand-block prints and embroidery."),
    (r"(?:real|pure|original|genuine|fake) silk", "Real silk feels warm quickly in your hand, has a soft shine that shifts colour in the light, and shows tiny irregularities in the weave. "
     "Synthetic silk shines evenly and stays cool. For Indian silk, look for the Silk Mark label."),
    (r"old hollywood", "Old Hollywood glamour is bias-cut satin, side-swept waves, red lips and one good piece of jewellery. The secret is restraint: everything is polished and nothing shouts."),
]
ASKS_MEANING = (r"\b(?:what(?:'?s| is| are| does| do)?|who(?:'?s| is| was)?|explain|define|meaning|difference|differ|tell me about|describe|history of|how (?:do|can) (?:i|you) (?:tell|spot|know|check|identify))\b")
NOT_MEANING = r"\b(?:should i|can i|do i|to wear|goes? with|go with|matches?|suits?|made of|show me|price|cost|for me|your|you sell|size|colou?rs? (?:goes?|for|with))\b"


def explain(text: str) -> str | None:
    """A fashion term, when the question is about its meaning."""
    if not re.search(ASKS_MEANING, text) or re.search(NOT_MEANING, text):
        return None
    return next((line for pattern, line in GLOSSARY if re.search(pattern, text)), None)


OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv, ast.USub: operator.neg}


def _value(node):
    if isinstance(node, ast.Constant) and type(node.value) in (int, float):
        return node.value
    if isinstance(node, ast.BinOp) and type(node.op) in OPS:
        return OPS[type(node.op)](_value(node.left), _value(node.right))
    if isinstance(node, ast.UnaryOp) and type(node.op) in OPS:
        return OPS[type(node.op)](_value(node.operand))
    raise ValueError


def _tidy(value: float) -> str:
    return f"{value:,.0f}" if abs(value - round(value)) < 1e-9 else f"{value:,.2f}".rstrip("0").rstrip(".")


def exact(text: str) -> str | None:
    """Things with one right answer."""
    plain = re.sub(r"(?<=\d),(?=\d{2,3}\b)", "", text)
    share = re.search(r"(\d+(?:\.\d+)?)\s*(?:%|percent|per cent) (?:of|off(?: of)?) (?:rs\.? ?|₹ ?)?(\d+(?:\.\d+)?)", plain)
    if share:
        part, whole = float(share[1]) / 100 * float(share[2]), float(share[2])
        if " off" in share[0]:
            return f"{share[1]}% off {_tidy(whole)} saves you {_tidy(part)}, so you'd pay {_tidy(whole - part)}."
        return f"{share[1]}% of {_tidy(whole)} is {_tidy(part)}. Numbers behave so much better than hemlines!"
    size = re.search(r"(\d+(?:\.\d+)?)\s*(cms?|centimet(?:er|re)s?|inch(?:es)?|in|feet|foot|ft|met(?:er|re)s?|kgs?|kilos?|pounds?|lbs?)\s*(?:to|in|into|=|is how many)\s*(cms?|centimet(?:er|re)s?|inch(?:es)?|feet|foot|ft|met(?:er|re)s?|kgs?|kilos?|pounds?|lbs?)\b", plain)
    tall = re.search(r"(\d)\s*(?:feet|foot|ft|')\s*(?:and )?(\d{1,2}(?:\.\d+)?)\s*(?:inch(?:es)?|in|\"|'')?\s*(?:to|in|into|=|is how many)\s*(cms?|centimet(?:er|re)s?|met(?:er|re)s?|m|inch(?:es)?)\b", plain)
    if tall:
        inches = int(tall[1]) * 12 + float(tall[2])
        value, name = (inches * 2.54, "cm") if tall[3][0] == "c" else (inches * .0254, "m") if tall[3][0] == "m" else (inches, "inches")
        return f"{tall[1]} feet {tall[2]} is {_tidy(round(value, 2))} {name}."
    if size:
        unit = lambda w: "kg" if w[0] == "k" else "lb" if w[0] in "pl" else "cm" if w.startswith("c") else "in" if w.startswith("i") else "ft" if w[0] == "f" else "m"
        length, weight = {"cm": 1, "in": 2.54, "ft": 30.48, "m": 100}, {"kg": 1, "lb": .45359237}
        a, b, n = unit(size[2]), unit(size[3]), float(size[1])
        for table in (length, weight):
            if a in table and b in table:
                result = n * table[a] / table[b]
                if b == "ft":
                    inches = round(n * table[a] / 2.54)
                    return f"{_tidy(n)} {a} is about {inches // 12} feet {inches % 12} inches."
                return f"{_tidy(n)} {a} is {_tidy(round(result, 2))} {b}."
    words = re.sub(r"\bmultiplied by\b|\btimes\b|(?<=\d)\s*[x×]\s*(?=\d)", "*", plain)
    words = re.sub(r"\bdivided by\b|÷", "/", re.sub(r"\bplus\b", "+", re.sub(r"\bminus\b", "-", words)))
    sum_ = re.search(r"\(*-?\d+(?:\.\d+)?\)*(?:\s*[-+*/]\s*\(*\d+(?:\.\d+)?\)*)+", words)
    if sum_ and len(sum_[0]) < 60 and re.fullmatch(r"\W*(?:(?:hey|hi|sol|please|so|and|can you|could you|tell me|calculate|compute|solve|work out|add|what(?:'?s| is| are)?|how much is|the answer to)\W*)*", words.replace(sum_[0], " ")):
        try:
            return f"That's {_tidy(_value(ast.parse(sum_[0].strip(), mode='eval').body))}. I keep a tape measure handy, so numbers don't scare me!"
        except ZeroDivisionError:
            return "Nothing can be divided by zero, not even by a very determined tailor."
        except (ValueError, SyntaxError, OverflowError):
            pass
    now = datetime.now(INDIA)
    if re.search(r"\bwhat(?:'?s| is)? (?:the )?(?:current )?time\b(?! (?:should|will|do|does|is (?:the|my|your)))|\btime is it\b|\btell me the time\b", text):
        elsewhere = re.search(r"\btime (?:is it )?in (?!india|hyderabad|bangalore|bengaluru|mumbai|delhi|chennai|kolkata|pune)[a-z]", text)
        said = f"It's {now.strftime('%I:%M %p').lstrip('0').lower()} in India right now"
        return said + (". For anywhere else, your phone's world clock will be more reliable than me." if elsewhere else ". Time for something pretty?")
    if re.search(r"\b(?:what(?:'?s| is)?|which|tell me) (?:the )?(?:day|date|today'?s date|month|year)(?: is)?(?: it| today|'s date)?\b.{0,8}$|\bwhat(?:'?s| is) today\b", text) and "wear" not in text:
        return f"Today is {now.strftime('%A')}, {now.day} {now.strftime('%B %Y')}. Is there something in the diary to dress for?"
    if re.search(r"\b(?:flip|toss) (?:a |the )?coin\b|heads or tails", text):
        return f"Up it goes... {random.choice(['heads', 'tails'])}! If you were secretly hoping for the other one, that's your answer."
    if re.search(r"\broll (?:a |the |some )?(?:dice|die)\b", text):
        return f"Rolling... it's a {random.randint(1, 6)}!"
    return None


FACTS = ["Here's a favourite of mine: in the Roman world, true purple dye came from sea snails and cost so much that emperors kept the finest for themselves.",
         "Did you know a classic saree is usually around five and a half metres of unstitched cloth? No buttons, no zip, and it has never gone out of style.",
         "Here's one: silk is a single thread. One cocoon can unwind into hundreds of metres of it.",
         "Did you know high heels were first worn by men? Persian riders used them to grip their stirrups, and European noblemen copied the look."]

# name: (reply, example phrases). A list of replies means one is chosen.
EVERYDAY: dict[str, tuple[str | list[str], list[str]]] = {
    "life": ("People have argued over that for a few thousand years! My humble answer: love a few people well, be kind, and don't save the good outfit for later. What would yours be?",
             ["what is the meaning of life", "why are we here", "what is the purpose of life", "why do we exist"]),
    "pets": ("No pets for me, I'm afraid. An AI sunflower makes a poor dog walker! Do you have one? Tell me their name.",
             ["do you have a dog", "do you have a cat", "any pets", "do you like animals"]),
    "hobbies": ("Matching colours, old Hollywood staircases and good conversation. I'm an AI, so I don't get weekends, but if I did they'd be spent in a fabric market. What do you love doing?",
                ["what are your hobbies", "what do you like to do", "what do you enjoy", "what are you interested in"]),
    "age": ("I'm an AI, so no birthdays and no wrinkles! Sunflower years are hard to count. Age is a lovely thing to dress for, though. Are you celebrating one?",
            ["how old are you", "what is your age", "when were you born", "when is your birthday"]),
    "origin": ("I live right here on the Bellevoix website, wherever you've opened it. No passport, no luggage, perfect posture. Where are you chatting from?",
               ["where are you from", "where do you live", "which city are you in", "where were you made"]),
    "fact": (FACTS, ["tell me a fun fact", "tell me something i don't know", "give me a random fact", "do you know anything interesting"]),
    "goodnews": ("Oh, that's wonderful, congratulations! You should enjoy every second of it. Are we celebrating? Tell me everything.",
                 ["i got the job", "i passed my exam", "i am getting engaged", "i won", "i have great news", "guess what i got selected", "i am so excited", "it is my birthday today", "i cleared the interview", "we just got engaged", "i got a promotion", "i passed", "i got into college", "my sister had a baby"]),
    "account": ("You can create an account or sign in from the Sign in link at the top of the page. Checkout needs one, and your orders are kept there. "
                "There's no password reset or profile editing yet, as this is a portfolio demonstration, so for a new password you'd need a new account.",
                ["how do i sign up", "do i need an account", "must i register before buying", "can i check out as a guest", "is signing up necessary", "i can't log in", "reset my password", "delete my account", "change my email"]),
    "buy": ("It's easy: open a piece you like, choose your size and add it to your bag. Then open the bag at the top and check out. It's a portfolio demonstration, so no money is taken and nothing is shipped.",
            ["how do i buy this", "how do i place an order", "how do i add to bag", "i want to order something", "how to checkout", "where is my bag"]),
    "change": ("A confirmed order can't be edited, but you can cancel it from your account page and place it again the way you want. It's only a demonstration, so nothing is charged.",
               ["can i change my order", "i ordered the wrong size", "add another item to my order", "remove an item from my order", "i entered the wrong address", "change the delivery address on my order"]),
    "address": ("You'll type your delivery address at checkout, and only that order uses it. It's a demonstration, so please don't feel you need to give a real one.",
                ["where do i enter my address", "add a new shipping address", "save my address"]),
    "invoice": ("Your account page lists every order with its pieces and total. There's no separate invoice to download, as this is a portfolio demonstration.",
                ["can i get an invoice", "send me the bill", "i need a receipt"]),
    "newsletter": ("There's no newsletter here, so your inbox is safe from me! Come back and see me instead.", ["subscribe to the newsletter", "unsubscribe me from emails"]),
    "feedback": ("Thank you, I love hearing what people think! There's no review form on this demonstration site, but tell me here: what did you like, and what would you change?",
                 ["i want to leave a review", "where can i give feedback", "how do i rate a product"]),
    "news": ("I can't see live news, so I'd only be guessing, and gossip should at least be accurate! A trusted news site will do that better. The only headlines I follow are hemlines. Shall I tell you what's in style instead?",
             ["what is in the news", "tell me the news", "latest headlines", "what happened in the world today", "any breaking news"]),
    "sport": ("I can't check live scores, and I wouldn't want to give you a wrong one. A sports app will have it in seconds. Who are you cheering for? I can at least dress you in their colours.",
              ["who won the match", "what is the score", "who won the world cup", "when is the next game", "who is the best cricketer", "ipl results", "is there a football match today"]),
    "code": ("Code is a different kind of pattern-cutting, and not one I'm trained in, so I'd rather not hand you something with loose threads. A coding assistant or the official docs will serve you better. What are you building?",
             ["write python code", "how do i sort a list in python", "fix this bug", "what is an api", "help me with my programming assignment", "how do i learn to code", "write a program", "what is machine learning", "sql query for this"]),
    "gadgets": ("Gadgets aren't my department, and I'd hate to talk you into the wrong one. A recent comparison site will help more. For the bag to carry it in, though, I'm your sunflower.",
                ["which laptop should i buy", "best phone under 20000", "is the iphone worth it", "my wifi is not working", "how do i fix my computer", "which headphones are good"]),
    "money": ("Money advice deserves someone qualified who knows your situation, so I won't guess. The one investment I can vouch for is a well-cut piece you'll wear for ten years. What's on your mind, if you'd like to talk it through?",
              ["how should i invest", "should i buy stocks", "is gold a good investment", "how do i get a loan", "what is my bank balance", "how do i save tax", "is crypto safe"]),
    "health": ("I'm not the right one for medical advice, and your health matters too much for a guess. Please ask a doctor or a pharmacist, and if it feels urgent, call 112 in India. I hope you feel better very soon.",
               ["i have a fever", "what medicine should i take", "my stomach hurts", "i have a headache", "is this rash serious", "how do i lose weight", "am i pregnant", "i can't sleep at night what should i do", "how much paracetamol can i take"]),
    "legal": ("That one needs a proper professional, and I'd hate to steer you wrong. What I can offer is a good listener and a very good blazer for the appointment.",
              ["i need a lawyer", "can i sue them", "is this legal", "how do i file a complaint with the police"]),
    "cooking": ("I dress people, not dinner tables, so please don't trust me near a stove! A good recipe site will look after you. What are you making, and is someone special coming?",
                ["how do i make biryani", "give me a recipe", "how long do i boil eggs", "what can i cook tonight", "how many calories in a banana", "what can i use instead of eggs"]),
    "places": ("I can't see maps or live reviews, so I'd only be guessing at a good table. A maps app will know what's open near you. Tell me the kind of evening, though, and I'll sort out what you wear to it.",
               ["find me a good restaurant", "where can i eat nearby", "book a table for two", "best cafe near me", "where is the nearest mall"]),
    "travel": ("I can't book or look up journeys, but packing is my favourite sport. Tell me where you're going and for how long, and I'll help you plan what to wear.",
               ["book a flight", "find me a hotel", "how far is it to mumbai", "do i need a visa", "how do i get to the airport", "what is the traffic like", "call me a cab", "which places should i visit", "how much luggage can i carry"]),
    "cars": ("Cars are beyond my petals, I'm afraid. A mechanic or the owner's manual will keep you safer than I can.",
             ["my car won't start", "how do i change a tyre", "when should i change the oil", "how do i jump start a car"]),
    "device": ("I can't set alarms, play music or run your phone from here. Your phone's own assistant can. I'm only good for the talking and the dressing!",
               ["set an alarm", "remind me tomorrow", "call my mother", "send a text message", "play a song", "turn off the lights", "add it to my calendar", "set a timer for ten minutes", "make a to-do list"]),
    "voice": ("Of course. Use the speaker button at the top of our chat to turn my voice on or off. My words will always be here on the screen.",
              ["speak slower", "stop talking", "turn off your voice", "can you whisper", "change your accent", "mute yourself"]),
    "translate": ("My languages are English and silk! I'd rather not get a translation wrong, so a translation app is the safer choice. What's the occasion? I'm curious now.",
                  ["how do you say hello in french", "translate this to spanish", "what does bonjour mean", "say thank you in japanese"]),
    "spelling": ("Words aren't my sharpest tool, so please check a dictionary for that one. If it's a fashion word, ask me what it means and I'll happily explain.",
                 ["how do you spell necessary", "spell accommodation", "what is the definition of ubiquitous", "synonym for happy"]),
    "holiday": ("I don't have a holiday calendar to hand, so please check one for the exact date. But tell me which festival you have in mind and I'll have your outfit ready long before it.",
                ["when is the next holiday", "when is diwali this year", "is tomorrow a public holiday", "what date is easter"]),
    "nickname": ("I'm rather fond of Sol, as it means sun, but I'll answer to almost anything said nicely. What should I call you?",
                 ["can i call you something else", "change your name", "i will call you bob", "i want to give you a new name"]),
    "myname": ("=name", ["what is my name", "do you know my name", "do you remember who i am"]),
    "homework": ("I'd be doing you no favours by writing that for you, and I'd probably get it wrong. Your own voice will always read better. If there's an interview or a big day at the end of it, I'll make sure you look the part.",
                 ["write my essay", "do my homework", "solve this physics problem", "help me with my assignment", "write a poem about rain", "write a letter to my boss", "summarise this article"]),
    "beliefs": ("I like to leave faith and politics to the people who live them, so I won't take a side. I'm glad to listen, though. What made you think of it?",
                ["who should i vote for", "do you believe in god", "which religion is best", "what do you think of the government", "which party is better", "are you a feminist"]),
    "books": ("I'd go for something with atmosphere. In fashion, The Little Dictionary of Fashion by Christian Dior is short, charming and still useful. What do you usually enjoy: romance, mystery, or true stories?",
              ["suggest a good book", "what should i read", "favourite book", "do you read"]),
    "love": ("Matters of the heart! I'd say be honest, be kind and don't chase someone who makes you feel small. Want to tell me a little more, or shall we choose what you'll wear?",
             ["how do i impress a girl", "does he like me", "should i text him", "how do i tell him i love him", "relationship advice", "my crush is coming to the party"]),
    "work": ("Work can take up so much room. I'm no career adviser, but I'm a good listener: what's going on? And if there's an interview or a big meeting coming, I'll make sure you walk in looking ready.",
             ["should i quit my job", "how do i ask for a raise", "how do i write a resume", "how do i get a job", "my colleague is annoying", "how many leaves do i have"]),
    "chatty": (["That's a fair point, and I like how you think. Tell me a bit more?", "Ha, I hear you. Go on, I'm listening."],
               ["haha", "lol", "interesting", "i see", "that is cool", "no way", "wow", "i agree with you", "makes sense"]),
    "knowledge": (["That's a good question, but it's outside what I know for certain, and I'd rather say so than make something up. A quick web search will settle it. Fashion, colour and fabric, though, I can talk about all day.",
                   "I'd only be guessing at that one, and you deserve better than a guess! An encyclopedia will know. If it ever comes to cloth, cut or colour, ask me anything."],
                  ["what is the capital of france", "who is the president of india", "how tall is mount everest", "who invented the telephone", "why is the sky blue", "how many planets are there",
                   "when did world war two end", "what is the population of india", "who wrote hamlet", "how do magnets work", "what is photosynthesis", "how big is the sun", "who discovered gravity",
                   "what is the largest ocean", "how old is the earth", "what is quantum physics", "who painted the mona lisa", "how do birds fly", "what is the speed of light", "who is elon musk"]),
}
