import os
import unittest

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

import pygame

import emoji_text
from emoji_text import _split_emoji_clusters, _split_runs


class EmojiClusterTests(unittest.TestCase):
    def test_flag_pair_is_single_cluster(self):
        flag = "\U0001F1F7\U0001F1FA"
        self.assertEqual(_split_emoji_clusters(flag), [flag])

    def test_two_flags_are_two_clusters(self):
        self.assertEqual(
            _split_emoji_clusters("\U0001F1F7\U0001F1FA\U0001F1EC\U0001F1E7"),
            ["\U0001F1F7\U0001F1FA", "\U0001F1EC\U0001F1E7"],
        )

    def test_zwj_sequence_is_single_cluster(self):
        family = "\U0001F468\u200D\U0001F469\u200D\U0001F467"
        self.assertEqual(_split_emoji_clusters(family), [family])

    def test_skin_tone_modifier_sticks_to_base(self):
        thumbs = "\U0001F44D\U0001F3FD"
        self.assertEqual(_split_emoji_clusters(thumbs), [thumbs])

    def test_variation_selector_sticks_to_base(self):
        keyboard = "\u2328\uFE0F"
        self.assertEqual(_split_emoji_clusters(keyboard), [keyboard])

    def test_separate_emoji_stay_separate(self):
        self.assertEqual(
            _split_emoji_clusters("\U0001F600\U0001F600"),
            ["\U0001F600", "\U0001F600"],
        )

    def test_zwj_sequence_is_one_emoji_run(self):
        family = "\U0001F468\u200D\U0001F469\u200D\U0001F467"
        self.assertEqual(_split_runs(family), [(True, family)])


class EmojiRenderTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.init()
        pygame.display.set_mode((64, 64))

    def test_wide_cluster_is_not_clipped(self):
        from PIL import Image, ImageDraw, ImageFont

        from config import EMOJI_FONT

        family = "\U0001F468\u200D\U0001F469\u200D\U0001F467"
        font = ImageFont.truetype(str(EMOJI_FONT), 109)
        probe = Image.new("RGBA", (2000, 400), (0, 0, 0, 0))
        ImageDraw.Draw(probe).text((10, 10), family, font=font, embedded_color=True)
        bbox = probe.getbbox()
        expected_ratio = (bbox[2] - bbox[0]) / (bbox[3] - bbox[1])

        glyph = emoji_text._render_emoji_glyph(family, 40)
        self.assertIsNotNone(glyph)
        self.assertAlmostEqual(glyph.width / glyph.height, expected_ratio, delta=0.1)

    def test_render_text_smoke(self):
        surface = emoji_text.render_text(
            "\U0001F1F7\U0001F1FA Русский", size=24, color=(255, 255, 255), bold=False
        )
        self.assertGreater(surface.get_width(), 0)
        self.assertGreater(surface.get_height(), 0)


if __name__ == "__main__":
    unittest.main()
