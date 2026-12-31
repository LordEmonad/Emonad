"""Exercise the public site in a clean browser with all requests intercepted."""

import os
import re
import unittest
from pathlib import Path
from urllib.parse import unquote, urlsplit

from playwright.sync_api import expect, sync_playwright


ROOT = Path(__file__).resolve().parents[1]
ORIGIN = "https://preview.test"
GAMES = {"emocrush": "emo-crush/", "flap": "flapemonad/", "tarot": "tarot/"}
# The real UI mounts against an in-memory identity. No cookies or credentials.
LOGIN = """
const player = {
  id: 'fixture', username: 'player', fullName: 'Test Player', imageUrl: '/emo-logo.png',
  publicMetadata: {x_user_id: '10001', x_handle: 'player'},
  externalAccounts: [{provider: 'oauth_x', providerUserId: '10001',
                      username: 'player', imageUrl: '/emo-logo.png'}]
};
window.Clerk = {
  user: sessionStorage.getItem('signedIn') ? player : null,
  load: async () => {},
  addListener(fn) { this.changed = fn },
  openSignIn(options) {
    window.returnPath = options.afterSignInUrl;
    sessionStorage.setItem('signedIn', 'yes');
    this.user = player;
    return this.changed();
  },
  signOut() {
    sessionStorage.removeItem('signedIn');
    this.user = null;
    return this.changed();
  }
};
"""


