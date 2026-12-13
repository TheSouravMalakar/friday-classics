"""Checks that the updater reads real Mirchi Bangla titles correctly. Run: python3 -m unittest discover tests"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import update  # noqa: E402

# Real titles from the channel -> (story, writer, category)
CASES = [
    ("Friday Classics | Canvasser Krishnalal | Bibhutibhushan Bandyopadhyay | Mirchi Bangla",
     ("Canvasser Krishnalal", "Bibhutibhushan Bandyopadhyay", "Bengali Classic")),
    ("Crime and Punishment | Fyodor Dostoevsky | World Classics | Friday Classics | Mirchi Bangla",
     ("Crime and Punishment", "Fyodor Dostoevsky", "World Classic")),
    ("Friday Classics | Kalachander Dokan | কালাচাঁদের দোকান | Shirshendu Mukhopadhyay | Mirchi Bangla",
     ("Kalachander Dokan", "Shirshendu Mukhopadhyay", "Bengali Classic")),
    ("Atithi | সত্যজিৎ রায় | Friday Classics | Mirchi Bangla Audio Story",
     ("Atithi", "Satyajit Ray", "Bengali Classic")),
    ("Meghamallar | বিভূতিভূষণ বন্দ্যোপাধ্যায় | Friday Classics | Mirchi Bangla Audio Story",
     ("Meghamallar", "Bibhutibhushan Bandyopadhyay", "Bengali Classic")),
    ("Friday Classics | স্বয়ম্বরা | Swayambara | Parashuram | Mirchi Bangla Comedy Story",
     ("Swayambara", "Parashuram (Rajshekhar Basu)", "Bengali Classic")),
    ("Kashinather Janmantar | Parashuram (Rajeshekhar Basu) | Friday Classics | Mirchi Bangla Audio Story",
     ("Kashinather Janmantar", "Parashuram (Rajshekhar Basu)", "Bengali Classic")),
    ("Mother (মাদার) | Maxim Gorky | World Classics | Mirchi Bangla Friday Classics Audio Story",
     ("Mother", "Maxim Gorky", "World Classic")),
    ("The Ransom of Red Chief | O. Henry Classic Comedy | World Classics | Mirchi Bangla Friday Classics",
     ("The Ransom of Red Chief", "O. Henry", "World Classic")),
    ("Ghosts | Henrik Ibsen’s Classic Tragedy | Bengali Audio Drama | Mirchi Friday Classics",
     ("Ghosts", "Henrik Ibsen", "World Classic")),
    ("Othello | William Shakespeare’s Tragedy | World Classics | Mirchi Bangla Friday Classics Audio Story",
     ("Othello", "William Shakespeare", "World Classic")),
    ("Ekti Football Match | টেনিদা | নারায়ণ গঙ্গোপাধ্যায়  | Friday Classics | Mirchi Bangla Audio Story",
     ("Ekti Football Match", "Narayan Gangopadhyay", "Bengali Classic")),
    ("Sukumar Ray | সুকুমার রায় | 5-ti Mojar Chhoto Golpo |  Friday Classics | Mirchi Bangla Comedy Story",
     ("5-ti Mojar Chhoto Golpo", "Sukumar Ray", "Bengali Classic")),
    ("Tarapada Roy-er Duti Golpo | Friday Classics | Mirchi Bangla Comedy Audio Story",
     ("Tarapada Roy-er Duti Golpo", "Tarapada Ray", "Bengali Classic")),
    ("Dui Mataler Golpo | তারাপদ রায় | Tarapada Ray | Friday Classics | Mirchi Bangla Comedy Story",
     ("Dui Mataler Golpo", "Tarapada Ray", "Bengali Classic")),
    ("Friday Classics | Shambo | শাম্ব | কালকূট | Mirchi Bangla Audio Story",
     ("Shambo", "Kalkut (Samaresh Basu)", "Bengali Classic")),
    ("Kidnapped | Robert Louis Stevenson | World Classics বাংলা অনুবাদ | Mirchi Bangla Friday Classics",
     ("Kidnapped", "Robert Louis Stevenson", "World Classic")),
    ("Wuthering Heights | Bengali Audio Drama| Emily Bronte | Friday Classics | Mirchi Bangla",
     ("Wuthering Heights", "Emily Bronte", "World Classic")),
    ("The Canterville Ghost | Oscar Wilde | World Classics | Mirchi Bangla Audio Story | ভূতের গল্প",
     ("The Canterville Ghost", "Oscar Wilde", "World Classic")),
    ("Moby Dick | Herman Melville | World Classics | Mirchi Bangla Friday Classics | Action, Adventure",
     ("Moby Dick", "Herman Melville", "World Classic")),
    ("Sense & Sensibility | সেন্স অ্যান্ড সেন্সিবিলিটি | Jane Austen | Friday Classics |  Mirchi Bangla",
     ("Sense & Sensibility", "Jane Austen", "World Classic")),
    ("Friday Classics | Abataranika | নরেন্দ্রনাথ মিত্রের অবতরণিকা | Narendra Nath Mitra | Mirchi Bangla",
     ("Abataranika", "Narendranath Mitra", "Bengali Classic")),
    ("Friday Classics | Mrityubaan | Narayan Gangyopadhyay | Mirchi Bangla",
     ("Mrityubaan", "Narayan Gangopadhyay", "Bengali Classic")),
    ("Baksho Badal | Bhibhutibhusan Bandhopadhyay | Friday Classics | Mirchi Bangla",
     ("Baksho Badal", "Bibhutibhushan Bandyopadhyay", "Bengali Classic")),
    ("Kumbheer Bibhrat | Troilokyanath Mukhopadhyay | Friday Classics | Mirchi Bangla",
     ("Kumbheer Bibhrat", "Trailokyanath Mukhopadhyay", "Bengali Classic")),
    ("Best of Friday Classics | Bhollu Sardar | Kumbheer Bibhrat | Einstein O Indubala | Mirchi Bangla",
     ("Best of Friday Classics (Bhollu Sardar, Kumbheer Bibhrat, Einstein O Indubala)", "Various", "Compilation")),
    ("Best of Friday Classics | Parashuram | পরশুরাম | স্বয়ংবরা ও পরশ পাথর | Mirchi Bangla",
     ("Best of Friday Classics", "Parashuram (Rajshekhar Basu)", "Compilation")),
    ("Valentine's Week Special | Bachai Kora Premer Golpo | Part 1 | Friday Classics | Mirchi Bangla",
     ("Valentine's Week Special", "Various", "Special")),
    ("Beauty And The Beast | Gabrielle-Suzanne Barbot de Villeneuve | World Classics | Mirchi Bangla Audio",
     ("Beauty And The Beast", "Gabrielle-Suzanne Barbot de Villeneuve", "World Classic")),
    ("Les Misérables (Part 1) | লে মিজারেবল | Victor Hugo | Friday Classics | Mirchi Bangla",
     ("Les Misérables (Part 1)", "Victor Hugo", "World Classic")),
    ("Agra Jakhon Talomolo | ঘনাদা | প্রেমেন্দ্র মিত্র | Friday Classics | Mirchi Bangla Audio Story",
     ("Agra Jakhon Talomolo", "Premendra Mitra", "Bengali Classic")),
    # A writer the script has never seen: it should still guess from the title's shape and flag it.
    ("Friday Classics | Pather Dabi | Someone Newname | Mirchi Bangla",
     ("Pather Dabi", "Someone Newname", "Bengali Classic")),
]


class ParseTitles(unittest.TestCase):
    def test_real_titles(self):
        for title, (story, writer, cat) in CASES:
            with self.subTest(title=title):
                got = update.parse_title(title)
                self.assertEqual((got["story"], got["writer"], got["category"]), (story, writer, cat))

    def test_unknown_writer_is_flagged(self):
        self.assertTrue(update.parse_title("Friday Classics | Pather Dabi | Someone Newname | Mirchi Bangla").get("needsReview"))
        self.assertNotIn("needsReview", update.parse_title(CASES[0][0]))


FEED = """<?xml version="1.0" encoding="UTF-8"?>
<feed xmlns:yt="http://www.youtube.com/xml/schemas/2015" xmlns:media="http://search.yahoo.com/mrss/" xmlns="http://www.w3.org/2005/Atom">
 <entry><yt:videoId>NEW00000001</yt:videoId><title>Friday Classics | Pather Panchali | Bibhutibhushan Bandyopadhyay | Mirchi Bangla</title>
  <published>2026-12-11T16:30:05+00:00</published><media:group><media:description>A classic.</media:description></media:group></entry>
 <entry><yt:videoId>NEW00000002</yt:videoId><title>Sunday Suspense | Some Thriller | Mirchi Bangla</title>
  <published>2026-12-13T16:30:05+00:00</published><media:group><media:description>Not ours.</media:description></media:group></entry>
 <entry><yt:videoId>NEW00000003</yt:videoId><title>Dracula | Bram Stoker | Mirchi Bangla Audio Story</title>
  <published>2026-12-18T19:00:00+00:00</published><media:group><media:description>Part of World Classics on Friday Classics.</media:description></media:group></entry>
 <entry><yt:videoId>PROMO000001</yt:videoId><title>শুনুন World Classics-এ Julius Caesar</title><link rel="alternate" href="https://www.youtube.com/shorts/PROMO000001"/>
  <published>2026-12-11T10:00:00+00:00</published><media:group><media:description>Friday Classics</media:description></media:group></entry>
 <entry><yt:videoId>PROMO000002</yt:videoId><title>শুনুন সম্পূর্ণ গল্প Mirchi Bangla-তে</title><link rel="alternate" href="https://www.youtube.com/watch?v=PROMO000002"/>
  <published>2026-12-12T10:00:00+00:00</published><media:group><media:description>Friday Classics এ শুনুন</media:description></media:group></entry>
 <entry><yt:videoId>kKKu9679COI</yt:videoId><title>Friday Classics | Canvasser Krishnalal | Bibhutibhushan Bandyopadhyay | Mirchi Bangla</title>
  <published>2026-12-04T16:30:33+00:00</published><media:group><media:description></media:description></media:group></entry>
