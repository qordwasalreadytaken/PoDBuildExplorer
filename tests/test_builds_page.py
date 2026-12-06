import unittest
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from modules.builds_page import BuildsHTMLGenerator


class BuildsPageRenderingTests(unittest.TestCase):
    def test_both_modes_use_shared_video_assets_and_keep_build_controls(self):
        character = {"name": "Hero", "level": 90, "score": 0.9, "confidence": "high"}
        summary = {
            "total_characters": 2,
            "total_build_matches": 1,
            "unmatched_characters": [character],
            "class_sections": [{
                "class_name": "Amazon",
                "total_characters": 2,
                "matched_characters": 1,
                "definition_count": 1,
                "definition_labels": ["Bow"],
                "builds": [{
                    "build_id": "bow",
                    "label": "Bow",
                    "family": "Bow",
                    "count": 1,
                    "class_percentage": 50.0,
                    "average_score": 0.9,
                    "confidence_counts": {"high": 1},
                    "characters": [character],
                }],
                "unmatched_characters": [{
                    "name": "Other",
                    "level": 80,
                    "class_name": "Amazon",
                }],
            }],
        }

        for hardcore, mode in ((False, "Softcore"), (True, "Hardcore")):
            with self.subTest(mode=mode):
                html = BuildsHTMLGenerator.generate_full_builds_page(summary, "test time", hardcore)
                for expected in (
                    f"{mode} Build Matches",
                    'href="css/videos.css"',
                    'href="css/builds.css"',
                    'src="icons/pod-logo.png"',
                    'src="images/cama.png"',
                    'id="builds-amazon"',
                    'id="amazon-bow-bow" aria-expanded="false"',
                    'id="unmatched-amazon-characters" aria-expanded="false"',
                    'data-character-name="Hero"',
                    'data-character-name="Other"',
                    'src="js/armory-popup.js"',
                    "expandToAnchor",
                    "test time",
                ):
                    self.assertIn(expected, html)


if __name__ == "__main__":
    unittest.main()
