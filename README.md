# Bellevoix Couture

A luxury fashion store that brings Indian artistry into modern Western couture, with an AI stylist and a personal colour analysis.

It is a portfolio demonstration: no payment is taken and nothing is shipped.

![The animated Bellevoix opening](app/static/img/atelier.jpg)

## What it does

- **An animated opening, made in Blender:** a Bellevoix muse stands on a gold and aubergine stage while five outfits circle and change onto her, in a seamless 19-second loop, in a set of lotuses, pearl garlands, mirror balls and candlelight. It dissolves into the original Bellevoix film and three portraits. Below it, 14 complete looks, Western and Indian, turn on a dressing-room stage. People who prefer less motion get a still version.
- **Stardust 2000:** 39 original Y2K-inspired pieces, from bubble dresses and a star lehenga to heart sunglasses. Each was designed for this site and modelled with Python in Blender ([`training/y2k.py`](training/y2k.py), [`training/y2kcloth.py`](training/y2kcloth.py)); 12 of them turn as you scroll. No stock photos or brand designs are used for them.
- **A board of pins:** the shop is a staggered grid. Visitors can sort by price and filter by kind, price range, colour, occasion and size, and the page address remembers their choices. A heart keeps any piece on a wish list, beside the bag, saved in their own browser.
- **Studio photos:** 28 of the regular photographs also have a pastel studio backdrop ([`training/studio.py`](training/studio.py)). Only the background is changed, and the original photo is one tap away.
- **Store:** 80 pieces, sizes, a guest bag that moves into your account, a three-step checkout, a confirmation email for each order, order history and cancellation.
- **Sol, the stylist** (Sunshine, Outfits and Laughter): understands the occasion, colour, budget and type of piece, and remembers them through the chat. He is also a friend to talk to: he returns kind words and festive wishes, helps with a dress that misbehaves, and dresses people for their personality as well as the event. With a Gemini key, an LLM holds the conversation and Gemini's live voice speaks, sending the words along with the sound so the text keeps step; without one, a built-in engine answers and the browser's voice reads the replies.
- **Thirteen languages and voice messages:** Sol understands and answers in English, Telugu, Hindi, Marathi, Tamil, Kannada, Malayalam, Bengali, Gujarati, Punjabi, French, Spanish and German. Indian languages can be typed in their own scripts or in English letters. People can also record a message instead of typing.
- **Find your colours:** reads undertone, depth and contrast from one face photo and suggests a palette from twelve colour seasons, with matching pieces. A second or third photo in different light makes the answer steadier.
- **Your face, mapped:** shows where on the face each reading came from, an undertone picture when the light is even, and "Tap a mark", which reads a spot the person chooses, on their own device.
- **Try a colour:** picks a colour from the palette or a photo of a garment and explains how it works with the person's undertone, depth, strength and season.
- **Your Colour Premiere:** each result becomes a short film with its own title, in which cloth in the person's colours reflects onto their face, and a poster to keep. It is drawn in the browser, so the photo and the film are not sent anywhere for it.
- **The skin you're in:** kind, practical colour advice for under-eyes, pigmentation, acne and marks, rosiness, freckles and vitiligo, with shades that celebrate and shades for a quieter day. People choose the topic; the site doesn't look for marks.

## How the colour analysis works

1. OpenCV's YuNet neural network finds the face, eyes, nose and mouth.
2. Skin is sampled from the cheeks and forehead, leaving out shine and shadow. Contrast compares skin with eyebrows, so nothing outside the face is read.
3. The median colour is measured in CIELAB. Depth comes from the individual typology angle (ITA) and undertone from the hue angle.
4. A small trained model estimates the colour of the light from the face alone and reduces it, so the photo is read as if in white studio light.
5. Marking something white in the photo corrects warm, cool or dim light.

Sunglasses, side views, several faces and strongly tinted photos are refused, with advice on what to change. The result is styling guidance, not a scientific or medical assessment, and it carries a confidence level.

**Privacy:** the photo needs consent, is read in memory only, and is never saved, shared or sent to Gemini.

The colour result is a full guide: named colours with a note on how each sits beside the person's own skin, neutrals, evening shades, make-up, jewellery, fabrics, combinations and swaps. The reading is repeated for 45 small changes in light to show how firmly it holds. A photo is optional: Sol can make a first guess from five questions.

## How Sol stays truthful

Gemini receives the catalogue and may only recommend pieces by id. The server drops any piece that does not exist, is sold out, is over budget or is in a colour the person wants to avoid. Replies that quote a price are replaced by the built-in engine's answer.

