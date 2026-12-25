"""What Sol knows about the shop and about dressing well.

These phrases help to train the model in mind.py, which recognises the subject of a message. closest_intent()
gives a second opinion: it finds the most similar phrase by its words and letters (TF-IDF and cosine similarity).

Each intent leads either to a phrase the rules answer well, or to a reply of its
own (marked with "=").
"""
import math
import re
from collections import Counter

INTENTS: dict[str, tuple[str, list[str]]] = {
    "how": ("how are you", ["how are you", "how are you feeling", "are you doing well", "how do you feel today", "you alright", "kaise ho", "kaisa hai", "how was your day", "what is going on with you", "having a good day", "how is your morning", "howdy", "hope you are doing well", "everything okay with you", "did you sleep well", "how are things with you", "how is life", "all good with you", "how goes it"]),
    "fine": ("i'm good", ["i am good", "doing well thanks", "i feel good", "life is good", "i am happy today", "can't complain", "all well here", "everything is good", "having a lovely day", "feeling better now", "today was a good day", "my day went well", "not too bad", "not bad and you", "pretty good", "main theek hoon"]),
    "sad": ("i am sad", ["i am sad", "i feel terrible", "i am not okay", "my heart is broken", "we broke up", "i feel ugly", "nothing is going right", "i had a fight with my friend", "i feel alone", "i miss my mother", "i miss home", "today was horrible", "my day was awful", "i am worried", "i want to cry", "i got rejected", "i feel insecure about my looks", "i am exhausted from work", "work was hard", "my boyfriend left me", "nobody likes me", "i didn't get the job", "i'm scared", "i feel low", "feeling down", "not feeling great", "i feel bad today", "my grandfather died", "i lost someone close to me", "we lost our dog", "there was a death in the family", "i failed my exam", "i failed", "today has been terrible", "what a horrible day", "today was rubbish", "this week has been the worst", "everything went wrong today", "i lost my job", "my parents are fighting", "i am so stressed", "i got bad marks", "i feel like giving up", "nobody came to my birthday", "i am heartbroken", "i had an awful week", "i am nervous about tomorrow"]),
    "who": ("who are you", ["who are you", "what are you", "are you ai", "are you a chatbot", "is this chat automatic", "do you have a name", "what is sol", "are you a computer", "is this a bot", "am i talking to a machine", "are you chatgpt", "are you alive", "is a person typing this", "is someone there", "do you have feelings", "introduce yourself", "tell me about yourself", "how old are you", "where are you from", "where do you live", "are you a boy or a girl", "why are you a sunflower"]),
    "maker": ("who made you", ["who made you", "who is behind this website", "who developed this", "who is your boss", "who owns bellevoix", "who coded you", "who runs this site", "who is running this shop"]),
    "help": ("what can you do", ["what can you do", "how does this work", "what do you do here", "what do you know", "what topics can you talk about", "how can i use this chat", "i need some help", "what should i ask you", "what are you able to do", "guide me", "options", "menu", "what are your features"]),
    "season": ("find my colours", ["find my colours", "what colours look good on me", "which shades suit my skin", "what colour should i wear for my complexion", "which colours flatter me", "i have brown skin what colours suit me", "colours for dusky skin", "colours for fair skin", "best colours for wheatish skin", "do a colour analysis for me", "what season am i", "suggest shades for my complexion", "which tones match my skin tone", "analyse my colours", "am i a winter or a summer", "do warm colours suit me", "do pastels suit me", "is gold right for my skin", "which shades look nice on me", "which colours should i avoid", "how do i find my undertone", "i don't know what colours to wear", "would yellow look good on me", "does green suit me", "does orange work on me", "can i carry off pink", "would maroon look nice on me", "is yellow my colour", "do bright colours look good on me", "do dark shades suit me"]),
    "privacy": ("is my photo safe", ["is my photo safe", "do you keep my pictures", "what happens to my photo", "who can see my picture", "where do my photos go", "can i trust you with my photo", "is my selfie stored", "do you save images", "do you delete my photo", "is my data private", "what do you do with my data", "will you use my face for training", "do you sell my information", "is it safe to upload my picture", "who can access my photo", "does anyone else see my selfie", "will my face be posted anywhere", "can staff see my picture", "is my face kept on a server", "how long do you keep photos", "who looks at the picture i send"]),
    "payment": ("payment", ["how do i pay", "do you accept cards", "can i pay with gpay", "is cash on delivery available", "which payment methods", "can i pay in instalments", "do you take credit card", "do you take debit cards", "can i pay by visa", "is rupay accepted", "pay with a wallet", "card or cash", "is it safe to pay here", "will money be deducted", "is there an instalment option", "do you have monthly payments", "is emi possible", "do you accept mastercard", "can i use a debit card", "can i use paytm", "do you accept net banking", "can i pay when it arrives", "which cards do you take", "do you accept amex", "can i split the payment"]),
    "delivery": ("delivery", ["when will it be delivered", "when will i get my dress", "how long will it take to arrive", "how many days to deliver", "do you ship abroad", "do you deliver to my city", "shipping charges", "how fast is express", "will it come by friday", "will it arrive in time for the weekend", "can you deliver to pune before monday", "international shipping", "is shipping free", "how much is delivery", "what does shipping cost", "is there a delivery fee", "postage charges", "how quickly can you send it", "when would it get to mumbai", "can i get it by saturday", "do you deliver on sundays", "how long for delivery to kolkata", "can you deliver tomorrow"]),
    "returns": ("refund", ["can i return this", "what if it doesn't fit", "money back", "exchange for another size", "i received the wrong item", "i want to send it back", "how do i cancel", "return policy", "i want my money back", "give me back my money", "can i get a refund", "i don't want it any more", "it does not fit me", "the gown is too tight what do i do", "it arrived damaged", "how many days do i have to return it", "i changed my mind about my order", "can i swap it for another colour", "i want to give it back"]),
    "order": ("track my order", ["where is my order", "order status", "my package has not come", "has my order shipped", "i can't find my order", "show my past orders", "did my order go through"]),
    "sizes": ("what size", ["what size should i take", "size chart", "do you have my size", "is it true to size", "do you have extra large", "is it available in xl", "does it come in small", "my waist is thirty", "how do i measure myself", "small or medium", "what are the sizes", "do you do custom sizing", "can you alter it", "i am in between sizes", "i fall between small and medium", "should i size up", "my bust is 34 inches", "waist 28 which size", "is large too big for me", "which size do i need for a 30 inch waist", "do your clothes run small", "i usually wear medium"]),
    "discount": ("any discount", ["any discount", "do you have a sale", "student discount", "can you lower the price", "promo code", "it's too expensive can you reduce", "festival offer", "any offers running", "is there a deal on", "can i get it cheaper", "do you have coupons"]),
    "legit": ("is this website real", ["is this website real", "is this a scam", "can i trust this shop", "is this a real company", "is this genuine", "are these clothes real", "is this just a project"]),
    "joke": ("tell me a joke", ["tell me a joke", "say something funny", "make me smile", "cheer me up", "entertain me", "do you know any jokes", "be funny"]),
    "bored": ("i'm bored", ["i am bored", "talk to me", "let's chat", "i have nothing to do", "nothing to do today", "killing time", "keep me company", "tell me a story", "ask me something", "what's new", "let's play a game"]),
    "sweet": ("you're so sweet", ["you are sweet", "i like you", "you are adorable", "you are my favourite", "good job", "well done", "you're helpful", "you have great taste", "i love this website", "this site is beautiful", "best chatbot ever", "you are funny", "you are so cute", "you are the best", "say something nice about me", "compliment me", "love your style", "you are a star", "you are a treasure", "you made my day", "you are wonderful", "i adore you", "you are so kind", "you are amazing", "what a sweetheart"]),
    "thanks": ("thank you", ["thank you", "thanks a lot", "much appreciated", "that helps", "that was helpful", "got it thanks", "shukriya", "dhanyavaad", "cheers"]),
    "bye": ("bye", ["bye", "i have to go", "talk later", "see you tomorrow", "i am leaving", "ttyl", "catch you later", "have a nice day", "take care", "time to sleep", "see ya", "gotta run", "good night"]),
    "shoes": ("which shoes", ["which shoes go with this", "what footwear should i choose", "can i wear sneakers", "are flats okay", "boots with a dress", "what do i wear on my feet"]),
    "hair": ("hairstyle", ["how should i style my hair", "hair up or down", "bun or curls", "which hairstyle for a gown", "what to do with my hair"]),
    "petite": ("i'm short", ["i am short", "i am five feet tall", "i am 5 feet what length should i wear", "how do i look taller", "dresses for short girls", "clothes for petite women", "i am five foot two what suits me", "i am 150 cm tall", "i am a short girl", "what flatters a small frame", "how do short women wear long gowns"]),
    "tall": ("i'm tall", ["i am very tall", "i am six feet", "clothes for tall women"]),
    "curvy": ("i'm curvy", ["i am curvy", "how to hide my belly", "i have wide hips", "i have a heavy bust", "what suits a plus size body", "how to look slimmer", "dresses for my body shape", "i have thick arms", "i am chubby", "i am overweight", "i am plus size", "plus size", "i want to cover my arms", "how do i hide my stomach", "i am conscious of my hips", "what hides a tummy", "i am self conscious about my body", "i have broad shoulders", "clothes that make me look slimmer"]),
    "drape": ("how to drape", ["how to drape a saree", "how do i wear a saree", "saree tying steps", "teach me saree draping", "how to pin the pallu", "how to put on a saree", "help me wear my first saree", "how do i tie a saree alone", "saree draping for beginners", "how to make saree pleats"]),
    "care": ("how to clean", ["how to clean a silk dress", "how do i clean zari work", "how to look after embroidery", "can i machine wash it", "how do i remove a stain", "how to store my lehenga", "ironing satin", "washing instructions", "how to get oil out of silk", "there is a wine stain on my dress", "how do i wash chiffon", "haldi stain on my lehenga", "can i iron velvet", "how to remove make-up from a collar", "how do i keep sequins from falling off"]),
    "trend": ("what's trending", ["what is trending", "what is hot this season", "what is everyone wearing", "what's in fashion now", "latest styles", "what is popular this year", "current fashion"]),
    "rules": ("is it too much", ["is this too much", "am i overdressed", "can i mix gold and silver", "can i mix patterns", "how many accessories", "how do i look classy", "how do i look elegant", "styling tips", "fashion tips", "give me a style tip"]),
    "makeup": ("which lipstick suits me", ["which lipstick should i wear", "make-up for me", "what eyeshadow suits me", "which blush should i use", "nude or red lips", "what lip shade for me", "best lipstick for my skin", "which kajal or liner suits me", "should i wear red lipstick"]),
    "accessories": ("show me accessories", ["show me accessories", "jewellery ideas", "a gift for my mother", "gift for my girlfriend", "gift for my wife", "present for my sister", "something nice to give a friend", "something small to buy", "present for a friend", "gift ideas"]),
    "gowns": ("show me gowns", ["show me the collection", "show me everything you have", "what do you sell", "show me your best pieces", "best seller", "most popular dress", "new arrivals", "most expensive dress", "show me dresses", "what's in the shop", "show me something beautiful", "surprise me"]),
    "music": ("music", ["what music do you like", "favourite song", "do you sing", "can you dance", "sing for me"]),
    "movie": ("movie", ["favourite movie", "who is your favourite actor", "what should i watch tonight", "do you watch series"]),
    "food": ("food", ["what is your favourite food", "what should i eat", "do you eat", "i am hungry", "i want chocolate"]),
    "weather": ("weather", ["how is the weather", "it is raining here", "it's so hot today"]),
    "person": ("=I'm the only one on this chat, and I'm an automated stylist. Bellevoix is a portfolio demonstration, so there's no call centre or showroom "
               "to visit, but I'll gladly help with anything about the pieces, sizes or your colours.",
               ["can i talk to a human", "i want to speak to someone", "do you have a physical store", "how do i contact you", "customer care number", "contact details", "phone number", "email address", "do you have a store", "where is your shop located", "can i visit the showroom", "i want to complain", "connect me to an agent", "can i phone you", "let me talk to your team", "i need a real person", "can someone call me", "who do i speak to about a problem", "give me your number"]),
    "nophoto": ("ask me a few questions", ["i don't want to upload my face", "can i do it without a photo", "i would rather answer questions", "i am shy about photos", "i am not happy sharing a selfie", "is a photo necessary", "do i have to send a picture"]),
    "language": ("=For now I'm at my best in English, but keep it as simple as you like and I'll do my best to follow! What are you dressing for?",
                 ["do you speak hindi", "can we talk in telugu", "hindi mein baat karo", "which languages do you know", "speak tamil", "do you understand hindi"]),
    "cross": ("=I'm sorry, I clearly didn't get that right. Tell me what you were hoping for in a few words, and I'll have another go.",
              ["you are useless", "that is wrong", "you don't understand", "this is not helpful", "i don't like it", "that's not what i asked", "you didn't answer my question", "you are stupid", "bad suggestion", "i hate these", "not what i want", "you got that wrong", "you did not answer me", "that makes no sense", "you misunderstood", "wrong answer", "that is not what i meant", "try again that was bad", "are you even listening"]),
    "fabric": ("=It depends on the piece: gowns lean on satin, crepe and velvet, while the Indian pieces use silk, georgette and hand embroidery. "
               "Open any piece to read about it, or tell me what feels comfortable on your skin and I'll suggest something.",
               ["what fabric is it", "what fabric are the gowns made of", "what are the clothes made of", "which cloth is used", "what material is used", "is it pure silk", "is the saree pure silk", "is it cotton", "is the embroidery handmade", "is it comfortable", "is it heavy", "what is the quality like", "what are your dresses made from", "which material are the sarees", "is this satin or silk", "what is the lehenga made of", "is the coat real wool", "tell me about the fabrics you use", "are these fabrics breathable"]),
    "men": ("=Right now the collection is womenswear and accessories, I'm afraid. I can still help with colours: tell me what they're wearing, or let's find "
            "which shades suit them.", ["do you have clothes for men", "something for my husband", "men's wear", "suit for my brother", "do you sell men's kurtas", "do you have kids clothes", "clothes for my son", "anything for my husband", "something for my boyfriend", "do you have anything for boys", "outfits for my father", "do you do menswear", "clothes for a teenage boy", "my son needs an outfit"]),
}
SMALL = {"a", "an", "the", "is", "it", "to", "of", "for", "in", "on", "and", "please", "sol", "hey", "hi", "so", "just", "really", "very"}
# Question words say how something is asked, not what it is about, so they count for less.
ASKING = {"what", "who", "which", "how", "where", "when", "why", "should", "would", "could", "can", "do", "does", "did", "i", "you", "me", "my", "your", "are", "am", "was", "were",
          "this", "that", "with", "have", "has", "will", "be", "not", "don't", "any", "some", "there", "at", "from", "or", "if"}