class Site(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.runtime = sync_playwright().start()
        cls.addClassCleanup(cls.runtime.stop)
        engine = getattr(cls.runtime, os.environ.get("BROWSER", "chromium"))
        cls.browser = engine.launch()
        cls.addClassCleanup(cls.browser.close)

    def setUp(self):
        self.stats = dict(total_xp=81, today_emonads=0, today_blocks=0, today_flap=0,
                          today_emocrush=0, today_tarot=0, emocrush_best_level=4,
                          emocrush_best_score=2000, flap_high_score=10, tarot_readings=1)
        self.events = []
        self.errors = []
        self.context = self.browser.new_context(service_workers="block")
        self.addCleanup(self.context.close)
        self.context.route("**/*", self.respond)
        self.context.add_init_script(LOGIN)
        self.page = self.context.new_page()
        self.page.set_default_timeout(10000)
        self.page.on("pageerror", lambda error: self.errors.append(str(error)))

    def tearDown(self):
        self.assertEqual(self.errors, [])

    def respond(self, route):
        req = route.request
        url = urlsplit(req.url)
        headers = {"Access-Control-Allow-Origin": ORIGIN, "Access-Control-Allow-Headers": "*",
                   "Access-Control-Allow-Methods": "GET, HEAD, POST, OPTIONS, PATCH"}
        if req.method == "OPTIONS":
            return route.fulfill(status=204, headers=headers)
        if url.netloc == "preview.test":
            if url.path == "/xp-snapshot.json":
                return route.fulfill(json={"profiles": []})
            name = unquote(url.path).lstrip("/")
            if url.path.endswith("/"):
                name += "index.html"
            path = (ROOT / name).resolve()
            if not path.is_relative_to(ROOT) or not path.is_file():
                return route.fulfill(status=404)
            if path.suffix in {".js", ".mjs"}:
                return route.fulfill(path=path, content_type="application/javascript")
            return route.fulfill(path=path)
        if "/rest/v1/" in url.path:
            result = []
            if url.path.endswith("/rpc/get_user_stats"):
                result = [self.stats.copy()]
            elif req.method == "POST" and url.path.endswith("/xp_events"):
                for row in req.post_data_json:
                    self.events.append((row["source"], row["amount"]))
                    self.stats["total_xp"] += row["amount"]
                    self.stats["fixture_revision"] = len(self.events)
                    if row["source"] == "click_emonad":
                        self.stats["today_emonads"] += 1
                    elif row["source"].endswith("_daily"):
                        self.stats["today_" + row["source"][:-6]] += 1
            return route.fulfill(json=result, headers=headers)
        if url.netloc == "api.dexscreener.com":
            pair = {"priceUsd": "0.0004", "priceChange": {"h24": 1}, "volume": {"h24": 20},
                    "liquidity": {"usd": 1000}, "fdv": 400, "marketCap": 400}
            return route.fulfill(json={"pair": pair, "pairs": [pair]}, headers=headers)
        if req.resource_type == "image":
            return route.fulfill(path=ROOT / "emo-logo.png", headers=headers)
        return route.fulfill(body="", content_type="application/javascript", headers=headers)

    def login(self):
        self.page.goto(ORIGIN + "/?preview=1")
        self.page.get_by_role("button", name="Log in with X").click()
        expect(self.page.locator(".emo-auth-xp")).to_have_text("81 XP")
        self.assertEqual(self.page.evaluate("window.returnPath"), "/?preview=1")

    def test_account_round_trip(self):
        self.login()
        page = self.page
        expect(page.locator(".game-sub")).to_have_text(
            ["Lv 4 · best 2,000", "High score 10", "1 reading pulled"])
        # Freeze the actual flyer in the open area to the left of the hero.
        page.wait_for_function("""() => {
            const flight = document.querySelector('.flying-emonad').getAnimations()
              .find(a => a.animationName === 'emonadFlyAcross');
            if (!flight) return false;
            flight.pause();
            flight.currentTime = 1800;
            return true;
        }""")
        bird = page.locator("#flyingEmonadImg").bounding_box()
        with page.expect_response(lambda r: r.request.method == "POST"
                                  and urlsplit(r.url).path.endswith("/xp_events")):
            page.mouse.click(bird["x"] + bird["width"]/2, bird["y"] + bird["height"]/2)
            expect(page.locator(".emo-auth-xp")).to_have_text("82 XP")
        # Allow the read after the buffered write to finish before navigating.
        page.wait_for_function("() => window.EmoProfile.serverStats()?.fixture_revision === 1")
        page.set_viewport_size({"width": 390, "height": 844})
        page.goto(ORIGIN + "/emo.html")
        expect(page.locator(".emo-auth-xp")).to_have_text("82 XP")
        page.locator(".emo-auth-widget").click()
        expect(page.locator(".emo-modal")).to_contain_text("1 / 10 today")
        expect(page.locator(".emo-modal")).to_contain_text("22 / 60 XP")
        page.get_by_role("button", name="Log out").click()
        expect(page.get_by_role("button", name="Log in with X")).to_be_visible()
        self.assertEqual(self.events, [("click_emonad", 1)])

    def test_daily_games(self):
        self.login()
        for game, path in GAMES.items():
            card = self.page.locator(f'.game-card[data-game="{game}"]')
            expect(card).to_have_attribute("href", path)
            self.assertTrue((ROOT / path / "index.html").is_file())
            # Exercise the shared game interface without playing a real account.
            claim = "game => window.EmoProfile.claimDaily(game)"
            with self.page.expect_response(lambda r: r.request.method == "POST"
                                           and urlsplit(r.url).path.endswith("/rpc/get_user_stats")):
                self.assertTrue(self.page.evaluate(claim, game))
            self.page.wait_for_function("n => window.EmoProfile.serverStats()?.fixture_revision === n",
                                        arg=len(self.events))
            self.assertFalse(self.page.evaluate(claim, game))
            expect(card.locator(".game-xp")).to_have_class(re.compile(r"\bdone\b"))
        self.assertEqual(self.events, [(game + "_daily", 5) for game in GAMES])
        self.page.reload()
        expect(self.page.locator(".emo-auth-xp")).to_have_text("96 XP")
        expect(self.page.locator(".game-xp.done")).to_have_count(3)

    def test_homepages(self):
        self.assertEqual((ROOT / "index.html").read_bytes(), (ROOT / "emo.html").read_bytes())
        for width, mode in [(1280, "no-preference"), (390, "no-preference"), (1024, "reduce")]:
            page = self.page
            page.set_viewport_size({"width": width, "height": 820})
            page.emulate_media(reduced_motion=mode)
            page.goto(ORIGIN + "/")
            expect(page.locator("#nightBoard")).to_be_visible()
            expect(page.locator("#particleGrid")).to_have_count(1)
            expect(page.locator(".dock-cta")).to_have_css("border-top-width", "0px")
            self.assertNotIn("26px", page.locator("body").evaluate("b=>getComputedStyle(b).backgroundSize"))
            self.assertTrue(page.evaluate("document.documentElement.scrollWidth <= innerWidth"))
            if mode == "reduce" or width < 768:
                self.assertEqual(page.locator("#particleGrid").evaluate("c=>c.width"), 300)
            else:
                page.wait_for_function("""() => document.querySelector('#particleGrid')
                    .getContext('2d').getImageData(25,25,1,1).data[3] > 0""")
                page.mouse.move(50, 65)
                page.wait_for_function("""() => document.querySelector('#particleGrid')
                    .getContext('2d').getImageData(25,25,1,1).data[3] === 0""")
        self.assertEqual(self.events, [])

    def test_meme_maker(self):
        page = self.page
        page.goto(ORIGIN + "/meme-maker.html")
        page.get_by_role("link", name="Edit Bag", exact=True).click()
        expect(page.locator("#stageWrap")).to_be_visible()
        page.locator("#addTextBtn").click()
        page.locator("#undoBtn").click()
        expect(page.locator("#redoBtn")).to_be_enabled()
        expect(page.locator("#undoBtn")).to_be_disabled()


if __name__ == "__main__":
    unittest.main(verbosity=2)
