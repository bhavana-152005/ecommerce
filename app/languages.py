"""Sol in thirteen languages.

`detect` works out which language a message is in, from its script or, when it is typed
in English letters ("naaku pelli ki saree kavali"), from common words. With a Gemini key
Sol then talks freely in that language. Without one, `answer` still understands the main
subjects of a boutique and replies with sentences written here in advance.
"""
import re
import unicodedata

# code: (English name, own name, speech tag)
LANGUAGES = {
    "en": ("English", "English", "en-IN"), "te": ("Telugu", "తెలుగు", "te-IN"), "hi": ("Hindi", "हिन्दी", "hi-IN"),
    "mr": ("Marathi", "मराठी", "mr-IN"), "ta": ("Tamil", "தமிழ்", "ta-IN"), "kn": ("Kannada", "ಕನ್ನಡ", "kn-IN"),
    "ml": ("Malayalam", "മലയാളം", "ml-IN"), "bn": ("Bengali", "বাংলা", "bn-IN"), "gu": ("Gujarati", "ગુજરાતી", "gu-IN"),
    "pa": ("Punjabi", "ਪੰਜਾਬੀ", "pa-IN"), "fr": ("French", "Français", "fr-FR"), "es": ("Spanish", "Español", "es-ES"),
    "de": ("German", "Deutsch", "de-DE"),
}
SCRIPTS = {"te": (0x0C00, 0x0C7F), "ta": (0x0B80, 0x0BFF), "kn": (0x0C80, 0x0CFF), "ml": (0x0D00, 0x0D7F),
           "bn": (0x0980, 0x09FF), "gu": (0x0A80, 0x0AFF), "pa": (0x0A00, 0x0A7F), "hi": (0x0900, 0x097F)}
# Hindi and Marathi share a script, so these words tell them apart.
MARATHI = r"आहे|आहात|आहेत|मला|माझ|तुम्ह|नाही|काय|आणि|पाहिजे|हव[ाीेंय]|साठी|कस[ाेी]\b|कसं|लग्न|तुझ|मी\b|दाखव|धन्यवाद.*आहे|बोल[ाू]"
# Common words when the language is typed in English letters.
ROMAN = {
    "te": "naaku naku nenu kavali kavala chupinchu chupinchandi choopinchu cheppu cheppandi unnaru unnav unnava meeru nuvvu ela enti emi emiti pelli pelliki kosam ledu undi unda bagundi bagunnara dhanyavadalu entha rangu cheera chira matladu avunu kadu namaskaram chala unnanu unnavu roju manchi baga".split(),
    "hi": "mujhe mujhko mera meri mere kya kaise kaisa kaisi chahiye chahie hai hain hoon hun nahi nahin shaadi shadi aap tum batao bataiye dikhao dikhaiye kapde liye kitna kitne kitni accha acha achha dhanyavaad shukriya bahut kaun kahan kab baat karo haan rang".split(),
    "mr": "mala majha majhi majhe kasa kashi kase ahe aahe aahes aahat ahat pahije havi havay havi lagna lagnasathi sathi tumhi kay kaay dakhva dakhava nahi dhanyavad bola khup kiti".split(),
    "ta": "enakku ennakku venum vendum vendam epdi eppadi irukinga irukeenga irukku kalyanam kalyanathukku pudavai podavai nandri vanakkam enna sollu sollunga kaattu kaattunga evvalavu niram pesu nalla unga romba".split(),
    "kn": "nanage nanna beku beda hegiddira hegidira hegiddeera maduve maduvege madhuve seere dhanyavadagalu dhanyavada yenu enu ide idhe thorisi torisi estu eshtu banna maathadi matadi namaskara chennagide illa nimma nivu neevu".split(),
    "ml": "enikku enikk venam vendi sukhamano sukhamaano kalyanam kalyanathinu kalyanathin nanni namaskaram enthanu entha kanikku kaanikku ethra niram samsarikku samsarikkumo undo alla ningal ninte nalla sari".split(),
    "bn": "amar amake ami chai lagbe kemon acho achen biye biyer bieyr jonno janno sari shari dhonnobad dekhao dekhan koto rong kotha bolo bolun ki apni tumi bhalo nomoshkar".split(),
    "gu": "mane mare joie joiye joiae kem cho chho lagna mate maate aabhar abhar batavo batavjo ketla ketlu shu su chhe che nathi tame rang vaat saru majama".split(),
    "pa": "mainu menu mennu chahida chaida chahidi chahidiyan kiddan kidda viah vyah viaah vaste laiee layi tusi tussi dasso daso dikhao dikhavo sat sri akaal akal shukriya kinna kinne hunda haigi changa gal gall karo".split(),
    "fr": "je j suis bonjour bonsoir salut merci beaucoup pour une mariage cherche voudrais veux aime besoin avec est ce que vous votre mes mon quelle quelles quel couleur couleurs rouge comment allez ca va oui avez qu qui tenue vetements montrez moi aujourd hui bien des les du et dans".split(),
    "es": "hola gracias buenos dias buenas quiero quisiera necesito busco para una boda vestido vestidos el los las rojo roja como estas esta que cual colores mis muestrame puedes por favor si muy con eres soy tengo ropa hoy fiesta te yo y".split(),
    "de": "ich hallo guten tag danke bitte brauche suche mochte fur eine einen ein hochzeit kleid kleider rotes rote wie geht es dir ihnen welche farben meine zeig mir kannst du bist und mit das der den ist nicht heute mich fest auf zu sind dich".split(),
}
# Words that point strongly to one language, because several share the plainer ones.
STRONG = {
    "te": {"unnanu", "unnavu", "naaku", "naku", "kavali", "cheppandi", "chupinchu", "chupinchandi", "unnaru", "pelliki", "bagunnara", "cheera", "meeru", "dhanyavadalu", "matladu"},
    "hi": {"mujhe", "chahiye", "kaise", "dikhao", "bataiye", "dhanyavaad", "shaadi", "shukriya", "aap"},
    "mr": {"mala", "pahije", "aahe", "ahe", "aahat", "lagnasathi", "tumhi", "dakhva", "dakhava", "havay"},
    "ta": {"enakku", "venum", "irukinga", "irukeenga", "kalyanathukku", "pudavai", "nandri", "vanakkam", "eppadi", "epdi"},
    "kn": {"nanage", "beku", "hegiddira", "maduvege", "maduve", "seere", "dhanyavadagalu", "thorisi", "torisi"},
    "ml": {"enikku", "enikk", "venam", "sukhamano", "sukhamaano", "kalyanathinu", "nanni", "kanikku", "kaanikku"},
    "bn": {"amar", "amake", "lagbe", "kemon", "biyer", "dhonnobad", "jonno", "achen"},
    "gu": {"mane", "joie", "joiye", "chhe", "batavo", "aabhar", "majama", "kem"},
    "pa": {"mainu", "chahida", "chahidi", "kiddan", "viah", "tussi", "tusi"},
    "fr": {"je", "bonjour", "bonsoir", "merci", "voudrais", "cherche", "mariage", "allez", "couleurs", "tenue", "quelle", "vous"},
    "es": {"hola", "gracias", "quiero", "necesito", "busco", "boda", "vestido", "muestrame", "colores", "estas"},
    "de": {"ich", "hallo", "danke", "brauche", "suche", "mochte", "hochzeit", "kleid", "farben", "geht"},
}
_NAMES = {name.lower(): code for code, (name, _, _) in LANGUAGES.items()}
_OWN = {own: code for code, (_, own, _) in LANGUAGES.items() if code != "en"}
SPEAK = (r"\b(?:speak|talk|reply|respond|answer|chat|say it|continue|switch|change|write)\b[\w ']{0,24}?\b(?:in|to)\s+(?:the )?(" + "|".join(_NAMES) + r")\b"
         r"|\b(?:speak|know|understand|talk)\s+(" + "|".join(_NAMES) + r")\b|^\W*(" + "|".join(_NAMES) + r")(?: please)?\W*$")


def asked_for(message: str) -> str | None:
    """The language someone asks for by name: "speak in Telugu", "తెలుగు"."""
    found = re.search(SPEAK, message.lower())
    if found:
        return _NAMES[next(g for g in found.groups() if g)]
    return next((code for own, code in _OWN.items() if message.strip(" .!?") == own), None)


# Words that are Hindi and not Marathi. The two share a script and many words, such as लाल and साडी.
HINDI = r"है|हैं|हूँ|हूं|के लिए|मुझे|मेर[ेाी]|चाहिए|क्या|कैस[ेाी]|और|नहीं|में|ड़|दिखाओ|दिखाइए"


def detect(message: str, before: str | None = None) -> str | None:
    """The language of a message, or None when it could be anything ("ok", "saree").
    before is the language spoken so far; it settles words that Hindi and Marathi share."""
    letters = [ord(c) for c in message if c.isalpha() or unicodedata.category(c).startswith("M")]
    counts = {code: sum(a <= n <= b for n in letters) for code, (a, b) in SCRIPTS.items()}
    code = max(counts, key=counts.get)
    if counts[code] > 1:
        if code == "hi" and (re.search(MARATHI, message) or before == "mr" and not re.search(HINDI, unicodedata.normalize("NFC", message))):
            return "mr"
        return code
    plain = unicodedata.normalize("NFD", message.lower().replace("ß", "ss"))
    words = re.findall(r"[a-z]+", "".join(c for c in plain if not unicodedata.combining(c)))  # très → tres, für → fur
    scores = {c: sum((2 if w in STRONG[c] else 1) for w in words if w in common) for c, common in ROMAN.items()}
    best = max(scores, key=scores.get)
    english = len(re.findall(r"\b(?:the|is|are|what|how|i|i'm|my|me|you|your|show|find|need|want|can|do|does|for|with|and|hello|thanks|wear)\b", message.lower()))
    if scores[best] >= max(2, english) and sorted(scores.values())[-2] < scores[best]:
        return best
    return "en" if english >= 2 else None