</feed>""".encode("utf-8")


class FeedAndMerge(unittest.TestCase):
    def test_feed_keeps_only_friday_classics(self):
        ids = [f["id"] for f in update.parse_feed(FEED)]
        self.assertEqual(ids, ["NEW00000001", "NEW00000003", "kKKu9679COI"])

    def test_merge_adds_new(self):
        eps = [{"id": "kKKu9679COI", "date": "2026-12-04", "story": "Canvasser Krishnalal",
                "writer": "Bibhutibhushan Bandyopadhyay", "category": "Bengali Classic", "seconds": 2477}]
        added = update.merge(eps, update.parse_feed(FEED))
        self.assertEqual([e["id"] for e in added], ["NEW00000001", "NEW00000003"])
        dracula = next(e for e in eps if e["id"] == "NEW00000003")
        # 19:00 UTC on the 18th is already the 19th in Kolkata
        self.assertEqual(dracula["date"], "2026-12-19")
        self.assertEqual(dracula["category"], "World Classic")
        self.assertEqual([e["date"] for e in eps], sorted(e["date"] for e in eps))

    def test_merge_twice_adds_nothing(self):
        eps = []
        update.merge(eps, update.parse_feed(FEED))
        self.assertEqual(update.merge(eps, update.parse_feed(FEED)), [])

    def test_corrections(self):
        eps = []
        update.merge(eps, update.parse_feed(FEED))
        text = """# a comment