SAME = {"color": "colour", "colors": "colours", "pic": "photo", "pics": "photo", "picture": "photo", "pictures": "photo", "selfie": "photo", "u": "you", "ur": "your",
        "r": "are", "dress": "dress", "makeup": "make-up", "cod": "cash on delivery", "upi": "pay gpay", "jewelry": "jewellery", "hubby": "husband", "mom": "mother",
        "mum": "mother", "wat": "what", "wht": "what", "wanna": "want to", "gonna": "going to", "cant": "can't", "dont": "don't", "im": "i am", "i'm": "i am",
        "what's": "what is", "you're": "you are", "store": "shop", "website": "site", "parcel": "package", "tummy": "belly", "stomach": "belly", "fat": "chubby"}


def _parts(text: str) -> Counter:
    words = " ".join(SAME.get(w, w) for w in re.findall(r"[a-z'-]+", text.lower().replace("’", "'"))).split()
    out = Counter()
    for w in words:
        out["w:" + w] += 0.3 if w in SMALL else 0.7 if w in ASKING else 1.7
        if w not in SMALL and w not in ASKING and len(w) > 3:
            padded = f"^{w}$"
            for i in range(len(padded) - 2):
                out["g:" + padded[i:i + 3]] += 0.45
    for a, b in zip(words, words[1:]):
        out[f"p:{a} {b}"] += 0.8
    return out


