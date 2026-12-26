# PerfectCast

A fan-casting site for romantasy readers. Every new romantasy book is listed with its cover, blurb, tropes and spice level, and every character in it; fans make photo collages of the celebrities they'd cast in a film, swoon over (heart) and comment on each other's collages, and every character shows "the fans' pick". A calmer, prettier home for fan-casts than Reddit threads, with real photo management. Built on [Anvil](https://anvil.works).

- **App repo:** github.com/arkulinskis/perfectcast (branch `master`). Anvil pulls `master`.
- **Live:** https://perfectcast.arvifun.com

## What it does

**For everyone (no account needed):**
- **Landing** (`#landing`): the promise, a live "Fresh on the shelf" row, how it works, features, FAQ.
- **Books** (`#books`, the home page): the newest release featured, "Coming soon" countdowns, the most-swooned collages, and every
  book with search, spice filter (sweet / warm / scorching), trope chips and sort (newest / coming soon / most cast).
- **A book** (`#book/<key>`): cover, blurb, tropes, spice, release; **the cast as a theatre programme** (each character with the
  fans' mood, the most-named star and the runners-up), saved as one picture made of drawings and names only; want to read, how far
  you've read, open cast votes, shop links; latest collages; share; "a character is missing".
- **Mood casting** (`#mood`, `#mood/<characterKey>`, result `#look/<key>`): cast a coat, a weather, a light and a thing in the hand,
  on a small 3D stage (three.js) beside plain buttons; a drawn face, a palette, a moodboard and a voice in words. No photo needed.
  Moods have their own vote (last 90 days first), never mixed with an actor's. Visitors build first and sign up to publish.
- **Consensus cast**: the character page shows what most fans picture, drawn from real votes with their dates (`Moods.py`); with
  too few votes it says so. Nothing is filled in for the time before.
- **Cast votes** (`#eventnew/<bookKey>`, `#event/<key>`): one link, one book, one closing time (stored in UTC, shown in the
  reader's time zone). Options are drawn moods or names. No counts before you vote or it closes; then the same link is the result.
- **Voices** (`#voices/<characterKey>`): adults read a line of ours or their own, up to 15 seconds. A moderator hears it first.
  Never an imitation of a real person. The reader can delete it, and the sound is erased.
- **Spoiler shields**: a comment can name the chapter it gives away. The server leaves its words out for anyone who has not said they
  read that far; without a chapter they stay behind a tap. How far you've read is private (`Reading.py`).
- **Kindness rules** (`Kindness.py`): judging a real person's body, age or private life is stopped before posting, with the words
  marked and a way to rephrase or ask a moderator. Characters may be described freely.
- **Pictures, kindness and your rights** (`#rules`, `#rules/takedown`, `#rules/<token>`): plain rules, a takedown form for anyone, and a
  private page with its status.
- **A character** (`#character/<key>`): the fans' pick podium (top 3) and every vote as bars, all collages (most swooned / newest),
  quick hops to the book's other characters.
- **A collage** (`#cast/<key>`): big collage, each star's "why", swoon, **save as image** (1080×1350 PNG for socials), share,
  comments, report.
- **Stars** (`#stars`, `#stars/<slug>`): leaderboard of the most-cast celebrities (podium + list + search); a star's page with every
  role they were cast in (rank, % of collages) and fans' photos of them.
- **Swoon-off** (`#duel`, `#duel/<characterKey>`): two fan collages of one character side by side; tap the one that wins
  your heart and see both collages' swoon-off scores (wins / swoon-offs), then the next pair. Visitors can play (not counted,
  sign-up nudge after 3 picks); members' picks are saved (one per pair). Linked from Books, Landing and character pages.
- **Studio cast vs fans' pick**: when a film/series is announced, an admin types the studio's actor per character (Admin ->
  Books -> edit, optional https source); the character page compares it with the fans' pick ("The fans agree" / "Fans rank
  them #2" / "No fan has cast them"); book pages show "Studio cast: ..." on each character. Text only, no photos.
- **Trope & spice links**: every trope chip opens `#books/<trope>`; the shelf keeps trope and spice in the address
  (`#books/all/hot`), so a filtered list can be shared ("Share this list").
- **Fan pages** (`#fan/<id>`): a member's name, bio, numbers, favourite stars and collages (never their email).
- Sign-up with email and password or Google, a feedback form, and the Privacy & Terms page (footer link, `#legal`).

**For members:**
- **Collage editor** (`#castedit/<characterKey>`): up to 6 stars, each with a name (autocomplete), a photo and a "why"; make lead,
  move, remove; fans' favourites as quick picks; 4 layouts (leading star, gallery grid, polaroid wall, film strip) × 4 tones (rose,
  violet, crimson, midnight); caption; live preview. One collage per fan per character: saving again updates it, or "Cast again after chapter
  N" keeps the older version, marked, and only the newest counts. New uploads say whose picture it is (own, licensed with source).
- **Photos, kept small:** every picture is framed in a cropper (drag, zoom slider, pinch, wheel) and shrunk on the device before upload:
  portraits 600×750 (≤ 210 KB), covers 600×900 (≤ 300 KB), thumbnails 320×400 (≤ 44 KB), JPEG re-encoded (drops EXIF/location).
  The server rejects anything else (JPEG/PNG/WebP only, byte caps) and each member has **60 photos** max (admins: no limit).
- **Photo drawer** (`#photos`): quota meter, multi-upload, filters (all / in use / unused / covers), search, rename, "used in" links,
  delete one, or select many ("select all unused") and delete. Deleting a photo in use leaves the star's name with a monogram.
- **My casts** (`#mine`): numbers, "finish the cast" (characters still waiting in books you started), your collages, collages you
  swooned over, bio + link to your public page.
- **Swoons, comments, reports:** heart others' collages (not your own), comment (the collage owner can delete comments on it), report a
  collage or comment (reason + note).
- **Suggest a book** (`#suggest`): title, author, series, release date, spice, tropes, blurb, cover (cropped 2:3) and characters;
  waits for an admin. Suggest a missing character from a book page.

**For admins** (`#admin`; your admin email (App Secret `admin_emails`) becomes an admin on first sign-in):
- **Books:** add / edit (all fields, cover, the character list, status live / pending / turned down) / delete. Removing a character
  deletes its collages (the editor warns first).
- **Review:** suggested books (approve, edit first, turn down) and suggested characters (approve, turn down).
- **Reports:** open / all; nothing wrong, hide (the owner still sees it), delete; unhide a hidden collage.
- **Moderate:** one queue for takedowns, reports, stopped words and new recordings, one tap each, with a log; the switch for new
  photo uploads (as today / rights-safe only) and your own stop words.
- **Authors:** make an invitation link for one book; the author accepts it, you check who they are and give the "Author" mark by hand.
- **Shops:** links by country with `{q}` or `{title}` in the address. Off and invisible until you fill it in; a link that pays always
  carries "Ad, paid link". A library link works without any code. Nothing about clicks is stored.
- **Overview:** members, live books, collages, photos + storage, review queue, open reports.
- **Feedback inbox:** New / Read / Done, private notes.
- **Users:** search, make admin, disable an account.
- **Demo data:** 8 fictional books with drawn covers, 18 fictional stars with drawn portraits, 6 demo fans, ~90 collages, swoons,
  comments, a suggested book and character and a report; remove or reload it.

## Setting it up in Anvil (once)

1. In the Anvil editor: **Create app → Clone from GitHub**, and paste `https://github.com/arkulinskis/perfectcast`.
2. **Users** service: email + password and "Continue with Google", sign-up allowed (already set in `anvil.yaml`; check it).
3. Open the app in the editor. If it shows a **Schema Mismatch** alert, choose **"The schema of the source code is correct"** so Anvil creates the tables.
4. **Run** it and sign up with **your admin email** (App Secret `admin_emails`) straight away (that account becomes the admin).
5. **Publish** (Publish → public URL, or your own domain).

<!-- libraries:start -->
## Libraries and outside services

What this project uses besides its own code. Generated by `APP_MAKER/tools/libraries.py`; to change it, edit `APP_MAKER/libraries/catalog.py` and re-run the script.

| Name | How it gets in | Used here for |
|---|---|---|
| [YouTube embeds](https://developers.google.com/youtube/player_parameters) | Outside web service | Plays a YouTube video inside the page (the privacy-friendlier youtube-nocookie address). |
| [Google Fonts](https://fonts.google.com) | Loaded from a CDN | Cormorant Garamond, Manrope |

**Built into the browser:** Canvas 2D, localStorage, File downloads (Blob).

**Anvil platform:** Anvil, Anvil Data Tables, Anvil JS bridge (anvil.js), Anvil Secrets, Anvil Users, Anvil Email, Anvil Google service, Anvil HTTP, Anvil timezones (anvil.tz).

**Build and test tools (not shipped):** axe-core, Node.js, Headless Chrome (DevTools Protocol), PyYAML.

<!-- libraries:end -->

## Working on it

```
python tools/check.py                      # syntax, server tests, rules
python tools/testing/test_server.py        # only the server tests (mock tables)
anvil validate .                           # the Forms
python tools/assets.py                     # new ?v= hashes after changing theme/assets
```

`tools/ui/smoke.js` walks through every page in a real App Server; `tools/ui/seed.js` signs up a fresh member for screenshots.

## Project layout

```
client_code/    native Anvil Forms: Layouts/Shell, Pages, Items, Dialogs, Components (Stage = the 3D scene, Look = a drawn mood,
                Picker, Place), router.py, pc.py and state.py (shared helpers)
server_code/    common, Accounts, Admin, Shelf (reading), Casting (collages, comments, reports), Photos, Books, Moods, Looks (what a
                mood can hold), Reading (chapters, shelf, shields), Events, Voices, Rights, Authors, Shops, Kindness, Moderation, Demo*
theme/assets/   app.css, pcx.css (the newer pages), pcx.js (drawn moods, recorder, pictures), pcx-stage.js (three.js scene), nd kit
tools/          check.py, assets.py, ui/ (browser tests), testing/ (server tests)
```