pather panchali | writer | Bibhutibhushan Bandyopadhyay (novel)
Dracula | story | Dracula (Part 1)
NEW00000001 | category | world
Canvasser Krishnalal | remove
No Such Story | writer | Someone
Dracula | colour | red
"""
        problems = update.apply_corrections(eps, text)
        by = {e["id"]: e for e in eps}
        self.assertEqual(by["NEW00000001"]["writer"], "Bibhutibhushan Bandyopadhyay (novel)")
        self.assertEqual(by["NEW00000001"]["category"], "World Classic")
        self.assertEqual(by["NEW00000003"]["story"], "Dracula (Part 1)")
        self.assertTrue(by["kKKu9679COI"]["hidden"])
        self.assertEqual(len(problems), 2)
        self.assertIn("Line 6", problems[0])
        self.assertIn("Line 7", problems[1])
        # the next day, the old story name still finds the renamed episode, and nothing is reported
        self.assertEqual(update.apply_corrections(eps, "Dracula | story | Dracula (Part 1)"), [])
        # deleting the remove line brings the episode back
        update.apply_corrections(eps, "")
        self.assertNotIn("hidden", by["kKKu9679COI"])

    def test_promos_and_shorts_are_skipped(self):
        self.assertFalse(update.looks_like_episode("শুনুন World Classics-এ Julius Caesar"))
        self.assertFalse(update.looks_like_episode("Friday Classics | Teaser | Mirchi Bangla", "https://www.youtube.com/shorts/x"))
        self.assertFalse(update.looks_like_episode("Friday Classics | Teaser | Mirchi Bangla", seconds=45))
        self.assertTrue(update.looks_like_episode("Julius Caesar | ষড়যন্ত্র ও বিশ্বাসঘাতকতার গল্প | World Classics | Friday Classics | Mirchi Bangla"))

    def test_iso_duration(self):
        self.assertEqual(update.iso_duration_seconds("PT41M17S"), 2477)
        self.assertEqual(update.iso_duration_seconds("PT4H36M51S"), 16611)

    def test_seed_data_is_valid(self):
        import json
        eps = json.loads((Path(update.EPISODES)).read_text(encoding="utf-8"))
        self.assertEqual(len({e["id"] for e in eps}), len(eps))
        for e in eps:
            self.assertRegex(e["date"], r"^\d{4}-\d{2}-\d{2}$")
            self.assertTrue(e["story"] and e["writer"] and e["category"])


if __name__ == "__main__":
    unittest.main()