# ---------- what is being talked about ----------
# English word understood by the matching engine: ways to say it, in every language and in English letters.
# A word is found at the start of a word, so endings such as పెళ్లికి or लग्नासाठी still match.
THINGS = {
    "wedding": "పెళ్లి పెళ్ళి వివాహ शादी विवाह ब्याह लग्न திருமண கல்யாண ಮದುವೆ ವಿವಾಹ വിവാഹ കല്യാണ വിയാഹം বিয়ে বিবাহ লগ্ন લગ્ન વિવાહ ਵਿਆਹ ਸ਼ਾਦੀ pelli shaadi shadi lagna kalyan maduve madhuve viah vyah viaah biye biyer vivah",
    "reception": "రిసెప్షన్ रिसेप्शन ரிசப்ஷன் வரவேற்பு ಆರತಕ್ಷತೆ ರಿಸೆಪ್ಷನ್ റിസപ്ഷൻ রিসেপশন বৌভাত રિસેપ્શન ਰਿਸੈਪਸ਼ਨ",
    "sangeet": "సంగీత్ संगीत சங்கீத் ಸಂಗೀತ್ സംഗീത് সংগীত સંગીત ગરબા गरबा ਸੰਗੀਤ garba",
    "mehendi": "మెహందీ మెహెందీ గోరింటాకు मेहंदी मेंहदी மெஹந்தி மருதாணி ಮೆಹಂದಿ മെഹന്തി মেহেন্দি মেহেদি મહેંદી ਮਹਿੰਦੀ",
    "puja": "పూజ గుడి पूजा मंदिर பூஜை கோவில் ಪೂಜೆ ದೇವಸ್ಥಾನ പൂജ ക്ഷേത്ര অমপূজা পূজা পুজো મંદિર પૂજા ਪੂਜਾ ਮੰਦਰ ਗੁਰਦੁਆਰ",
    "festival": "పండుగ పండగ దీపావళి సంక్రాంతి ఉగాది त्योहार दिवाली दीवाली दिवाळी सण பண்டிகை தீபாவளி பொங்கல் ಹಬ್ಬ ದೀಪಾವಳಿ ഉത്സവ ഓണ ദീപാവലി উৎসব দীপাবলি তিওহার তહેવાર તહેવાર દિવાળી ਤਿਉਹਾਰ ਦੀਵਾਲੀ ਵਿਸਾਖੀ pandaga panduga tyohar habba pandigai utsav",
    "party": "పార్టీ పుట్టినరోజు पार्टी जन्मदिन वाढदिवस பார்ட்டி பிறந்தநாள் ಪಾರ್ಟಿ ಹುಟ್ಟುಹಬ್ಬ പാർട്ടി പിറന്നാൾ পার্টি জন্মদিন પાર્ટી જન્મદિવસ ਪਾਰਟੀ ਜਨਮਦਿਨ ਜਨਮ puttinaroju janamdin",
    "office": "ఆఫీస్ ఆఫీసు కార్యాలయ ऑफिस दफ्तर कार्यालय அலுவலக ஆபீஸ் ಆಫೀಸ್ ಕಚೇರಿ ഓഫീസ് অফিস ઓફિસ ਦਫ਼ਤਰ ਦਫਤਰ ਆਫਿਸ daftar",
    "interview": "ఇంటర్వ్యూ इंटरव्यू साक्षात्कार मुलाखत நேர்காணல் இன்டர்வியூ ಸಂದರ್ಶನ ಇಂಟರ್ವ್ಯೂ അഭിമുഖ ഇന്റർവ്യൂ ইন্টারভিউ ઇન્ટરવ્યુ ਇੰਟਰਵਿਊ",
    "dinner date": "డేట్ డిన్నర్ డిన్నర్‌ డేట్‌ डेट डिनर டேட் டின்னர் ಡೇಟ್ ಡಿನ್ನರ್ ഡേറ്റ് ഡിന്നർ ডেট ডিনার ડેટ ડિનર ਡੇਟ ਡਿਨਰ",
    "saree": "చీర చీరె साड़ी साडी புடவை சேலை ಸೀರೆ സാരി শাড়ি શાડી સાડી ਸਾੜੀ ਸਾੜ੍ਹੀ cheera chira pudavai podavai seere sari shari saree saadi",
    "lehenga": "లెహంగా लहंगा लेहेंगा घाघरा லெஹங்கா பாவாடை ಲೆಹೆಂಗಾ ಲೆಹಂಗಾ ലെഹങ്ക লেহেঙ্গা લહેંગા ચણિયા ਲਹਿੰਗਾ lehenga lehnga",
    "anarkali": "అనార్కలి अनारकली அனார்கலி ಅನಾರ್ಕಲಿ അനാർക്കലി আনারকলি અનારકલી ਅਨਾਰਕਲੀ",
    "gown": "గౌన్ డ్రెస్ गाउन ड्रेस கவுன் டிரஸ் ಗೌನ್ ಡ್ರೆಸ್ ഗൗൺ ഡ്രസ് গাউন ড্রেস ગાઉન ડ્રેસ ਗਾਊਨ ਡਰੈੱਸ",
    "earrings": "చెవి కమ్మలు జుంకా झुमके झुमका बाली कानातले காதணி கம்மல் ಕಿವಿಯೋಲೆ ಓಲೆ കമ്മൽ দুল কানের બુટ્ટી કાનની ਵਾਲੀਆਂ ਝੁਮਕ jhumka jhumke kammal",
    "necklace": "నెక్లెస్ హారం हार नेकलेस मंगळसूत्र நெக்லஸ் மாலை ನೆಕ್ಲೇಸ್ ಸರ മാല നെക്ലേസ് হার নেকলেস નેકલેસ હાર ਹਾਰ",
    "bangles": "గాజులు चूड़ी चूड़ियाँ बांगड़ी बांगड्या வளையல் ಬಳೆ വള চুড়ি বালা બંગડી ਚੂੜੀਆਂ ਵੰਗਾਂ gajulu chudi valaiyal",
    "jewellery": "నగలు ఆభరణ गहने ज्वेलरी दागिने நகை ಆಭರಣ ಒಡವೆ ആഭരണ গয়না ઘરેણાં દાગીના ਗਹਿਣੇ nagalu gehne dagine",
    "red": "ఎరుపు ఎర్ర लाल சிவப்பு ಕೆಂಪು ചുവപ്പ് ചുവന്ന লাল લાલ ਲਾਲ erupu erra laal sivappu kempu chuvappu",
    "black": "నలుపు నల్ల काला काली काले काळा काळी கருப்பு கறுப்பு ಕಪ್ಪು കറുപ്പ് കറുത്ത কালো કાળો કાળી કાળા ਕਾਲਾ ਕਾਲੀ ਕਾਲੇ nalupu nalla kaala kaali karuppu kappu kalo",
    "green": "ఆకుపచ్చ పచ్చ हरा हरी हरे हिरवा हिरवी பச்சை ಹಸಿರು പച്ച সবুজ લીલો લીલી લીલા ਹਰਾ ਹਰੀ ਹਰੇ aakupacha hara hari hirva hirvi pachai hasiru sobuj",
    "blue": "నీలం నీలి नीला नीली निळा निळी நீல ನೀಲಿ നീല নীল વાદળી ਨੀਲਾ ਨੀਲੀ neelam neela neeli neelam nila",
    "gold": "బంగారు బంగారం गोल्डन सुनहरा सुनहरी सोनेरी தங்க ಚಿನ್ನದ ಬಂಗಾರ സ്വർണ്ണ സ്വർണ സോണാലി সোনালি સોનેરી ਸੁਨਹਿਰੀ bangaru sunehra thanga chinnada soneri",
    "purple": "ఊదా बैंगनी जांभळा जांभळी ஊதா ನೇರಳೆ പർപ്പിൾ বেগুনি જાંબલી ਜਾਮਣੀ baingani jambhla",
    "pink": "గులాబీ పింక్ गुलाबी पिंक இளஞ்சிவப்பு பிங்க் ಗುಲಾಬಿ പിങ്ക് গোলাপি ગુલાબી ਗੁਲਾਬੀ gulabi",
    "yellow": "పసుపు पीला पीली पिवळा पिवळी மஞ்சள் ಹಳದಿ മഞ്ഞ হলুদ પીળો પીળી ਪੀਲਾ ਪੀਲੀ pasupu peela peeli pivla manjal haladi",
    "white": "తెలుపు తెల్ల सफेद सफ़ेद पांढरा पांढरी வெள்ளை ಬಿಳಿ വെള്ള সাদা સફેદ ਚਿੱਟਾ ਚਿੱਟੀ telupu safed pandhra vellai bili shada",
}
# Subject: words for it. Checked in this order, and only if no piece, colour or occasion was found (except the first group).
TALK = {
    "delivery": "డెలివరీ ఎప్పుడు వస్తుంది डिलीवरी डिलिव्हरी कब आएगा कब तक कधी येईल டெலிவரி எப்போது வரும் ಡೆಲಿವರಿ ಯಾವಾಗ ಬರುತ್ತದೆ ഡെലിവറി എപ്പോൾ വരും ডেলিভারি কবে আসবে ડિલિવરી ક્યારે આવશે ਡਿਲੀਵਰੀ ਕਦੋਂ delivery",
    "returns": "రిటర్న్ రద్దు రీఫండ్ वापस रिफंड कैंसल रद्द परत ரிட்டர்ன் ரத்து திரும்ப ರಿಟರ್ನ್ ರದ್ದು റിട്ടേൺ റദ്ദാക്ക ফেরত বাতিল પરત રદ પાછું ਵਾਪਸ ਰੱਦ return refund cancel wapas",
    "pay": "చెల్లింపు పేమెంట్ డబ్బు भुगतान पेमेंट பணம் பேமெண்ட் ಪಾವತಿ ಪೇಮೆಂಟ್ പണം പേയ്മെന്റ് পেমেন্ট টাকা ચુકવણી પેમેન્ટ ਭੁਗਤਾਨ ਪੇਮੈਂਟ payment",
    "size": "సైజు సైజ్ కొలత साइज साइज़ नाप माप அளவு சைஸ் ಅಳತೆ ಸೈಜ್ സൈസ് അളവ് সাইজ মাপ સાઇઝ માપ ਸਾਈਜ਼ ਨਾਪ size",
    "colours": "ఏ రంగు రంగులు రంగు रंग வண்ண நிற கலர் ಬಣ್ಣ നിറ കളർ রং রঙ રંગ ਰੰਗ rangu rang niram banna rong colour color",
    "sad": "బాధ దుఃఖ ఒంటరి दुखी उदास अकेला दुःखी एकटी एकटा சோக கவலை தனிமை ಬೇಸರ ದುಃಖ ಒಂಟಿ സങ്കട വിഷമ ഒറ്റ মন খারাপ দুঃখ একা દુઃખી ઉદાસ એકલ ਉਦਾਸ ਦੁਖੀ ਇਕੱਲ badha dukhi udaas udas kavalai besara sankadam",
    "thanks": "ధన్యవాద థాంక్ धन्यवाद शुक्रिया थैंक आभारी आभार நன்றி ಧನ್ಯವಾದ ಥ್ಯಾಂಕ್ നന്ദി ধন্যবাদ આભાર ਧੰਨਵਾਦ ਸ਼ੁਕਰੀਆ dhanyava nandri nanni shukriya aabhar dhonnobad thanks thank",
    "bye": "వీడ్కోలు వెళ్తాను బై अलविदा बाय निरोप येतो येते போய்ட்டு பை ವಿದಾಯ ಬೈ വിട ബൈ বিদায় বাই આવજો બાય ਅਲਵਿਦਾ ਬਾਏ bye alvida aavjo",
    "how": "ఎలా ఉన్న బాగున్న कैसे हो कैसे हैं कैसी हो कैसी हैं क्या हाल कसा आहे कशी आहे कसे आहे कसा आहेस எப்படி இருக்க ಹೇಗಿದ್ದ സുഖമാണോ എങ്ങനെയുണ്ട് কেমন আছ কেমন আছেন કેમ છો કેમ છે ਕਿਵੇਂ ਹੋ ਕੀ ਹਾਲ ela unna bagunna kaise ho kaise hain kaisi ho kasa ahe kase aahat kashi ahe epdi iruk eppadi iruk hegid sukhaman kemon ach kem cho kem chho kiddan",
    "who": "ఎవరు నువ్వెవరు కౌన कौन कोण யார் ಯಾರು ആരാണ് কে তুমি কে আপনি કોણ ਕੌਣ evaru kaun kon yaar yaaru aaranu",
    "hello": "నమస్కార నమస్తే హాయ్ హలో नमस्ते नमस्कार हाय हैलो हॅलो வணக்கம் ஹாய் ஹலோ ನಮಸ್ಕಾರ ನಮಸ್ತೆ ಹಾಯ್ ഹലോ നമസ്കാര ഹായ് নমস্কার হাই হ্যালো নমস্তে નમસ્તે નમસ્કાર હાય ਸਤ ਸ੍ਰੀ ਨਮਸਤੇ ਹੈਲੋ namaste namaskar vanakkam nomoshkar sat sri hello hi hey hai",
    "help": "సహాయ ఏం చేయ ఏమి చేయ मदद क्या कर मदत காय करू உதவி என்ன செய்ய ಸಹಾಯ സഹായ সাহায্য મદદ ਮਦਦ sahay madad udhavi help",
}
# French, Spanish and German words for the same things.
for _name, _more in {
    "wedding": "mariage noces boda casamiento hochzeit trauung", "reception": "réception recepción empfang", "party": "fête soirée anniversaire fiesta cumpleaños party feier geburtstag",
    "festival": "festival fest", "office": "bureau travail oficina trabajo büro arbeit", "interview": "entretien entrevista vorstellungsgespräch",
    "dinner date": "dîner rendez-vous cena cita abendessen verabredung", "saree": "sari saris", "gown": "robe robes vestido vestidos kleid kleider abendkleid",
    "earrings": "boucles pendientes aretes ohrringe", "necklace": "collier collar halskette kette", "bangles": "bracelet pulsera brazalete armreif armband",
    "jewellery": "bijou bijoux joya joyas joyería schmuck", "red": "rouge rouges rojo roja rot rote roten roter rotes", "black": "noir noire negro negra schwarz", "green": "vert verte verde grün grüne grünes",
    "blue": "bleu bleue azul blau", "gold": "doré dorée dorado dorada oro gold golden", "purple": "violet violette morado morada púrpura lila", "pink": "rosa rosé rosado pinkes",
    "yellow": "jaune amarillo amarilla gelb", "white": "blanc blanche blanco blanca weiß weiss"}.items():
    THINGS[_name] += " " + _more
