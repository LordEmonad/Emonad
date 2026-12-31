# Working on emonad.lol

[Emonad](../README.md) · [Changes](../CHANGELOG.md) · [Contributing](../CONTRIBUTING.md)

## Repository map

GitHub Pages serves the site from the root of `master`. The paths below are public URLs. Run a static server from the repository root so relative links and browser modules resolve correctly.

```sh
python -m http.server 8000 --bind 127.0.0.1
```

Open [localhost](http://127.0.0.1:8000/). Browsing a local copy can still load external services. The tests below intercept those requests.

| Area | Start here | What to check |
| --- | --- | --- |
| Homepage | [index.html](../index.html) and [emo.html](../emo.html) | Keep the two entry points identical. Older mission links still use the second route. The rooftop canvas uses the two seated sprites in [room](../room/). |
| Progress | [emo-profile.js](../emo-profile.js), [profile.html](../profile.html), [chart.html](../chart.html) | Check the account menu, public profile and XP leaderboard separately. |
| Daily games | [Emo Crush](../emo-crush/), [Flap Emonad](../flapemonad/), [Tarot](../tarot/) | A round or reading can mark its matching homepage card complete. Check the next visit as well. |
| Arcade and guides | [arcade.html](../arcade.html), [games](../games/) | Many game links lead to separate sites. Check the guide and the play URL. |
| Creator tools | [memes.html](../memes.html), [gifs.html](../gifs.html), [meme-maker.html](../meme-maker.html) | Open a template from the gallery, add a layer and undo it. Test animated exports separately. |
| Characters | [Pixel Pack](../game-assets/emonad-sprites/README.md), [VPL](../game-assets/emonad-sprites/LICENSE.txt) | Preserve the frame names and the manifest when editing a sprite sheet. |
| Discovery | [games](../games/), [reference](../reference/), [sitemap.xml](../sitemap.xml), [robots.txt](../robots.txt) | Keep canonical URLs, preview images and reachable links consistent. |
| Share cards | [og-worker](../og-worker/README.md) | The referral preview service runs separately from Pages. |

## Browser tests

Use Python 3.10 or newer and a virtual environment. The first two commands need network access to install the test dependencies.

```sh
python -m pip install -r tests/requirements.txt
python -m playwright install chromium webkit
python tests/test_site.py
```

The default browser is Chromium. Run WebKit with `BROWSER=webkit python tests/test_site.py` on macOS or Linux. In PowerShell, set `$env:BROWSER = "webkit"` before running the last command.

The [test suite](../tests/test_site.py) creates an isolated context per test and intercepts requests. It uses a fictional player and an in-memory score. No login, keys or production writes are needed.

- **Profile** checks the sign-in return path, a click on the moving character, a single XP event, a mobile reload through the alternate homepage and logout.
- **Daily games** exercises the three shared reward calls and their completion indicators. Play each game manually when changing its rules.
- **Homepage** checks both routes, the responsive layout, pointer movement and reduced motion.
- **Meme Maker** opens an existing template, adds text and checks the undo and redo controls.

The fixture does not exercise the live X sign-in provider or the hosted database. For an authorized live check, wait for the game scores to finish loading, record the XP total, earn one point, then verify the saved total after a reload and on the public profile. This changes the account’s real score.

## Before a release

1. Fetch the latest `origin/master` and review changes made from other machines.
2. Inspect `git diff --stat origin/master...HEAD`. Keep generated media, local captures and build output out of unrelated changes.
3. Test light and dark themes at phone and desktop widths. Check the keyboard, touch controls and reduced motion.
4. Run the browser tests. For content changes, check links and asset filename case.
5. After publication, check the Pages deployment for the intended commit and open the changed URLs on [emonad.lol](https://emonad.lol/).

Keep the previous commit handy. If a release breaks a public path, revert that specific change on the latest branch so later work stays intact.
