import unittest

from backend.converter import convert_text


class ConverterTests(unittest.TestCase):
    def test_translit_rejects_foreign_sounds(self):
        res = convert_text("факс энциклопедия", mode="translit")
        self.assertEqual(res["items"][0]["status"], "rejected")
        self.assertIn("ф", res["items"][0]["reason"])

    def test_translit_ligatures_and_vowel_drop(self):
        res = convert_text("алтын", mode="translit")
        self.assertEqual(res["items"][0]["status"], "ok")
        self.assertIn("𐰡", res["items"][0]["runes"])

    def test_old_turkic_dict_hit_and_miss(self):
        res = convert_text("жол үш алашұлы", mode="old_turkic")
        self.assertEqual(res["items"][0]["status"], "ok")
        self.assertEqual(res["items"][0]["runes"], "𐰖𐰆𐰠")
        self.assertEqual(res["items"][1]["status"], "ok")
        self.assertEqual(res["items"][2]["status"], "missing")
        self.assertEqual(res["items"][2]["reason"], "нет в словаре")

    def test_rtl_divider_skips_missing(self):
        res = convert_text("жол белгісіз үш", mode="old_turkic")
        self.assertEqual(res["rtlLine"], "𐰖𐰆𐰠 ⁚ 𐰇𐱅")


if __name__ == "__main__":
    unittest.main()