for _name, _more in {
    "delivery": "livraison livrer entrega envío envio lieferung versand liefer", "returns": "retour annuler rembours devolver devolución cancelar reembolso rückgabe stornieren zurückgeben",
    "pay": "paiement payer pago pagar zahlung bezahlen zahlen", "size": "taille tailles talla tallas größe grösse", "colours": "couleur couleurs color colores farbe farben",
    "sad": "triste seul seule solo sola traurig einsam", "thanks": "merci gracias danke dankeschön", "bye": "revoir adieu adiós tschüss tschüs wiedersehen", "hello": "bonjour bonsoir salut hola hallo guten",
    "help": "aide aider ayuda ayudar hilfe helfen"}.items():
    TALK[_name] += " " + _more
PHRASES = {  # written as whole phrases, because their single words mean other things
    "delivery": ["ఎప్పుడు వస్తుంది", "कब आएगा", "कब मिलेगा", "कधी येईल", "எப்போது வரும்", "ಯಾವಾಗ ಬರುತ್ತದೆ", "എപ്പോൾ വരും", "কবে আসবে", "ક્યારે આવશે", "ਕਦੋਂ ਆਵੇਗ", "eppudu vastundi", "kab aayega", "kab milega", "kadhi yeil"],
    "how": ["ఎలా ఉన్న", "कैसे हो", "कैसे हैं", "कैसी हो", "कैसी हैं", "क्या हाल", "कसा आहे", "कशी आहे", "कसे आहा", "कसं काय", "எப்படி இருக்க", "কেমন আছ", "કેમ છો", "ਕਿਵੇਂ ਹੋ", "ਕੀ ਹਾਲ", "എങ്ങനെയുണ്ട്",
            "ela unna", "kaise ho", "kaise hain", "kaisi ho", "kasa ahe", "kase aahat", "kashi ahe", "kem cho", "kem chho", "kemon ach", "ki haal", "kya haal", "epdi iruk", "eppadi iruk",
            "comment vas", "comment allez", "comment ça va", "ça va", "cómo estás", "como estas", "qué tal", "wie geht"],
    "love": ["love you", "ప్రేమిస్తున్నా", "ఐ లవ్ యూ", "premistunna", "प्यार करत", "आई लव यू", "pyaar kart", "pyar kart", "प्रेम करत", "prem kart", "காதலிக்கிற", "ஐ லவ் யூ", "kadhalikkir", "ಪ್ರೀತಿಸುತ್ತ", "preetisutt",
             "സ്നേഹിക്കുന്ന", "snehikkunn", "ভালোবাসি", "bhalobasi", "પ્રેમ કરુ", "prem karu", "ਪਿਆਰ ਕਰਦ", "t'aime", "vous aime", "te quiero mucho", "te amo", "liebe dich", "hab dich lieb"],
    "christmas": ["merry christmas", "happy christmas", "క్రిస్మస్ శుభాకాంక్ష", "మెర్రీ క్రిస్మస్", "क्रिसमस की", "मेरी क्रिसमस", "मेरी ख्रिसमस", "नाताळच्या", "கிறிஸ்துமஸ் வாழ்த்", "மெர்ரி கிறிஸ்து", "ಕ್ರಿಸ್ಮಸ್ ಶುಭ", "ಮೆರ್ರಿ ಕ್ರಿಸ್",
                  "ക്രിസ്മസ് ആശംസ", "മെറി ക്രിസ്", "শুভ বড়দিন", "মেরি ক্রিস", "મેરી ક્રિસમસ", "નાતાલની", "ਮੈਰੀ ਕ੍ਰਿਸਮਸ", "ਕ੍ਰਿਸਮਸ ਦੀ", "joyeux noël", "joyeux noel", "feliz navidad", "frohe weihnacht", "fröhliche weihnacht"],
    "ate": ["ఏం తిన్న", "ఏమి తిన్న", "తిన్నావా", "తిన్నారా", "భోజనం చేశా", "em tinna", "emi tinna", "tinnava", "tinnara", "क्या खाया", "खाना खाया", "kya khaya", "khana khaya", "काय खाल्ल", "जेवलास", "जेवलात", "kay khall", "jevla",
            "சாப்பிட்ட", "sapit", "saapit", "ಊಟ ಆಯ್ತ", "ಊಟ ಮಾಡಿದ", "ಏನು ತಿಂದ", "oota aay", "oota madid", "കഴിച്ച", "kazhich", "কী খেলে", "কি খেলে", "খেয়েছ", "kheyech", "શું ખાધ", "જમ્યા", "shu khadh", "jamya",
            "ਕੀ ਖਾਧ", "ਖਾਣਾ ਖਾ", "ki khadha", "mangé", "as mange", "comiste", "has comido", "gegessen", "did you eat", "you have for"],
    "sad": ["মন খারাপ"], "who": ["qui es-tu", "qui êtes-vous", "comment tu t'appelles", "quién eres", "quien eres", "cómo te llamas", "wer bist du", "wie heißt du", "তুমি কে", "আপনি কে", "క్యా నామ్", "నీ పేరు", "మీ పేరు", "तुम्हारा नाम", "आपका नाम", "तुझं नाव", "உங்கள் பெயர்", "ನಿಮ್ಮ ಹೆಸರು", "നിങ്ങളുടെ പേര", "તમારું નામ", "ਤੁਹਾਡਾ ਨਾਮ"],
    "help": ["ఏం చేయగల", "ఏమి చేయగల", "क्या कर सकते", "काय करू शकता", "என்ன செய்ய", "ಏನು ಮಾಡ", "എന്ത് ചെയ്യ", "কী করতে", "શું કરી", "ਕੀ ਕਰ ਸਕਦੇ", "que peux-tu", "que pouvez-vous", "qué puedes", "que puedes", "was kannst du"],
}
_LOOSE = {"కब", "कब", "आएगा", "तक", "कधी", "येईल", "ఎప్పుడు", "వస్తుంది", "எப்போது", "வரும்", "ಯಾವಾಗ", "ಬರುತ್ತದೆ", "എപ്പോൾ", "വരും", "কবে", "আসবে", "ક્યારે", "આવશે", "ਕਦੋਂ",
          "मन", "মন", "খারাপ", "ఏ", "ఎలా", "ఉన్న", "कैसे", "कैसी", "हो", "हैं", "क्या", "हाल", "कसा", "कशी", "कसे", "आहे", "आहेस", "எப்படி", "இருக்க", "কেমন", "আছ", "আছেন", "કેમ", "છો", "છે", "ਕਿਵੇਂ",
          "ਹੋ", "ਕੀ", "ਹਾਲ", "ela", "unna", "kaise", "ho", "hain", "kaisi", "kasa", "ahe", "kase", "aahat", "kashi", "epdi", "iruk", "eppadi", "kemon", "ach", "kem", "cho", "chho", "তুমি", "আপনি", "কে",
          "కౌన", "ఏం", "ఏమి", "చేయ", "कर", "காय", "करू", "என்ன", "செய்ய", "sat", "sri", "ਸ੍ਰੀ", "hai", "వెళ్తాను", "येतो", "येते", "ഒറ്റ", "একা"}
