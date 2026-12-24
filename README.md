# Bellevoix Couture

A luxury fashion store that brings Indian artistry into modern Western couture, with an AI stylist and a personal colour analysis.

It is a portfolio demonstration: no payment is taken and nothing is shipped.

![The Bellevoix film](app/static/img/film-last.jpg)

## What it does

- **A gallery you walk through:** the opening film plays on two doors; scrolling swings them open in 3D and leads down a hall of framed gowns, with a turning showcase of Hollywood glam pieces. People who prefer less motion get a still version.
- **Store:** 29 pieces, sizes, a guest bag that moves into your account, a three-step checkout, a confirmation email for each order, order history and cancellation.
- **Sol, the stylist:** understands the occasion, colour, budget and type of piece, and remembers them through the chat. With a Gemini key, an LLM holds the conversation and Gemini speech gives him a voice; without one, a built-in engine answers and the browser's voice reads the replies.
- **Find your colours:** reads undertone, depth and contrast from one face photo and suggests a palette from twelve colour seasons, with matching pieces.

## How the colour analysis works

1. OpenCV's YuNet neural network finds the face, eyes, nose and mouth.
2. Skin is sampled from the cheeks and forehead, leaving out shine and shadow. Contrast compares skin with eyebrows, so nothing outside the face is read.
3. The median colour is measured in CIELAB. Depth comes from the individual typology angle (ITA) and undertone from the hue angle.
4. Marking something white in the photo corrects warm, cool or dim light.

Sunglasses, side views, several faces and strongly tinted photos are refused, with advice on what to change. The result is styling guidance, not a scientific or medical assessment, and it carries a confidence level.

**Privacy:** the photo needs consent, is read in memory only, and is never saved, shared or sent to Gemini.

## How Sol stays truthful

Gemini receives the catalogue and may only recommend pieces by id. The server drops any piece that does not exist, is sold out, is over budget or is in a colour the person wants to avoid. Replies that quote a price are replaced by the built-in engine's answer.

Only text that Sol wrote can be turned into speech: each reply is signed by the server, so the voice service cannot be used for anything else.

## Built with

Python, FastAPI, SQLAlchemy, PostgreSQL, OpenCV, Gemini API, JavaScript, HTML and CSS.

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

`BREVO_API_KEY` and `MAIL_FROM` turn on order emails through [Brevo](https://www.brevo.com). `MAIL_FROM` must be a sender verified there.

## Tests

`python -m pytest` runs the tests. GitHub Actions runs them against both SQLite and PostgreSQL on every push to main.

## Credits

Some product photographs are from [Unsplash](https://unsplash.com). Fonts: Cinzel, Figtree and Playball (SIL Open Font License). Face detector: [YuNet](https://github.com/opencv/opencv_zoo) (MIT).

The earlier Java version is kept on the `old-java-version` branch.