Only text that Sol wrote can be turned into speech: each reply is signed by the server, so the voice service cannot be used for anything else.

## Built with

Python, FastAPI, SQLAlchemy, PostgreSQL, OpenCV, Gemini API, JavaScript, HTML and CSS. The opening film was modelled, animated and rendered with a Python script in Blender 5.2 ([`training/film.py`](training/film.py), [`training/backdrop.py`](training/backdrop.py)).

Passwords are salted and hashed with scrypt. Orders are saved in one transaction with an atomic stock check, so the last piece cannot be sold twice.

## Run it

```
pip install -r requirements-dev.txt
uvicorn app.main:app --reload
```

Open http://localhost:8000. A local SQLite file is used unless `DATABASE_URL` is set.

| Variable | Use |
|---|---|
| `DATABASE_URL` | PostgreSQL connection |
| `GEMINI_API_KEY` | Turns on the LLM conversation (optional) |
| `GEMINI_MODEL`, `GEMINI_VOICE_MODEL`, `GEMINI_VOICE` | Change the chat model, speech model or voice (optional) |

`ADMIN_PASSWORD` (12 characters or more) opens the owner's portal at `/admin`: sales charts, inventory, photos, prices and orders. Without it the portal stays closed. On Render a first password is made up for you.

`/settings`, also linked at the foot of the shop, opens the same portal on its **Settings** tab: five colour themes, the opening words, the contact email, and the owner's own password, which replaces `ADMIN_PASSWORD` and is kept salted and hashed.

`/admin?tour`, also linked at the foot of the shop, is a view-only tour of the portal for visitors. It needs no password, uses made-up orders and customers, and cannot save anything ([`app/tour.py`](app/tour.py)).

`GOOGLE_CLIENT_ID` and `GOOGLE_CLIENT_SECRET` turn on "Continue with Google". In Google Cloud, create an OAuth client of type Web application and add `https://<your site>/api/google/callback` as an authorised redirect URI.

`BREVO_API_KEY` and `MAIL_FROM` turn on order emails through [Brevo](https://www.brevo.com). `MAIL_FROM` must be a sender verified there.

## Tests

`python -m pytest` runs the 391 unit and API tests. `python -m pytest e2e` runs 21 browser tests with Selenium WebDriver, including a checkout written as BDD scenarios. GitHub Actions runs all of them on every push to main, on both SQLite and PostgreSQL. The cases are listed in [TEST_PLAN.md](TEST_PLAN.md).

## Credits

Some product photographs are from [Unsplash](https://unsplash.com), used under its free licence: [Ivory Satin](https://unsplash.com/photos/woman-in-a-white-backless-dress-with-shadow-vpgzpDqueII), [Gilded Bloom](https://unsplash.com/photos/lxQrtZ8JbnE), [Emerald Column](https://unsplash.com/photos/RNWY_j_LT5I), [Nocturne Slit](https://unsplash.com/photos/77iyep3uIjg), [Millennium Silver](https://unsplash.com/photos/u5npoZnUbjk), [Burgundy Starlight](https://unsplash.com/photos/iHHzjXiQapY), [Mulberry Anarkali](https://unsplash.com/photos/UybW3XFh1mQ), [Sindoor Anarkali](https://unsplash.com/photos/3COcPHw3i9E), [Coral Saree](https://unsplash.com/photos/blEZQCHeLh4), [Peacock Saree](https://unsplash.com/photos/LzuokPBloGc), [Crimson Lehenga](https://unsplash.com/photos/5gVAj1k-FBA), [Marigold Set](https://unsplash.com/photos/dz0Q0FS_oTQ). The backgrounds of three were replaced. Fonts: Cinzel, Figtree and Playball (SIL Open Font License). Face detector: [YuNet](https://github.com/opencv/opencv_zoo) (MIT).

Two small models were trained for this project, and their training code is in `training/`:

- **Sol's subject model** (`app/models/sol.npz`): word vectors from [potion-base-8M](https://huggingface.co/minishlab/potion-base-8M) (MIT), trained on [CLINC150](https://github.com/clinc/oos-eval) (CC BY 3.0), [Bitext customer support](https://huggingface.co/datasets/bitext/Bitext-customer-support-llm-chatbot-training-dataset) (CDLA-Sharing 1.0) and phrases written for the shop.
- **Studio light model** (`app/models/light.npz`): trained on faces from [FairFace](https://github.com/joojs/fairface) (Karkkainen and Joo, 2021, CC BY 4.0) under simulated lamps. No faces are stored in this repository.

The earlier Java version is kept on the `old-java-version` branch.