_THINGS = {k: [w for w in v.split() if w not in _LOOSE] for k, v in THINGS.items()}
_TALK = {k: [w for w in v.split() if w not in _LOOSE] for k, v in TALK.items()}
THOUSAND = r"వేల|వెయ్యి|हज़ार|हजार|ஆயிர|ಸಾವಿರ|ആയിര|হাজার|હજાર|ਹਜ਼ਾਰ|ਹਜ਼ਾਰ|velu|vela|hazaar|hazar|hajar|aayiram|ayiram|savira|k\b|thousand|mille|mil\b|tausend"


def _plain(text: str) -> str:
    """Native digits become 0-9, and one spelling is used for letters with two."""
    text = unicodedata.normalize("NFC", text.lower().replace("’", "'"))
    return "".join(str(unicodedata.digit(c)) if c.isdigit() and not c.isascii() else c for c in text)


def _has(words: list[str], known: list[str]) -> bool:
    return any(w == k or len(k) > 2 and w.startswith(k) for w in words for k in known)


def subjects(message: str) -> tuple[list[str], str | None, int | None]:
    """(English words for the pieces, colours and occasions, what the talk is about, the budget)."""
    text = _plain(message)
    words = re.findall(r"[^\s.,!?।;:\"'()]+", text)
    things = [name for name, known in _THINGS.items() if _has(words, [_plain(k) for k in known])]
    talk = next((name for name, known in PHRASES.items() if any(_plain(p) in text for p in known)), None)
    talk = talk or next((name for name, known in _TALK.items() if _has(words, [_plain(k) for k in known])), None)
    money = re.search(rf"(\d[\d,]*)\s*({THOUSAND})?", text)
    budget = int(money[1].replace(",", "")) * (1000 if money[2] else 1) if money else None
    return things, talk, budget if budget and 500 <= budget <= 10_000_000 else None