_examples = [(name, _parts(phrase)) for name, (_, phrases) in INTENTS.items() for phrase in phrases]
_seen = Counter(part for _, parts in _examples for part in parts)
_rare = {part: math.log((1 + len(_examples)) / (1 + n)) + 1 for part, n in _seen.items()}
_unknown = max(_rare.values())


def _unit(parts: Counter) -> dict[str, float]:
    # New word pairs say nothing, and new words only a little, so an unusual word doesn't hide a clear question.
    values = {p: n * (_rare[p] if p in _rare else 0 if p[0] == "p" else _unknown * 0.55) for p, n in parts.items()}
    length = math.sqrt(sum(v * v for v in values.values())) or 1
    return {p: v / length for p, v in values.items()}


_vectors = [(name, _unit(parts)) for name, parts in _examples]


def closest_intent(message: str, least: float = 0.36) -> tuple[str, float] | None:
    """The best intent and its similarity (0 to 1), or None when nothing is close enough."""
    mine = _unit(_parts(message))
    scores: dict[str, list[float]] = {}
    for name, vector in _vectors:
        scores.setdefault(name, []).append(sum(v * vector.get(p, 0) for p, v in mine.items()))
    # the best example decides, with a little support from the second best
    ranked = sorted(((max(s) + 0.15 * sorted(s)[-2], name) for name, s in scores.items()), reverse=True)
    return (ranked[0][1], round(ranked[0][0], 3)) if ranked[0][0] >= least else None
