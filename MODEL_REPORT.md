# Bellevoix: accuracy and model report

Measured on 24 and 25 December 2026, on a local copy, before the first public release of this version.

## Summary

| Part | Measure | Result |
|---|---|---|
| Sol, subject model | Unseen messages from public datasets understood | 96.6% of 5,940 |
| Sol, with Gemini | New messages answered fittingly the first time, in English and the first ten languages | 36 of 41 (88%) on the latest set; 126 of 150 (84%) over three sets |
| Sol, without Gemini | The built-in answers used when Gemini is off or busy | 180 of 218 (83%) |
| Sol, recommendations | Suggested pieces that fit the occasion and the budget | 129 of 129 (measured before the subject model was added) |
| Sol, first ten languages | Practice sentences answered in the right language and subject | 45 of 45 (written by the developer's AI assistant, not by native speakers) |
| Colour analysis, any background | Same season when the background changes | 378 of 378 |
| Colour analysis, mild light | Same season: one photo; with quick answers; with two photos and answers | 90%; 94%; 97% |
| Colour analysis, strong lamps | Same season: one photo; two photos; three photos | 77%; 87%; 95% |
| Tap a mark | Added marks of a known kind named correctly, on plain skin; at every place tried | 92% (191 of 207); 78% (294 of 378) |
| Whole site | Automated tests passed | 391 of 391, and 21 of 21 in a real browser |

**95% is reached** for the season only with a second photo in ordinary light, or three photos under strong lamps. It is **not reached** for
Sol's free conversation, with or without Gemini.

**Not known: how often the season is right.** These figures show how steady the colour analysis is, not whether it is
correct. Correctness needs photos already labelled by a trained colour analyst.

For comparison, published models trained on the main expert-labelled set, Deep Armocromia, agree with the experts on the
right one of **four** seasons 55% to 64% of the time (912 test photos). This site chooses between twelve seasons, so a
claim of 98% correct seasons would not be believable.

## The models

| Model | What it does | Trained here? |
|---|---|---|
| YuNet (OpenCV, 2023) | Finds the face, eyes, nose and mouth in a photo | No, a ready-made neural network |
| Studio light (`app/light.py`) | Estimates the colour of the light from the face and reduces it | Yes, a small neural network trained on 5,300 faces from FairFace |
| Subject model (`app/mind.py`) | Recognises which of 85 subjects a message is about | Yes, trained on 24,436 messages, using ready-made word vectors (potion-base-8M) |
| Season rules (`app/colour.py`) | Turns skin and eyebrow colour into one of twelve seasons | No, written rules |
| Colour guide (`app/guide.py`) | Explains why each colour helps or works against a person | No, written rules |
| Sol's engine (`app/stylist.py`) | Reads the occasion, colour, budget and piece, then ranks the catalogue | No, written rules |
| Meaning matcher (`app/intents.py`) | Matches unusual wording to the closest known question (TF-IDF and cosine similarity) | Built from the example phrases written for this project |
| Gemini (optional) | Freer conversation and Sol's voice | No, Google's service |

The training code is in `training/`. The datasets are credited in the README and are not stored in this repository.

## 1. Sol

**The subject model** was tested on 5,940 messages it had never seen, from CLINC150 and Bitext: 96.6% were understood.
Of 1,000 deliberately unrelated questions, about 63% got an honest "I don't know" or a suitable general reply; the
model mistook the rest for a subject it knows.

**The whole conversation** is harder, because the reply itself must fit. Each set below was new when it was first
scored. Sol was then improved with it, so only the first try is a fair score.

| Set | Engine | First try (fair score) | After fixes |
|---|---|---|---|
| A, B, C: 256 messages | Written rules | 201 (78%) | 253 (99%) |
| D: 104 messages, many off-topic | Trained model | about 83 (80%); the old engine managed about 40% | not scored again |
| E: 88 messages | Trained model, improved with D | 75 (85%) | not scored again |
| F: 84 messages | With lasting moods, skin and small-talk answers | 71 (85%) | misses fixed |
| G: 75 messages, harder on purpose | Improved with F | 56 (75%) | misses fixed |
| H: 59 messages | Improved with G | 53 (90%) | misses fixed |

All sets were written and marked by the developer's AI assistant, not by real visitors.

**With Gemini** (gemini-3.5-flash-lite, with gemini-3.1-flash-lite as a backup, both on the free service). Each set was new when scored,
read strictly by the developer's AI assistant, and then used to improve Sol.

| Set | Fitting replies | Main problems, since fixed |
|---|---|---|
| 1: 59 messages | 48 (81%) | 12 refused by the free limit; a price question; undertone questions that never reached Gemini |
| 2: 50 messages | 42 (84%) | An invented return policy; yellow offered to someone who avoids it |
| 3: 41 messages | 36 (88%) | Two answered by the built-in engine while Google was busy; a refusal to suggest lipstick |

In the latest check, six live replies took 1.5 to 7.2 seconds. A second model now steps in when the first is slow; the wait before that was then cut from 3 seconds to 2, which has not been timed again. Larger Gemini models were tried, but on the free service they were busy or took over 13 seconds.
When many people chat at once, the free limit is reached and the built-in answers take over.

**Sol as a friend.** 22 new messages were tried with Gemini after his personality was widened: festive wishes, "I love you", "what did you eat?",
nonsense, dresses that are too tight, too deep, plain or stained, and what suits a shy or a bold person. Gemini answered all 22, in 1.2 to 3.6 seconds,
and the developer's AI assistant judged 21 of them fitting. One reply to gibberish was off topic. The scores above were measured before this change.

**Why some languages were silent.** Google's speech models allow 10 free replies a day each. After that, Chrome had no voice for most languages. Sol now
uses Google's live voice, which has no such small daily limit that we have seen and sends the words together with the sound.

**When Sol starts speaking.** The greeting starts 0.17 seconds after the first tap in a brand-new browser. For replies written by Gemini, the first
sound came 1.8 to 5.6 seconds after sending the message, most of it spent writing the reply; the voice itself needs about 1 second.

**Words in step with the voice.** Measured in whole conversations, not only the greeting. In Chrome, with Sol's own voice, the middle word appeared 0.01 to
0.11 seconds after its moment in the sound, and 95% within 0.3 seconds, over 7 replies in English, Telugu, Marathi, French and Gujarati. In one French reply
the connection paused once and the words waited with it. In Edge, whose voices report each word, the middle word was 0.02 to 0.08 seconds behind over 4 replies in English,
Kannada, German and Spanish. The word times were also compared with the pauses in 12 recorded greetings: sentence ends were usually within 0.1 seconds.

**Voice.** Gemini's real voice read a sentence aloud in 7 seconds. Gemini then wrote that recording down correctly, except for the name Sol
("Saul"). This is one generated sentence, not a test with real people.

**Kindness.** A low mood is remembered for the next messages, so Sol keeps listening and never offers clothes to someone who is
hurting. Tests check this, and that no skin advice contains words such as flaw, fix or hide.

**Languages.** Without Gemini, Sol answers common shop subjects in all thirteen languages from sentences written for this
project. Native speakers have not checked them. Colour analysis and the website's pages stay in English.

For recommendations, 17 occasions were tried at three budgets: ₹30,000, ₹60,000 and ₹1,00,000. All 129 suggested pieces
were within budget and listed for that occasion.

## 2. Colour analysis

### How it works

1. YuNet finds the face. Photos with no face, several faces, a turned face or sunglasses are refused with advice.
2. The face is cut out as an oval and the background, hair and clothes are replaced with white.
3. The studio light model estimates the colour of the light from the inside of the face and removes part of it.
4. Skin is read at up to seven places on the cheeks and forehead. Shine and shadow are ignored.
5. The face is read four times: at a standard size, a little smaller, and mirrored at both sizes. The middle value is used.
6. Optional answers about skin depth, jewellery, veins and fabric are blended with the measurement.
7. Up to two more photos of the same person can be added. The middle values of all photos are used, so one lamp can't decide.
8. Depth, undertone and contrast choose a season. The choice is repeated for 45 small changes in light, and the season
   that wins most often is the answer.

### Reading faces

- 9 of 11 portraits were read. The other two were refused: one for a turned face, one for uneven light or something covering the face.
- 8 of 8 pictures without a face were refused.
- Confidence shown for a photo with no answers: Medium for 4 people, Low for 5.
- Skin depth in the nine: 4 Fair, 2 Light, 1 Medium, 1 Rich, 1 Deep. **Deeper skin is under-represented**, so results there are less certain.
- A reading takes about 0.3 seconds on the development laptop.

### Does the answer stay the same?

**Background.** Nine portraits were placed on 14 backgrounds: plain colours, stripes, noise and blurred scenes. The season
never changed (126 of 126, run three times, and once more on the final rules).

**Light.** Each portrait was read under 10 mild lights (30% darker to 25% brighter, up to 12% warmer or cooler) and 10 strong
lamps (20% to 30% warmer or cooler). For two and three photos, every combination was tried. A refused photo counts as a miss.
These lights were drawn after the last change, so nothing was adjusted to them.

| | One photo | Two photos | Three photos |
|---|---|---|---|
| Mild light, photo only | 81 of 90 (90%) | 387 of 405 (96%) | 1,027 of 1,080 (95%) |
| Mild light, with quick answers | 85 of 90 (94%) | 394 of 405 (97%) | 1,054 of 1,080 (98%) |
| Strong lamps, photo only | 69 of 90 (77%) | 353 of 405 (87%) | 1,028 of 1,080 (95%) |
| Strong lamps, with quick answers | 67 of 90 (74%) | 354 of 405 (87%) | 991 of 1,080 (92%) |
| Mild light, skin answer one step wrong | 83 of 90 (92%) | 378 of 405 (93%) | |

Two earlier random sets, used while deciding, scored between 82% and 94% with one photo and 81% and 99% with two, so expect the
figure to move by several points from one set of lights to the next.

**What changed.** Two rules were at fault. Answers about skin depth sat exactly on a border between seasons and outweighed the
photo, so an answer one step wrong kept the season only about half the time. Fair, golden skin with medium contrast was also sent to
Warm Autumn, a season for deeper colouring. Both are fixed and covered by tests.

The studio light model matters most under strong lamps: on 1,061 unseen FairFace faces, the typical error in skin colour fell
from 0.219 to 0.176. In plain daylight it rose slightly, from 0.046 to 0.057.

The simulated answers were taken from each person's own first reading, and the lights were made on the computer from the same nine
portraits. Real people will be less tidy, so expect lower figures. Three shop photos with small faces and studio light were
far less steady: 10 of 30 in an earlier version.

### Reading marks on the skin: tried and rejected

A detector for pigmentation, spots and redness was built and dropped. It could not tell a beard, a smile line or a shadow from
pigmentation, so it would have told people things about their skin that were not true. Visitors choose a topic themselves instead.
Only the under-eye tone is read from the photo, compared with the person's own cheek, and left out when a shadow could explain it.

An earlier version of this report read one portrait in the wrong colours, because the test ignored its colour profile. The
website was not affected. These figures use corrected colours, so they can't be compared directly with the earlier ones.

### Your face, mapped

**Tap a mark.** Marks of a known kind were added to nine portraits by computer. On plain skin 191 of 207 (92%) were named correctly; at every place
tried, including beside features and shadows, 294 of 378 (78%). It has not been tested on photos of real pigmentation, and it is not a medical reading.

**Undertone picture.** It is shown only when the light on the face is even, which was 4 of the 9 portraits.

**Try a colour.** Every colour in a season's own palette is rated well for that season (720 of 720), and its difficult colours are never given the top rating
(432 of 432). This checks that the page agrees with itself, not with a trained analyst.

### Tried and rejected

Using the whites of the eyes to correct the light would have raised the steadiness score. In many photos the two eyes
disagreed by more than the change in light being corrected, so it would have made answers steadier but less true.

## 3. The website

| Check | Result |
|---|---|
| Browser tests with Selenium | 21 passed: 4 smoke, 9 functional, 8 regression |
| Automated tests | 391 passed: 16 for the owner's settings, 6 for the view-only admin tour, 209 for Sol, style and colour, 68 for languages and voice messages, 29 for the newest features, 27 for the shop, 26 for the admin portal, 10 for Google sign-in |
| Full purchase in a browser | Worked on desktop and phone, with the correct total |
| Pages and pictures | 145 of 145 loaded |
| New dress added in the admin portal | Appeared first in the shop straight away |
| Admin data without signing in | Refused |
| Photo analysis without consent | Refused |
| Visitor photos stored after an analysis | 0 |
| Google sign-in | Tested against a pretend Google only, not a real account |
| Voice messages | Recorded and sent correctly with a pretend microphone. Real speech has not been tested |
| Dressing room | 60 frames a second |
| Whole home page, brand-new browser | Desktop: 56 frames a second, longest pause 0.04 s. Phone size: 54 to 55 frames a second, longest pause 0.14 s |
| Opening film | 19 seconds, loops without a jump. 6.6 MB on desktop, 5.1 MB on phones |
| Your Colour Premiere | 58 to 60 frames a second. One pause of 0.17 s the first time a brand-new browser plays it, none after that. The poster and film saved correctly |
| Memory used by the server | About 170 MB |

The earlier 3D gallery ran at about 1 frame a second in a brand-new browser, so it was replaced. The new page prepares its
pictures behind a short title card: about 3.5 seconds on a first visit to a slow laptop, 1.5 seconds otherwise. The phone
figures come from a phone-sized window on the same laptop, not from a real phone.

## Limits

- Season advice is styling guidance, not a scientific or medical result.
- The test set is small: nine readable portraits and about 820 messages.
- Google sign-in with a real account, voice messages from real people, order emails and the live site are not tested yet.
- Orders are a demonstration. No payment is taken and nothing is shipped.

## What would improve it most

1. Collect 50 to 100 consented photos, across all skin depths, each labelled by a trained colour analyst.
2. Test Sol with messages from real people.