# ---------- Sol's own words, for when Gemini is not switched on ----------
SAY = {
 "te": {
  "hello": "నమస్కారం! నేను సోల్‌ని, బెల్లెవాక్స్‌లో మీ స్టైలిస్ట్‌ని. మీరు ఎలా ఉన్నారు? ఈరోజు మీకు ఎలా సహాయం చేయగలను?",
  "how": "నేను చాలా బాగున్నాను, అడిగినందుకు ధన్యవాదాలు! మీరు ఎలా ఉన్నారు?",
  "thanks": "మీకు స్వాగతం! మీకు సహాయం చేయడం నాకు ఆనందంగా ఉంది.",
  "bye": "వెళ్లి రండి! మీ రోజు అందంగా గడవాలని కోరుకుంటున్నాను.",
  "who": "నేను సోల్‌ని: ఆటోమేటెడ్ స్టైలిస్ట్‌ని, మనిషిని కాదు. దుస్తులు, రంగులు, నగలు ఎంచుకోవడంలో సహాయం చేస్తాను.",
  "help": "సందర్భానికి తగిన దుస్తులు, మీకు నప్పే రంగులు, నగలు సూచించగలను. ముందుగా చెప్పండి, ఏ సందర్భం కోసం?",
  "picks": "ఇవి మీకు చాలా అందంగా ఉంటాయి. రంగు లేదా బడ్జెట్ చెబితే ఇంకా బాగా ఎంచుతాను.",
  "near": "సరిగ్గా అలాంటిది లేదు, కానీ దీనికి దగ్గరగా ఉన్నవి ఇవి.",
  "colours": "మీకు నప్పే రంగులు తెలుసుకోవడానికి పైన ఉన్న “Find your colours” పేజీ తెరవండి. ఫోటో ఇవ్వడం మీ ఇష్టం, మేము దాన్ని దాచుకోము.",
  "delivery": "సాధారణ డెలివరీ 5 నుండి 7 రోజులు, ఉచితం. ఎక్స్‌ప్రెస్ 2 రోజులు, ₹499. ఇది ప్రదర్శన షాప్ మాత్రమే, కాబట్టి నిజంగా ఏదీ పంపబడదు.",
  "returns": "మీ అకౌంట్ పేజీలో ఆర్డర్‌ను రద్దు చేయవచ్చు. ఇది ప్రదర్శన షాప్ కాబట్టి డబ్బు తీసుకోము.",
  "pay": "ఇది ప్రదర్శన షాప్, కాబట్టి ఎలాంటి చెల్లింపు తీసుకోము.",
  "size": "ప్రతి దుస్తుల పేజీలో సైజులు ఉంటాయి. రెండు సైజుల మధ్య ఉంటే పెద్దది ఎంచుకోండి. చీరలు ఫ్రీ సైజ్.",
  "sad": "అది విని బాధగా ఉంది. మీరు ఒంటరి కాదు, నేను వింటున్నాను. ఏం జరిగిందో చెప్పాలనిపిస్తే చెప్పండి. మీకు దగ్గరివారితో కూడా మాట్లాడండి.",
  "lost": "క్షమించండి, అది నాకు సరిగ్గా అర్థం కాలేదు. ఏ సందర్భం, ఏ రంగు లేదా ఎలాంటి దుస్తులు కావాలో చెప్పండి.",
  "chips": ["పెళ్లికి దుస్తులు", "పార్టీకి గౌన్", "ఎరుపు చీర", "నా రంగులు"]},
 "hi": {
  "hello": "नमस्ते! मैं सोल हूँ, बेलेवॉक्स में आपका स्टाइलिस्ट। आप कैसे हैं? आज मैं आपकी क्या मदद कर सकता हूँ?",
  "how": "मैं बहुत अच्छा हूँ, पूछने के लिए धन्यवाद! आप कैसे हैं?",
  "thanks": "आपका स्वागत है! आपकी मदद करके मुझे खुशी हुई।",
  "bye": "फिर मिलेंगे! आपका दिन सुंदर हो।",
  "who": "मैं सोल हूँ: एक ऑटोमेटेड स्टाइलिस्ट, इंसान नहीं। कपड़े, रंग और गहने चुनने में मदद करता हूँ।",
  "help": "मैं मौके के हिसाब से कपड़े, आप पर जँचने वाले रंग और गहने सुझा सकता हूँ। पहले बताइए, किस मौके के लिए चाहिए?",
  "picks": "ये आप पर बहुत सुंदर लगेंगे। रंग या बजट बताएँ, तो मैं और बेहतर चुन सकता हूँ।",
  "near": "बिल्कुल वैसा तो नहीं है, लेकिन ये उसके सबसे करीब हैं।",
  "colours": "आप पर कौन से रंग जँचते हैं, यह जानने के लिए ऊपर “Find your colours” पेज खोलिए। फ़ोटो देना आपकी मर्ज़ी है, और हम उसे सेव नहीं करते।",
  "delivery": "सामान्य डिलीवरी 5 से 7 दिन में, मुफ़्त। एक्सप्रेस 2 दिन में, ₹499। यह सिर्फ़ एक डेमो दुकान है, इसलिए असल में कुछ भेजा नहीं जाता।",
  "returns": "आप अपने अकाउंट पेज से ऑर्डर रद्द कर सकते हैं। यह डेमो दुकान है, इसलिए कोई पैसा नहीं लिया जाता।",
  "pay": "यह एक डेमो दुकान है, इसलिए कोई भुगतान नहीं लिया जाता।",
  "size": "हर पोशाक के पेज पर साइज़ दिए हैं। दो साइज़ के बीच हों, तो बड़ा वाला चुनिए। साड़ियाँ फ़्री साइज़ हैं।",
  "sad": "यह सुनकर दुख हुआ। आप अकेले नहीं हैं, मैं सुन रहा हूँ। मन हो तो बताइए क्या हुआ। अपने किसी करीबी से भी बात कीजिए।",
  "lost": "माफ़ कीजिए, यह मैं ठीक से समझ नहीं पाया। बताइए, किस मौके के लिए, कौन सा रंग या कैसी पोशाक चाहिए?",
  "chips": ["शादी के लिए कपड़े", "पार्टी के लिए गाउन", "लाल साड़ी", "मेरे रंग"]},
 "mr": {
  "hello": "नमस्कार! मी सोल, बेलेव्हॉक्समधला तुमचा स्टायलिस्ट. तुम्ही कसे आहात? आज मी तुम्हाला काय मदत करू?",
  "how": "मी एकदम मजेत आहे, विचारल्याबद्दल धन्यवाद! तुम्ही कसे आहात?",
  "thanks": "तुमचं स्वागत आहे! तुम्हाला मदत करून मला आनंद झाला.",
  "bye": "पुन्हा भेटू! तुमचा दिवस छान जावो.",
  "who": "मी सोल: एक ऑटोमेटेड स्टायलिस्ट, माणूस नाही. कपडे, रंग आणि दागिने निवडायला मदत करतो.",
  "help": "मी प्रसंगानुसार कपडे, तुम्हाला शोभणारे रंग आणि दागिने सुचवू शकतो. आधी सांगा, कोणत्या प्रसंगासाठी हवं आहे?",
  "picks": "हे तुम्हाला खूप सुंदर दिसतील. रंग किंवा बजेट सांगितलंत, तर मी आणखी चांगलं निवडू शकतो.",
  "near": "अगदी तसंच नाही, पण हे त्याच्या सर्वात जवळचे आहेत.",
  "colours": "तुम्हाला कोणते रंग शोभतात हे पाहण्यासाठी वर “Find your colours” पान उघडा. फोटो देणं ऐच्छिक आहे आणि आम्ही तो साठवत नाही.",
  "delivery": "साधी डिलिव्हरी 5 ते 7 दिवसांत, मोफत. एक्सप्रेस 2 दिवसांत, ₹499. हे फक्त डेमो दुकान आहे, त्यामुळे प्रत्यक्षात काहीही पाठवलं जात नाही.",
  "returns": "तुमच्या अकाउंट पानावरून ऑर्डर रद्द करता येते. हे डेमो दुकान आहे, त्यामुळे पैसे घेतले जात नाहीत.",
  "pay": "हे डेमो दुकान आहे, त्यामुळे कोणतंही पेमेंट घेतलं जात नाही.",
  "size": "प्रत्येक पोशाखाच्या पानावर साइज दिले आहेत. दोन साइजच्या मध्ये असाल, तर मोठा निवडा. साड्या फ्री साइज आहेत.",
  "sad": "हे ऐकून वाईट वाटलं. तुम्ही एकटे नाही आहात, मी ऐकतो आहे. वाटलं तर काय झालं ते सांगा. जवळच्या व्यक्तीशीही बोला.",
  "lost": "माफ करा, हे मला नीट समजलं नाही. कोणता प्रसंग, कोणता रंग किंवा कसा पोशाख हवा आहे ते सांगाल का?",
  "chips": ["लग्नासाठी कपडे", "पार्टीसाठी गाउन", "लाल साडी", "माझे रंग"]},
 "ta": {
  "hello": "வணக்கம்! நான் சோல், பெல்லவோவில் உங்கள் ஸ்டைலிஸ்ட். நீங்கள் எப்படி இருக்கிறீர்கள்? இன்று உங்களுக்கு எப்படி உதவலாம்?",
  "how": "நான் மிகவும் நன்றாக இருக்கிறேன், கேட்டதற்கு நன்றி! நீங்கள் எப்படி இருக்கிறீர்கள்?",
  "thanks": "மகிழ்ச்சி! உங்களுக்கு உதவியது எனக்கும் சந்தோஷம்.",
  "bye": "மீண்டும் சந்திப்போம்! உங்கள் நாள் இனிதாக அமையட்டும்.",
  "who": "நான் சோல்: ஒரு தானியங்கி ஸ்டைலிஸ்ட், மனிதர் அல்ல. உடைகள், நிறங்கள், நகைகள் தேர்வு செய்ய உதவுகிறேன்.",
  "help": "நிகழ்ச்சிக்கு ஏற்ற உடைகள், உங்களுக்குப் பொருந்தும் நிறங்கள், நகைகளைப் பரிந்துரைக்கிறேன். முதலில் சொல்லுங்கள், எந்த நிகழ்ச்சிக்கு?",
  "picks": "இவை உங்களுக்கு மிகவும் அழகாக இருக்கும். நிறம் அல்லது பட்ஜெட் சொன்னால் இன்னும் நன்றாகத் தேர்வு செய்வேன்.",
  "near": "அதேபோல் சரியாக இல்லை, ஆனால் இவை அதற்கு மிக நெருக்கமானவை.",
  "colours": "உங்களுக்குப் பொருந்தும் நிறங்களை அறிய, மேலே உள்ள “Find your colours” பக்கத்தைத் திறக்கவும். புகைப்படம் தருவது உங்கள் விருப்பம், நாங்கள் அதைச் சேமிப்பதில்லை.",
  "delivery": "சாதாரண டெலிவரி 5 முதல் 7 நாட்கள், இலவசம். எக்ஸ்பிரஸ் 2 நாட்கள், ₹499. இது ஒரு மாதிரி கடை மட்டுமே, எனவே உண்மையில் எதுவும் அனுப்பப்படாது.",
  "returns": "உங்கள் கணக்குப் பக்கத்தில் ஆர்டரை ரத்து செய்யலாம். இது மாதிரி கடை என்பதால் பணம் வாங்குவதில்லை.",
  "pay": "இது ஒரு மாதிரி கடை, எனவே எந்தப் பணமும் வாங்குவதில்லை.",
  "size": "ஒவ்வொரு உடையின் பக்கத்திலும் அளவுகள் உள்ளன. இரண்டு அளவுகளுக்கு இடையில் இருந்தால் பெரியதைத் தேர்ந்தெடுங்கள். புடவைகள் ஃப்ரீ சைஸ்.",
  "sad": "இதைக் கேட்க வருத்தமாக இருக்கிறது. நீங்கள் தனியாக இல்லை, நான் கேட்கிறேன். விரும்பினால் என்ன நடந்தது என்று சொல்லுங்கள். உங்களுக்கு நெருக்கமானவரிடமும் பேசுங்கள்.",
  "lost": "மன்னிக்கவும், அது எனக்குச் சரியாகப் புரியவில்லை. எந்த நிகழ்ச்சி, எந்த நிறம் அல்லது எப்படிப்பட்ட உடை வேண்டும் என்று சொல்லுங்கள்.",
  "chips": ["திருமணத்திற்கு உடை", "பார்ட்டிக்கு கவுன்", "சிவப்பு புடவை", "என் நிறங்கள்"]},
 "kn": {
  "hello": "ನಮಸ್ಕಾರ! ನಾನು ಸೋಲ್, ಬೆಲ್ಲೆವಾದಲ್ಲಿ ನಿಮ್ಮ ಸ್ಟೈಲಿಸ್ಟ್. ನೀವು ಹೇಗಿದ್ದೀರಿ? ಇಂದು ನಿಮಗೆ ಹೇಗೆ ಸಹಾಯ ಮಾಡಲಿ?",
  "how": "ನಾನು ತುಂಬಾ ಚೆನ್ನಾಗಿದ್ದೇನೆ, ಕೇಳಿದ್ದಕ್ಕೆ ಧನ್ಯವಾದಗಳು! ನೀವು ಹೇಗಿದ್ದೀರಿ?",
  "thanks": "ಸ್ವಾಗತ! ನಿಮಗೆ ಸಹಾಯ ಮಾಡಿದ್ದು ನನಗೂ ಸಂತೋಷ.",
  "bye": "ಮತ್ತೆ ಸಿಗೋಣ! ನಿಮ್ಮ ದಿನ ಸುಂದರವಾಗಿರಲಿ.",
  "who": "ನಾನು ಸೋಲ್: ಸ್ವಯಂಚಾಲಿತ ಸ್ಟೈಲಿಸ್ಟ್, ಮನುಷ್ಯನಲ್ಲ. ಬಟ್ಟೆ, ಬಣ್ಣ ಮತ್ತು ಆಭರಣ ಆಯ್ಕೆ ಮಾಡಲು ಸಹಾಯ ಮಾಡುತ್ತೇನೆ.",
  "help": "ಸಂದರ್ಭಕ್ಕೆ ತಕ್ಕ ಬಟ್ಟೆ, ನಿಮಗೆ ಒಪ್ಪುವ ಬಣ್ಣ ಮತ್ತು ಆಭರಣ ಸೂಚಿಸಬಲ್ಲೆ. ಮೊದಲು ಹೇಳಿ, ಯಾವ ಸಂದರ್ಭಕ್ಕೆ ಬೇಕು?",
  "picks": "ಇವು ನಿಮಗೆ ತುಂಬಾ ಚೆನ್ನಾಗಿ ಕಾಣುತ್ತವೆ. ಬಣ್ಣ ಅಥವಾ ಬಜೆಟ್ ಹೇಳಿದರೆ ಇನ್ನೂ ಚೆನ್ನಾಗಿ ಆಯ್ಕೆ ಮಾಡುತ್ತೇನೆ.",
  "near": "ಸರಿಯಾಗಿ ಅಂಥದ್ದು ಇಲ್ಲ, ಆದರೆ ಇವು ಅದಕ್ಕೆ ಹತ್ತಿರವಾಗಿವೆ.",
  "colours": "ನಿಮಗೆ ಒಪ್ಪುವ ಬಣ್ಣಗಳನ್ನು ತಿಳಿಯಲು ಮೇಲಿರುವ “Find your colours” ಪುಟ ತೆರೆಯಿರಿ. ಫೋಟೋ ಕೊಡುವುದು ನಿಮ್ಮ ಇಷ್ಟ, ನಾವು ಅದನ್ನು ಉಳಿಸುವುದಿಲ್ಲ.",
  "delivery": "ಸಾಮಾನ್ಯ ಡೆಲಿವರಿ 5 ರಿಂದ 7 ದಿನ, ಉಚಿತ. ಎಕ್ಸ್‌ಪ್ರೆಸ್ 2 ದಿನ, ₹499. ಇದು ಪ್ರದರ್ಶನ ಅಂಗಡಿ ಮಾತ್ರ, ಹಾಗಾಗಿ ನಿಜವಾಗಿ ಏನನ್ನೂ ಕಳುಹಿಸುವುದಿಲ್ಲ.",
  "returns": "ನಿಮ್ಮ ಖಾತೆ ಪುಟದಲ್ಲಿ ಆರ್ಡರ್ ರದ್ದು ಮಾಡಬಹುದು. ಇದು ಪ್ರದರ್ಶನ ಅಂಗಡಿ, ಹಾಗಾಗಿ ಹಣ ತೆಗೆದುಕೊಳ್ಳುವುದಿಲ್ಲ.",
  "pay": "ಇದು ಪ್ರದರ್ಶನ ಅಂಗಡಿ, ಹಾಗಾಗಿ ಯಾವುದೇ ಪಾವತಿ ತೆಗೆದುಕೊಳ್ಳುವುದಿಲ್ಲ.",
  "size": "ಪ್ರತಿ ಉಡುಪಿನ ಪುಟದಲ್ಲಿ ಅಳತೆಗಳಿವೆ. ಎರಡು ಅಳತೆಗಳ ನಡುವೆ ಇದ್ದರೆ ದೊಡ್ಡದನ್ನು ಆರಿಸಿ. ಸೀರೆಗಳು ಫ್ರೀ ಸೈಜ್.",
  "sad": "ಅದನ್ನು ಕೇಳಿ ಬೇಸರವಾಯಿತು. ನೀವು ಒಂಟಿಯಲ್ಲ, ನಾನು ಕೇಳುತ್ತಿದ್ದೇನೆ. ಹೇಳಬೇಕೆನಿಸಿದರೆ ಏನಾಯಿತು ಹೇಳಿ. ನಿಮ್ಮ ಆಪ್ತರ ಜೊತೆಯೂ ಮಾತನಾಡಿ.",
  "lost": "ಕ್ಷಮಿಸಿ, ಅದು ನನಗೆ ಸರಿಯಾಗಿ ಅರ್ಥವಾಗಲಿಲ್ಲ. ಯಾವ ಸಂದರ್ಭ, ಯಾವ ಬಣ್ಣ ಅಥವಾ ಎಂಥ ಉಡುಪು ಬೇಕು ಹೇಳಿ.",
  "chips": ["ಮದುವೆಗೆ ಬಟ್ಟೆ", "ಪಾರ್ಟಿಗೆ ಗೌನ್", "ಕೆಂಪು ಸೀರೆ", "ನನ್ನ ಬಣ್ಣಗಳು"]},
 "ml": {
  "hello": "നമസ്കാരം! ഞാൻ സോൾ, ബെല്ലെവോയിലെ നിങ്ങളുടെ സ്റ്റൈലിസ്റ്റ്. നിങ്ങൾക്ക് സുഖമാണോ? ഇന്ന് ഞാൻ എങ്ങനെ സഹായിക്കണം?",
  "how": "എനിക്ക് നല്ല സുഖമാണ്, ചോദിച്ചതിന് നന്ദി! നിങ്ങൾക്ക് സുഖമാണോ?",
  "thanks": "സന്തോഷം! നിങ്ങളെ സഹായിക്കാൻ കഴിഞ്ഞതിൽ എനിക്കും സന്തോഷമുണ്ട്.",
  "bye": "വീണ്ടും കാണാം! നിങ്ങളുടെ ദിവസം മനോഹരമാകട്ടെ.",
  "who": "ഞാൻ സോൾ: ഒരു ഓട്ടോമേറ്റഡ് സ്റ്റൈലിസ്റ്റാണ്, മനുഷ്യനല്ല. വസ്ത്രങ്ങളും നിറങ്ങളും ആഭരണങ്ങളും തിരഞ്ഞെടുക്കാൻ സഹായിക്കും.",
  "help": "അവസരത്തിന് ചേർന്ന വസ്ത്രങ്ങളും നിങ്ങൾക്ക് ഇണങ്ങുന്ന നിറങ്ങളും ആഭരണങ്ങളും നിർദ്ദേശിക്കാം. ആദ്യം പറയൂ, ഏത് അവസരത്തിനാണ്?",
  "picks": "ഇവ നിങ്ങൾക്ക് വളരെ ഭംഗിയായിരിക്കും. നിറമോ ബജറ്റോ പറഞ്ഞാൽ ഇനിയും നന്നായി തിരഞ്ഞെടുക്കാം.",
  "near": "അതുപോലെ തന്നെയുള്ളത് ഇല്ല, പക്ഷേ അതിനോട് ഏറ്റവും അടുത്തവ ഇവയാണ്.",
  "colours": "നിങ്ങൾക്ക് ഇണങ്ങുന്ന നിറങ്ങൾ അറിയാൻ മുകളിലെ “Find your colours” പേജ് തുറക്കൂ. ഫോട്ടോ നൽകുന്നത് നിങ്ങളുടെ ഇഷ്ടമാണ്, ഞങ്ങൾ അത് സൂക്ഷിക്കില്ല.",
  "delivery": "സാധാരണ ഡെലിവറി 5 മുതൽ 7 ദിവസം, സൗജന്യം. എക്സ്പ്രസ് 2 ദിവസം, ₹499. ഇതൊരു ഡെമോ കടയാണ്, അതിനാൽ യഥാർത്ഥത്തിൽ ഒന്നും അയയ്ക്കുന്നില്ല.",
  "returns": "നിങ്ങളുടെ അക്കൗണ്ട് പേജിൽ ഓർഡർ റദ്ദാക്കാം. ഇതൊരു ഡെമോ കടയായതിനാൽ പണം വാങ്ങുന്നില്ല.",
  "pay": "ഇതൊരു ഡെമോ കടയാണ്, അതിനാൽ പണമൊന്നും വാങ്ങുന്നില്ല.",
  "size": "ഓരോ വസ്ത്രത്തിന്റെയും പേജിൽ സൈസുകൾ ഉണ്ട്. രണ്ട് സൈസുകൾക്കിടയിലാണെങ്കിൽ വലുത് എടുക്കൂ. സാരികൾ ഫ്രീ സൈസാണ്.",
  "sad": "അത് കേട്ടപ്പോൾ വിഷമം തോന്നി. നിങ്ങൾ ഒറ്റയ്ക്കല്ല, ഞാൻ കേൾക്കുന്നുണ്ട്. പറയാൻ തോന്നിയാൽ എന്തുണ്ടായെന്ന് പറയൂ. അടുപ്പമുള്ള ഒരാളോടും സംസാരിക്കൂ.",
  "lost": "ക്ഷമിക്കണം, അത് എനിക്ക് ശരിക്കും മനസ്സിലായില്ല. ഏത് അവസരം, ഏത് നിറം, അല്ലെങ്കിൽ എങ്ങനെയുള്ള വസ്ത്രം വേണമെന്ന് പറയൂ.",
  "chips": ["കല്യാണത്തിന് വസ്ത്രം", "പാർട്ടിക്ക് ഗൗൺ", "ചുവപ്പ് സാരി", "എന്റെ നിറങ്ങൾ"]},
 "bn": {
  "hello": "নমস্কার! আমি সোল, বেলেভোয়ায় আপনার স্টাইলিস্ট। আপনি কেমন আছেন? আজ আপনাকে কীভাবে সাহায্য করতে পারি?",
  "how": "আমি খুব ভালো আছি, জিজ্ঞেস করার জন্য ধন্যবাদ! আপনি কেমন আছেন?",
  "thanks": "আপনাকে স্বাগত! সাহায্য করতে পেরে আমারও ভালো লাগল।",
  "bye": "আবার দেখা হবে! আপনার দিনটা সুন্দর কাটুক।",
  "who": "আমি সোল: একজন স্বয়ংক্রিয় স্টাইলিস্ট, মানুষ নই। পোশাক, রং আর গয়না বাছতে সাহায্য করি।",
  "help": "আমি উপলক্ষ অনুযায়ী পোশাক, আপনাকে মানায় এমন রং আর গয়না বলতে পারি। আগে বলুন, কোন উপলক্ষের জন্য?",
  "picks": "এগুলো আপনাকে খুব সুন্দর মানাবে। রং বা বাজেট বললে আরও ভালো করে বেছে দেব।",
  "near": "ঠিক তেমনটা নেই, তবে এগুলো তার সবচেয়ে কাছাকাছি।",
  "colours": "কোন রং আপনাকে মানায় জানতে উপরের “Find your colours” পাতাটি খুলুন। ছবি দেওয়া আপনার ইচ্ছা, আর আমরা তা জমা রাখি না।",
  "delivery": "সাধারণ ডেলিভারি ৫ থেকে ৭ দিন, বিনামূল্যে। এক্সপ্রেস ২ দিন, ₹৪৯৯। এটি শুধু একটি ডেমো দোকান, তাই আসলে কিছুই পাঠানো হয় না।",
  "returns": "আপনার অ্যাকাউন্ট পাতা থেকে অর্ডার বাতিল করতে পারেন। এটি ডেমো দোকান, তাই কোনো টাকা নেওয়া হয় না।",
  "pay": "এটি একটি ডেমো দোকান, তাই কোনো টাকা নেওয়া হয় না।",
  "size": "প্রতিটি পোশাকের পাতায় সাইজ দেওয়া আছে। দুটো সাইজের মাঝামাঝি হলে বড়টা নিন। শাড়ি ফ্রি সাইজ।",
  "sad": "শুনে খারাপ লাগল। আপনি একা নন, আমি শুনছি। ইচ্ছে হলে বলুন কী হয়েছে। কাছের কারও সঙ্গেও কথা বলুন।",
  "lost": "দুঃখিত, এটা ঠিক বুঝতে পারলাম না। কোন উপলক্ষ, কোন রং বা কেমন পোশাক চান, একটু বলবেন?",
  "chips": ["বিয়ের পোশাক", "পার্টির গাউন", "লাল শাড়ি", "আমার রং"]},
 "gu": {
  "hello": "નમસ્તે! હું સોલ, બેલેવોમાં તમારો સ્ટાઇલિસ્ટ. તમે કેમ છો? આજે હું તમારી શું મદદ કરું?",
  "how": "હું એકદમ મજામાં છું, પૂછવા બદલ આભાર! તમે કેમ છો?",
  "thanks": "તમારું સ્વાગત છે! તમારી મદદ કરીને મને આનંદ થયો.",
  "bye": "ફરી મળીશું! તમારો દિવસ સુંદર રહે.",
  "who": "હું સોલ છું: એક ઓટોમેટેડ સ્ટાઇલિસ્ટ, માણસ નહીં. કપડાં, રંગ અને ઘરેણાં પસંદ કરવામાં મદદ કરું છું.",
  "help": "હું પ્રસંગ પ્રમાણે કપડાં, તમને શોભે એવા રંગ અને ઘરેણાં સૂચવી શકું છું. પહેલાં કહો, કયા પ્રસંગ માટે જોઈએ છે?",
  "picks": "આ તમને ખૂબ સુંદર લાગશે. રંગ કે બજેટ કહેશો, તો હું વધુ સારું પસંદ કરી શકીશ.",
  "near": "બરાબર એવું તો નથી, પણ આ તેની સૌથી નજીક છે.",
  "colours": "તમને કયા રંગ શોભે છે તે જાણવા ઉપરનું “Find your colours” પેજ ખોલો. ફોટો આપવો તમારી ઇચ્છા છે, અને અમે તેને સાચવતા નથી.",
  "delivery": "સામાન્ય ડિલિવરી 5 થી 7 દિવસમાં, મફત. એક્સપ્રેસ 2 દિવસમાં, ₹499. આ ફક્ત ડેમો દુકાન છે, એટલે ખરેખર કંઈ મોકલાતું નથી.",
  "returns": "તમારા એકાઉન્ટ પેજ પરથી ઓર્ડર રદ કરી શકો છો. આ ડેમો દુકાન છે, એટલે પૈસા લેવાતા નથી.",
  "pay": "આ ડેમો દુકાન છે, એટલે કોઈ ચુકવણી લેવાતી નથી.",
  "size": "દરેક પોશાકના પેજ પર સાઇઝ આપેલી છે. બે સાઇઝની વચ્ચે હો, તો મોટી પસંદ કરો. સાડીઓ ફ્રી સાઇઝ છે.",
  "sad": "આ સાંભળીને દુઃખ થયું. તમે એકલા નથી, હું સાંભળું છું. મન થાય તો કહો શું થયું. તમારા નજીકના કોઈ સાથે પણ વાત કરો.",
  "lost": "માફ કરશો, એ મને બરાબર સમજાયું નહીં. કયો પ્રસંગ, કયો રંગ કે કેવો પોશાક જોઈએ છે તે કહેશો?",
  "chips": ["લગ્ન માટે કપડાં", "પાર્ટી માટે ગાઉન", "લાલ સાડી", "મારા રંગ"]},
 "pa": {
  "hello": "ਸਤ ਸ੍ਰੀ ਅਕਾਲ! ਮੈਂ ਸੋਲ ਹਾਂ, ਬੇਲੇਵੋ ਵਿੱਚ ਤੁਹਾਡਾ ਸਟਾਈਲਿਸਟ। ਤੁਸੀਂ ਕਿਵੇਂ ਹੋ? ਅੱਜ ਮੈਂ ਤੁਹਾਡੀ ਕੀ ਮਦਦ ਕਰ ਸਕਦਾ ਹਾਂ?",
  "how": "ਮੈਂ ਬਹੁਤ ਵਧੀਆ ਹਾਂ, ਪੁੱਛਣ ਲਈ ਧੰਨਵਾਦ! ਤੁਸੀਂ ਕਿਵੇਂ ਹੋ?",
  "thanks": "ਤੁਹਾਡਾ ਸੁਆਗਤ ਹੈ! ਤੁਹਾਡੀ ਮਦਦ ਕਰਕੇ ਮੈਨੂੰ ਖੁਸ਼ੀ ਹੋਈ।",
  "bye": "ਫਿਰ ਮਿਲਾਂਗੇ! ਤੁਹਾਡਾ ਦਿਨ ਸੋਹਣਾ ਲੰਘੇ।",
  "who": "ਮੈਂ ਸੋਲ ਹਾਂ: ਇੱਕ ਆਟੋਮੇਟਿਡ ਸਟਾਈਲਿਸਟ, ਇਨਸਾਨ ਨਹੀਂ। ਕੱਪੜੇ, ਰੰਗ ਅਤੇ ਗਹਿਣੇ ਚੁਣਨ ਵਿੱਚ ਮਦਦ ਕਰਦਾ ਹਾਂ।",
  "help": "ਮੈਂ ਮੌਕੇ ਮੁਤਾਬਕ ਕੱਪੜੇ, ਤੁਹਾਡੇ ਉੱਤੇ ਜਚਣ ਵਾਲੇ ਰੰਗ ਅਤੇ ਗਹਿਣੇ ਸੁਝਾ ਸਕਦਾ ਹਾਂ। ਪਹਿਲਾਂ ਦੱਸੋ, ਕਿਸ ਮੌਕੇ ਲਈ ਚਾਹੀਦਾ ਹੈ?",
  "picks": "ਇਹ ਤੁਹਾਡੇ ਉੱਤੇ ਬਹੁਤ ਸੋਹਣੇ ਲੱਗਣਗੇ। ਰੰਗ ਜਾਂ ਬਜਟ ਦੱਸੋ, ਤਾਂ ਮੈਂ ਹੋਰ ਵਧੀਆ ਚੁਣ ਸਕਦਾ ਹਾਂ।",
  "near": "ਬਿਲਕੁਲ ਉਹੋ ਜਿਹਾ ਤਾਂ ਨਹੀਂ ਹੈ, ਪਰ ਇਹ ਉਸ ਦੇ ਸਭ ਤੋਂ ਨੇੜੇ ਹਨ।",
  "colours": "ਤੁਹਾਡੇ ਉੱਤੇ ਕਿਹੜੇ ਰੰਗ ਜਚਦੇ ਹਨ, ਇਹ ਜਾਣਨ ਲਈ ਉੱਪਰ “Find your colours” ਪੇਜ ਖੋਲ੍ਹੋ। ਫੋਟੋ ਦੇਣਾ ਤੁਹਾਡੀ ਮਰਜ਼ੀ ਹੈ, ਅਤੇ ਅਸੀਂ ਉਸ ਨੂੰ ਸੰਭਾਲਦੇ ਨਹੀਂ।",
  "delivery": "ਆਮ ਡਿਲੀਵਰੀ 5 ਤੋਂ 7 ਦਿਨਾਂ ਵਿੱਚ, ਮੁਫ਼ਤ। ਐਕਸਪ੍ਰੈਸ 2 ਦਿਨਾਂ ਵਿੱਚ, ₹499। ਇਹ ਸਿਰਫ਼ ਇੱਕ ਡੈਮੋ ਦੁਕਾਨ ਹੈ, ਇਸ ਲਈ ਅਸਲ ਵਿੱਚ ਕੁਝ ਨਹੀਂ ਭੇਜਿਆ ਜਾਂਦਾ।",
  "returns": "ਤੁਸੀਂ ਆਪਣੇ ਅਕਾਊਂਟ ਪੇਜ ਤੋਂ ਆਰਡਰ ਰੱਦ ਕਰ ਸਕਦੇ ਹੋ। ਇਹ ਡੈਮੋ ਦੁਕਾਨ ਹੈ, ਇਸ ਲਈ ਕੋਈ ਪੈਸਾ ਨਹੀਂ ਲਿਆ ਜਾਂਦਾ।",
  "pay": "ਇਹ ਇੱਕ ਡੈਮੋ ਦੁਕਾਨ ਹੈ, ਇਸ ਲਈ ਕੋਈ ਭੁਗਤਾਨ ਨਹੀਂ ਲਿਆ ਜਾਂਦਾ।",
  "size": "ਹਰ ਪੋਸ਼ਾਕ ਦੇ ਪੇਜ ਉੱਤੇ ਸਾਈਜ਼ ਦਿੱਤੇ ਹਨ। ਦੋ ਸਾਈਜ਼ਾਂ ਦੇ ਵਿਚਕਾਰ ਹੋਵੋ, ਤਾਂ ਵੱਡਾ ਚੁਣੋ। ਸਾੜੀਆਂ ਫ੍ਰੀ ਸਾਈਜ਼ ਹਨ।",
  "sad": "ਇਹ ਸੁਣ ਕੇ ਦੁੱਖ ਹੋਇਆ। ਤੁਸੀਂ ਇਕੱਲੇ ਨਹੀਂ ਹੋ, ਮੈਂ ਸੁਣ ਰਿਹਾ ਹਾਂ। ਮਨ ਕਰੇ ਤਾਂ ਦੱਸੋ ਕੀ ਹੋਇਆ। ਆਪਣੇ ਕਿਸੇ ਨੇੜਲੇ ਨਾਲ ਵੀ ਗੱਲ ਕਰੋ।",
  "lost": "ਮਾਫ਼ ਕਰਨਾ, ਇਹ ਮੈਨੂੰ ਠੀਕ ਤਰ੍ਹਾਂ ਸਮਝ ਨਹੀਂ ਆਇਆ। ਕਿਹੜਾ ਮੌਕਾ, ਕਿਹੜਾ ਰੰਗ ਜਾਂ ਕਿਹੋ ਜਿਹੀ ਪੋਸ਼ਾਕ ਚਾਹੀਦੀ ਹੈ, ਦੱਸੋਗੇ?",
  "chips": ["ਵਿਆਹ ਲਈ ਕੱਪੜੇ", "ਪਾਰਟੀ ਲਈ ਗਾਊਨ", "ਲਾਲ ਸਾੜੀ", "ਮੇਰੇ ਰੰਗ"]},
 "fr": {
  "hello": "Bonjour ! Je suis Sol, votre styliste chez Bellevoix. Comment allez-vous ? Que puis-je faire pour vous aujourd'hui ?",
  "how": "Je vais à merveille, merci de demander ! Et vous, comment allez-vous ?",
  "thanks": "Avec grand plaisir ! Je suis ravi de vous aider.",
  "bye": "À très bientôt ! Je vous souhaite une très belle journée.",
  "who": "Je suis Sol, un styliste automatique et non une personne. Je vous aide à choisir des tenues, des couleurs et des bijoux.",
  "help": "Je peux vous proposer une tenue pour chaque occasion, des couleurs qui vous vont et des bijoux. Dites-moi, c'est pour quelle occasion ?",
  "picks": "Voici de très belles pièces pour vous. Donnez-moi une couleur ou un budget et je choisirai encore mieux.",
  "near": "Je n'ai pas exactement cela, mais voici ce qui s'en approche le plus.",
  "colours": "Pour découvrir les couleurs qui vous vont, ouvrez la page “Find your colours” en haut. La photo est facultative et nous ne la gardons pas.",
  "delivery": "La livraison standard prend 5 à 7 jours et elle est gratuite. L'express prend 2 jours pour ₹499. C'est une boutique de démonstration, donc rien n'est vraiment envoyé.",
  "returns": "Vous pouvez annuler une commande depuis la page de votre compte. C'est une boutique de démonstration, donc aucun argent n'est prélevé.",
  "pay": "C'est une boutique de démonstration, donc aucun paiement n'est demandé.",
  "size": "Les tailles sont sur la page de chaque pièce. Entre deux tailles, prenez la plus grande. Les saris sont en taille unique.",
  "sad": "Je suis désolé de l'apprendre. Vous n'êtes pas seul dans ce moment, je vous écoute. Racontez-moi si vous en avez envie, et parlez aussi à un proche.",
  "lost": "Pardon, je n'ai pas bien compris. Pour quelle occasion, dans quelle couleur ou quel genre de tenue cherchez-vous ?",
  "chips": ["Une tenue de mariage", "Une robe de soirée", "Un sari rouge", "Mes couleurs"]},
 "es": {
  "hello": "¡Hola! Soy Sol, tu estilista en Bellevoix. ¿Cómo estás? ¿En qué puedo ayudarte hoy?",
  "how": "¡Estoy de maravilla, gracias por preguntar! ¿Y tú, cómo estás?",
  "thanks": "¡Con mucho gusto! Me alegra poder ayudarte.",
  "bye": "¡Hasta pronto! Que tengas un día precioso.",
  "who": "Soy Sol, un estilista automático y no una persona. Te ayudo a elegir ropa, colores y joyas.",
  "help": "Puedo sugerirte ropa para cada ocasión, los colores que te favorecen y las joyas. Cuéntame, ¿para qué ocasión es?",
  "picks": "Estas piezas son preciosas para ti. Si me dices un color o un presupuesto, elegiré todavía mejor.",
  "near": "No tengo exactamente eso, pero esto es lo que más se parece.",
  "colours": "Para saber qué colores te favorecen, abre la página “Find your colours” de arriba. La foto es opcional y no la guardamos.",
  "delivery": "El envío normal tarda de 5 a 7 días y es gratis. El exprés tarda 2 días y cuesta ₹499. Es una tienda de demostración, así que no se envía nada de verdad.",
  "returns": "Puedes cancelar un pedido desde la página de tu cuenta. Es una tienda de demostración, así que no se cobra nada.",
  "pay": "Es una tienda de demostración, así que no se cobra ningún pago.",
  "size": "Las tallas están en la página de cada pieza. Si dudas entre dos tallas, elige la más grande. Los saris son de talla única.",
  "sad": "Siento mucho oír eso. Aquí estoy y te escucho. Si te apetece, cuéntame qué ha pasado, y habla también con alguien cercano.",
  "lost": "Perdona, no lo he entendido bien. ¿Para qué ocasión, en qué color o qué tipo de ropa buscas?",
  "chips": ["Ropa para una boda", "Un vestido de fiesta", "Un sari rojo", "Mis colores"]},
 "de": {
  "hello": "Hallo! Ich bin Sol, dein Stylist bei Bellevoix. Wie geht es dir? Womit kann ich dir heute helfen?",
  "how": "Mir geht es wunderbar, danke, dass du fragst! Und wie geht es dir?",
  "thanks": "Sehr gerne! Es freut mich, dass ich dir helfen kann.",
  "bye": "Bis bald! Ich wünsche dir einen wunderschönen Tag.",
  "who": "Ich bin Sol, ein automatischer Stylist und kein Mensch. Ich helfe dir bei Kleidern, Farben und Schmuck.",
  "help": "Ich kann dir Kleider für jeden Anlass, passende Farben und Schmuck vorschlagen. Erzähl mir, für welchen Anlass ist es?",
  "picks": "Diese Stücke sind wunderschön für dich. Nenn mir eine Farbe oder ein Budget, dann wähle ich noch besser aus.",
  "near": "Genau das habe ich nicht, aber das hier kommt dem am nächsten.",
  "colours": "Welche Farben dir stehen, erfährst du oben auf der Seite “Find your colours”. Das Foto ist freiwillig und wir speichern es nicht.",
  "delivery": "Die normale Lieferung dauert 5 bis 7 Tage und ist kostenlos. Express dauert 2 Tage und kostet ₹499. Das ist ein Demo-Shop, es wird also nichts wirklich verschickt.",
  "returns": "Du kannst eine Bestellung auf deiner Kontoseite stornieren. Das ist ein Demo-Shop, es wird also kein Geld verlangt.",
  "pay": "Das ist ein Demo-Shop, es wird also keine Zahlung verlangt.",
  "size": "Die Größen stehen auf der Seite jedes Stücks. Wenn du zwischen zwei Größen liegst, nimm die größere. Saris haben eine Einheitsgröße.",
  "sad": "Das tut mir sehr leid. Du bist nicht allein, ich höre dir zu. Erzähl mir gern, was passiert ist, und sprich auch mit jemandem, der dir nahesteht.",
  "lost": "Entschuldige, das habe ich nicht ganz verstanden. Für welchen Anlass, in welcher Farbe oder was für ein Kleid suchst du?",
  "chips": ["Kleider für eine Hochzeit", "Ein Kleid für die Party", "Ein roter Sari", "Meine Farben"]},
}
# "I love you" and "what did you eat?": friends get asked such things too.
for _code, (_love, _ate) in {
    "te": ("అయ్యో, ఎంత తీయని మాట! మీరంటే నాకూ చాలా ఇష్టం. ఈరోజు మీ రోజు ఎలా గడిచింది?", "నేను ఏఐని కదా, నా భోజనం కొంచెం సూర్యరశ్మి, బోలెడు నవ్వులు మాత్రమే! మరి మీరు ఏం తిన్నారు?"),
    "hi": ("अरे, कितनी प्यारी बात! आप मेरे लिए भी बहुत ख़ास हैं। आज का दिन कैसा रहा?", "मैं तो एआई हूँ, मेरा खाना बस थोड़ी धूप और ढेर सारी हँसी है! आपने आज क्या खाया?"),
    "mr": ("अरे वा, किती गोड! तुम्हीही माझ्यासाठी खूप खास आहात. आजचा दिवस कसा गेला?", "मी तर एआय आहे, माझं जेवण म्हणजे थोडं ऊन आणि भरपूर हसू! तुम्ही आज काय खाल्लं?"),
    "ta": ("அடடா, எவ்வளவு இனிமையான வார்த்தை! உங்களையும் எனக்கு மிகவும் பிடிக்கும். இன்று உங்கள் நாள் எப்படி இருந்தது?", "நான் ஒரு ஏஐ, என் சாப்பாடு கொஞ்சம் சூரிய ஒளியும் நிறைய சிரிப்பும்தான்! நீங்கள் இன்று என்ன சாப்பிட்டீர்கள்?"),
    "kn": ("ಅಯ್ಯೋ, ಎಷ್ಟು ಸಿಹಿಯಾದ ಮಾತು! ನೀವೂ ನನಗೆ ತುಂಬಾ ಇಷ್ಟ. ಇವತ್ತು ನಿಮ್ಮ ದಿನ ಹೇಗಿತ್ತು?", "ನಾನು ಎಐ ಅಲ್ಲವೇ, ನನ್ನ ಊಟ ಸ್ವಲ್ಪ ಬಿಸಿಲು ಮತ್ತು ತುಂಬಾ ನಗು! ನೀವು ಇವತ್ತು ಏನು ತಿಂದಿರಿ?"),
    "ml": ("അയ്യോ, എത്ര മധുരമുള്ള വാക്ക്! എനിക്കും നിങ്ങളെ ഒരുപാട് ഇഷ്ടമാണ്. ഇന്നത്തെ ദിവസം എങ്ങനെയുണ്ടായിരുന്നു?", "ഞാൻ ഒരു എഐ അല്ലേ, എന്റെ ഭക്ഷണം കുറച്ച് വെയിലും ഒരുപാട് ചിരിയുമാണ്! നിങ്ങൾ ഇന്ന് എന്താണ് കഴിച്ചത്?"),
    "bn": ("আহা, কী মিষ্টি কথা! আপনিও আমার খুব প্রিয়। আজ আপনার দিনটা কেমন কাটল?", "আমি তো এআই, আমার খাবার একটু রোদ আর অনেকটা হাসি! আপনি আজ কী খেলেন?"),
    "gu": ("અરે વાહ, કેટલી મીઠી વાત! તમે પણ મને ખૂબ વહાલા છો. આજનો દિવસ કેવો રહ્યો?", "હું તો એઆઈ છું, મારું ભોજન થોડો તડકો અને ઘણું બધું હાસ્ય! તમે આજે શું ખાધું?"),
    "pa": ("ਵਾਹ, ਕਿੰਨੀ ਮਿੱਠੀ ਗੱਲ! ਤੁਸੀਂ ਵੀ ਮੇਰੇ ਲਈ ਬਹੁਤ ਖ਼ਾਸ ਹੋ। ਅੱਜ ਦਾ ਦਿਨ ਕਿਵੇਂ ਰਿਹਾ?", "ਮੈਂ ਤਾਂ ਏਆਈ ਹਾਂ, ਮੇਰਾ ਖਾਣਾ ਥੋੜ੍ਹੀ ਧੁੱਪ ਤੇ ਬਹੁਤ ਸਾਰਾ ਹਾਸਾ ਹੈ! ਤੁਸੀਂ ਅੱਜ ਕੀ ਖਾਧਾ?"),
    "fr": ("Oh, que c'est gentil ! Moi aussi, je vous adore. Comment s'est passée votre journée ?", "Je suis une IA, alors je me nourris d'un peu de soleil et de beaucoup de rires ! Et vous, qu'avez-vous mangé aujourd'hui ?"),
    "es": ("¡Ay, qué bonito! Yo también te quiero mucho. ¿Qué tal te ha ido el día?", "Soy una IA, así que me alimento de un poco de sol y muchas risas. ¿Y tú, qué has comido hoy?"),
    "de": ("Oh, wie lieb von dir! Ich hab dich auch sehr gern. Wie war dein Tag heute?", "Ich bin eine KI, also lebe ich von etwas Sonne und ganz viel Lachen! Und du, was hast du heute gegessen?"),
}.items():
    SAY[_code] |= {"love": _love, "ate": _ate}
for _code, _wish in {
    "te": "మీకు క్రిస్మస్ శుభాకాంక్షలు! మీ రోజు వెలుగులతో, నవ్వులతో నిండిపోవాలి. ఈరోజు ఎలా జరుపుకుంటున్నారు?", "hi": "आपको भी क्रिसमस की बहुत-बहुत शुभकामनाएँ! आपका दिन रोशनी और हँसी से भरा रहे। आज कैसे मना रहे हैं?",
    "mr": "तुम्हालाही नाताळच्या खूप खूप शुभेच्छा! तुमचा दिवस प्रकाशाने आणि हास्याने भरून जावो. आज कसा साजरा करणार आहात?", "ta": "உங்களுக்கும் இனிய கிறிஸ்துமஸ் வாழ்த்துகள்! உங்கள் நாள் ஒளியும் சிரிப்பும் நிறைந்ததாக இருக்கட்டும். இன்று எப்படிக் கொண்டாடுகிறீர்கள்?",
    "kn": "ನಿಮಗೂ ಕ್ರಿಸ್ಮಸ್ ಶುಭಾಶಯಗಳು! ನಿಮ್ಮ ದಿನ ಬೆಳಕು ಮತ್ತು ನಗುವಿನಿಂದ ತುಂಬಿರಲಿ. ಇವತ್ತು ಹೇಗೆ ಆಚರಿಸುತ್ತಿದ್ದೀರಿ?", "ml": "നിങ്ങൾക്കും ക്രിസ്മസ് ആശംസകൾ! നിങ്ങളുടെ ദിവസം വെളിച്ചവും ചിരിയും നിറഞ്ഞതാകട്ടെ. ഇന്ന് എങ്ങനെയാണ് ആഘോഷിക്കുന്നത്?",
    "bn": "আপনাকেও শুভ বড়দিন! আপনার দিনটা আলো আর হাসিতে ভরে উঠুক। আজ কীভাবে উদযাপন করছেন?", "gu": "તમને પણ નાતાલની ખૂબ ખૂબ શુભેચ્છાઓ! તમારો દિવસ પ્રકાશ અને હાસ્યથી ભરેલો રહે. આજે કેવી રીતે ઉજવો છો?",
    "pa": "ਤੁਹਾਨੂੰ ਵੀ ਕ੍ਰਿਸਮਸ ਦੀਆਂ ਬਹੁਤ ਬਹੁਤ ਮੁਬਾਰਕਾਂ! ਤੁਹਾਡਾ ਦਿਨ ਰੌਸ਼ਨੀ ਅਤੇ ਹਾਸੇ ਨਾਲ ਭਰਿਆ ਰਹੇ। ਅੱਜ ਕਿਵੇਂ ਮਨਾ ਰਹੇ ਹੋ?", "fr": "Joyeux Noël à vous aussi ! Que votre journée soit pleine de lumière et de rires. Comment fêtez-vous Noël aujourd'hui ?",
    "es": "¡Feliz Navidad para ti también! Que tengas un día lleno de luz y de risas. ¿Cómo lo celebras hoy?", "de": "Dir auch frohe Weihnachten! Ich wünsche dir einen Tag voller Licht und Lachen. Wie feierst du heute?",
}.items():
    SAY[_code]["christmas"] = _wish
