"""Build classification summary and HTML generation.

This module builds a page-oriented view on top of the rule-based build classifier.
It does not modify any existing site pages.

python3 scripts/modules/builds_page.py sc_ladder.json
python3 scripts/modules/builds_page.py hc_ladder.json --hc --min-level 80

Debug can be enabled in summarize_builds_by_class, it's commented out
"""

from __future__ import annotations

import argparse
import builtins
import json
import sys
from collections import defaultdict
from datetime import datetime
from html import escape
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence

if __package__ in (None, ""):
    current_dir = Path(__file__).resolve().parent
    if str(current_dir) not in sys.path:
        sys.path.insert(0, str(current_dir))
    from build_classifier import BuildMatch, classify_character, default_build_definitions
else:
    from .build_classifier import BuildMatch, classify_character, default_build_definitions


CLASS_ORDER = [
    "Amazon",
    "Assassin",
    "Barbarian",
    "Druid",
    "Necromancer",
    "Paladin",
    "Sorceress",
]

CLASS_ICONS = {
    "Amazon": "cama.png",
    "Assassin": "casn.png",
    "Barbarian": "cbar.png",
    "Druid": "cdru.png",
    "Necromancer": "cnec.png",
    "Paladin": "cpal.png",
    "Sorceress": "csor.png",
}

POPUP_SLOT_ORDER = {
    "helm": 0,
    "helmet": 0,
    "amulet": 1,
    "armor": 2,
    "body": 2,
    "weapon": 3,
    "weapon1": 3,
    "weapon2": 4,
    "shield": 5,
    "gloves": 6,
    "belt": 7,
    "ring1": 8,
    "ring2": 9,
    "boots": 10,
}


def _builds_page_javascript() -> str:
    return """
    <script>
    document.querySelectorAll('.collapsible').forEach(button => {
        button.addEventListener('click', function () {
            this.classList.toggle('active');
            const content = this.nextElementSibling;
            if (!content) return;

            const openIcon = this.querySelector('img.open-icon');
            const closeIcon = this.querySelector('img.close-icon');
            const expand = content.style.display === 'none' || content.style.display === '';

            content.style.display = expand ? 'block' : 'none';
            this.setAttribute('aria-expanded', String(expand));
            if (openIcon && closeIcon) {
                openIcon.classList.toggle('hidden', !expand);
                closeIcon.classList.toggle('hidden', expand);
            }
        });
    });

    function scrollWithOffset(element, offset = -50) {
        const y = element.getBoundingClientRect().top + window.pageYOffset + offset;
        window.scrollTo({ top: y, behavior: 'smooth' });
    }

    function expandToAnchor(anchorId) {
        const target = document.getElementById(anchorId);
        if (!target) return;

        const stack = [];
        let current = target;
        while (current) {
            if (current.classList && current.classList.contains('content')) {
                stack.unshift(current);
            }
            current = current.parentElement;
        }

        stack.forEach(content => {
            const button = content.previousElementSibling;
            if (!button || !button.classList.contains('collapsible')) return;

            button.classList.add('active');
            button.setAttribute('aria-expanded', 'true');
            content.style.display = 'block';

            const openIcon = button.querySelector('img.open-icon');
            const closeIcon = button.querySelector('img.close-icon');
            if (openIcon) openIcon.classList.remove('hidden');
            if (closeIcon) closeIcon.classList.add('hidden');
        });

        setTimeout(() => scrollWithOffset(target), 250);
    }

    document.addEventListener('DOMContentLoaded', () => {
        document.querySelectorAll('.anchor-link, a[href^="#"]').forEach(link => {
            link.addEventListener('click', function (event) {
                const href = this.getAttribute('href') || '';
                if (!href.startsWith('#')) return;

                event.preventDefault();
                const anchorId = href.substring(1);
                const fullUrl = `${window.location.origin}${window.location.pathname}#${anchorId}`;

                if (navigator.clipboard && navigator.clipboard.writeText) {
                    navigator.clipboard.writeText(fullUrl).catch(() => {});
                }
                history.pushState(null, '', `#${anchorId}`);
                expandToAnchor(anchorId);
            });
        });

        if (window.location.hash) {
            setTimeout(() => expandToAnchor(window.location.hash.substring(1)), 200);
        }
    });
    </script>
    """


def summarize_builds_by_class(
    all_characters: Sequence[Dict[str, Any]],
    definitions=None,
    minimum_score: float = 0.45,
    overlap_delta: float = 0.08,
    class_order: Optional[Sequence[str]] = None,
    min_level: int = 0,
) -> Dict[str, Any]:
    """Summarize classified builds grouped by class for page rendering."""
    if definitions is None:
        definitions = default_build_definitions()

    ordered_classes = list(class_order or CLASS_ORDER)
    characters_by_class: Dict[str, List[Dict[str, Any]]] = {class_name: [] for class_name in ordered_classes}
    definition_counts = defaultdict(int)
    definition_labels = defaultdict(list)
    for definition in definitions:
        definition_counts[definition.class_name] += 1
        definition_labels[definition.class_name].append(definition.label)
        if definition.class_name not in characters_by_class:
            characters_by_class[definition.class_name] = []
            ordered_classes.append(definition.class_name)

    # Filter characters by min_level argument
    filtered_characters = [c for c in all_characters if int(c.get("Stats", {}).get("Level", 0) or 0) >= min_level]
    for character in filtered_characters:
        if not isinstance(character, dict):
            continue
        class_name = character.get("Class")
        if class_name in characters_by_class:
            characters_by_class[class_name].append(character)

    class_sections: List[Dict[str, Any]] = []
    unmatched_characters: List[Dict[str, Any]] = []
    for class_name in ordered_classes:
        class_characters = characters_by_class.get(class_name, [])
        build_buckets: Dict[str, Dict[str, Any]] = {}
        matched_character_names = set()
        unmatched_class_characters: List[Dict[str, Any]] = []

        for character in class_characters:
            import builtins
            builtins._ENABLE_GEAR_DEBUG = False
#            if character.get("Name", "").lower() == "go":
#                builtins._ENABLE_GEAR_DEBUG = True
            matches = classify_character(
                character,
                definitions,
                minimum_score=minimum_score,
                overlap_delta=overlap_delta,
            )
            builtins._ENABLE_GEAR_DEBUG = False  # Always reset after
            if matches:
                matched_character_names.add(character.get("Name", "Unknown"))
            else:
                unmatched_summary = _unmatched_character_summary(character)
                unmatched_class_characters.append(unmatched_summary)
                unmatched_characters.append(unmatched_summary)

            for match in matches:
                bucket = build_buckets.setdefault(
                    match.build_id,
                    {
                        "build_id": match.build_id,
                        "label": match.label,
                        "family": match.family,
                        "count": 0,
                        "characters": [],
                        "scores": [],
                        "confidence_counts": defaultdict(int),
                    },
                )
                bucket["count"] += 1
                bucket["scores"].append(match.score)
                bucket["confidence_counts"][match.confidence] += 1
                bucket["characters"].append(
                    _character_summary(character, match)
                )

        builds = []
        total_class_characters = len(class_characters)
        for bucket in build_buckets.values():
            characters = sorted(
                bucket["characters"], 
                key=lambda item: (-item["score"], -item["level"], item["name"].lower()),
            )
            builds.append(
                {
                    "build_id": bucket["build_id"],
                    "label": bucket["label"],
                    "family": bucket["family"],
                    "count": bucket["count"],
                    "class_percentage": (bucket["count"] / total_class_characters * 100) if total_class_characters else 0.0,
                    "average_score": (sum(bucket["scores"]) / len(bucket["scores"])) if bucket["scores"] else 0.0,
                    "confidence_counts": dict(bucket["confidence_counts"]),
                    "characters": characters,
                }
            )

        builds.sort(key=lambda build: (-build["count"], -build["average_score"], build["label"].lower()))
        unmatched_class_characters.sort(
            key=lambda item: (item["class_name"].lower(), -item["level"], item["name"].lower())
        )

        class_sections.append(
            {
                "class_name": class_name,
                "total_characters": total_class_characters,
                "matched_characters": len(matched_character_names),
                "unmatched_characters": unmatched_class_characters,
                "definition_count": definition_counts[class_name],
                "definition_labels": definition_labels[class_name],
                "builds": builds,
            }
        )

    unmatched_characters.sort(
        key=lambda item: (item["class_name"].lower(), -item["level"], item["name"].lower())
    )

    return {
        "class_sections": class_sections,
        "total_characters": sum(section["total_characters"] for section in class_sections),
        "total_build_matches": sum(build["count"] for section in class_sections for build in section["builds"]),
        "unmatched_characters": unmatched_characters,
    }


class BuildsHTMLGenerator:
    """Generate a standalone builds overview page."""

    @staticmethod
    def generate_full_builds_page(
        summary_data: Dict[str, Any],
        timestamp: str,
        is_hardcore: bool = False,
    ) -> str:
        mode_title = "Hardcore" if is_hardcore else "Softcore"
        content_html = "".join(
            BuildsHTMLGenerator._generate_class_section(section)
            for section in summary_data.get("class_sections", [])
        )
        overview_html = f"""
        <div class="intro">
        <div>
        <h2>{mode_title} Build Matches</h2>
        <p>
            Inspired by the <a href="https://trends.pathofdiablo.com/">Trends reporting site</a>, this is an attempt to better show actual character builds in use as opposed to displaying statistics around skill and item usage.<br>
            Some builds have a lot of grey area with some guess work, so characters can match multiple builds.<br>
            Character data sourced from post season 13 snapshot.
        </p>
        </div>
        </div>
        <div class="build-stats">
            <div><strong>{summary_data.get('total_characters', 0):,}</strong><span>Characters checked</span></div>
            <div><strong>{summary_data.get('total_build_matches', 0):,}</strong><span>Build matches</span></div>
            <div><strong>{len(summary_data.get('unmatched_characters', [])):,}</strong><span>Unmatched characters</span></div>
        </div>
        """

        html = f"""
        <!DOCTYPE html>
        <html lang="en">
        <head>
            <meta charset="UTF-8">
            <meta name="viewport" content="width=device-width, initial-scale=1.0">
            <title>Path of Diablo - {mode_title} Build Explorer</title>
            <link rel="shortcut icon" type="image/x-icon" href="icons/pod.ico">
            <link rel="stylesheet" href="css/videos.css">
            <link rel="stylesheet" href="css/builds.css">
        </head>
        <body>
            <div class="page">
                <header class="masthead">
                    <img class="logo" src="icons/pod-logo.png" alt="Path of Diablo">
                    <div class="title-panel">
                        <p class="eyebrow">Season 13 &middot; {mode_title}</p>
                        <h1>Path of Diablo Build Explorer</h1>
                        <p>Discover the builds used by the community.</p>
                    </div>
                </header>
                <div class="between-section" aria-hidden="true"></div>
                <main class="main">
                    {overview_html}
                    {content_html}
                <footer>
                    <p>
                        "Builds" are defined by sets of rules in json files that live here:
                        <a href="https://github.com/qordwasalreadytaken/PoDBuildExplorer/tree/main/scripts/modules/build_definitions" target="_blank">Build Definitions</a>.<br>
                    </p>
                    <p>
                        This is a beta version of the seasonal builds explorer. Feel free to
                        <a href="https://github.com/qordwasalreadytaken/PoDBuildExplorer/blob/main/README.md" target="_blank">contribute directly</a>
                        or reach out to Qord with feedback.
                    </p>
                    <p>Page created at {escape(timestamp)}</p>
                </footer>
                </main>
            </div>

            <script src="js/armory-popup.js"></script>
            {_builds_page_javascript()}
        </body>
        </html>
        """
        return "\n".join(line.rstrip() for line in html.splitlines()) + "\n"

    @staticmethod
    def _generate_class_section(section: Dict[str, Any]) -> str:
        class_slug = _slugify(section["class_name"])
        builds = section.get("builds", [])
        unmatched_characters = section.get("unmatched_characters", [])
        builds_html = "".join(
            BuildsHTMLGenerator._generate_build_block(section["class_name"], build, index)
            for index, build in enumerate(builds, 1)
        ) or "<p>No build definitions are matching this class yet.</p>"
        unmatched_html = BuildsHTMLGenerator._generate_class_unmatched_block(
            section["class_name"],
            unmatched_characters,
        )
        definition_labels = "\n".join(section.get("definition_labels", []))
        icon = CLASS_ICONS.get(section["class_name"])
        icon_html = f'<img class="class-icon" src="images/{icon}" alt="">' if icon else ""

        return f"""
        <section>
        <h2 class="section-break" id="builds-{class_slug}"><span>
            {escape(section['class_name'])}
            {icon_html}
            <a href="#builds-{class_slug}" class="anchor-link">
                <img src="icons/anchor.png" alt="Link to {escape(section['class_name'])}" class="anchor-icon">
            </a>
        </span></h2>
        <p>
            {section['matched_characters']:,} of {section['total_characters']:,} characters matched a defined build.
            <span title="{escape(definition_labels)}" style="cursor: help; text-decoration: underline dotted;">{section['definition_count']} build definitions</span> currently exist for this class.
        </p>
        {builds_html}
        {unmatched_html}
        </section>
        """

    @staticmethod
    def _generate_build_block(class_name: str, build: Dict[str, Any], index: int) -> str:
        build_slug = _slugify(f"{class_name}-{build['label']}-{build['build_id']}")
        character_rows = "".join(
            f"""
            <div class="character-info">
                <div class="character-link">
                    <a href="https://beta.pathofdiablo.com/armory?name={escape(character['name'])}" target="_blank">
                        {escape(character['name'])}
                    </a>
                </div>
                <div>Level {character['level']} {escape(class_name)} - {character['confidence']} confidence ({character['score']:.3f})</div>
                <button type="button" class="hover-trigger" data-character-name="{escape(character['name'])}" aria-label="Show armory for {escape(character['name'])}"></button>
            </div>
            <div class="character">
                <div class="popup hidden"></div>
            </div>
            """
            for character in build.get("characters", [])
        )

        high_count = build.get("confidence_counts", {}).get("high", 0)
        medium_count = build.get("confidence_counts", {}).get("medium", 0)
        low_count = build.get("confidence_counts", {}).get("low", 0)

        return f"""
        <button type="button" class="collapsible" id="{build_slug}" aria-expanded="false">
            <img src="icons/open.png" alt="" class="icon-small open-icon hidden">
            <img src="icons/closed.png" alt="" class="icon-small close-icon">
            <strong>#{index} - {escape(build['label'])}</strong>
            <span class="build-count">{build['count']} matches ({build['class_percentage']:.1f}% of class)</span>
        </button>
        <div class="content" style="display: none;">
            <div class="build-details">
                <div><strong>Family:</strong> {escape(build['family'])}</div>
                <div><strong>Average score:</strong> {build['average_score']:.3f}</div>
                <div><strong>Confidence mix:</strong> high {high_count}, medium {medium_count}, low {low_count}</div>
            </div>
            {character_rows if character_rows else '<p>No matching characters found.</p>'}
        </div>
        """

    @staticmethod
    def _generate_class_unmatched_block(class_name: str, unmatched_characters: Sequence[Dict[str, Any]]) -> str:
        if not unmatched_characters:
            return ""

        character_rows = "".join(
            f"""
            <div class="character-info">
                <div class="character-link">
                    <a href="https://beta.pathofdiablo.com/armory?name={escape(character['name'])}" target="_blank">
                        {escape(character['name'])}
                    </a>
                </div>
                <div>Level {character['level']} {escape(character['class_name'])} - no build match</div>
                <button type="button" class="hover-trigger" data-character-name="{escape(character['name'])}" aria-label="Show armory for {escape(character['name'])}"></button>
            </div>
            <div class="character">
                <div class="popup hidden"></div>
            </div>
            """
            for character in unmatched_characters
        )

        class_slug = _slugify(class_name)

        return f"""
        <button type="button" class="collapsible" id="unmatched-{class_slug}-characters" aria-expanded="false">
            <img src="icons/open.png" alt="" class="icon-small open-icon hidden">
            <img src="icons/closed.png" alt="" class="icon-small close-icon">
            <strong>Unmatched {escape(class_name)} Characters</strong>
            <span class="build-count">{len(unmatched_characters):,} characters with no build match</span>
        </button>
        <div class="content" style="display: none;">
            <div class="build-details">
                <div><strong>Sort:</strong> highest level, then name</div>
            </div>
            {character_rows}
        </div>
        """


def generate_builds_page(all_characters, timestamp: Optional[str] = None, is_hardcore: bool = False, min_level: int = 0) -> str:
    """Generate a standalone builds page from classified character data."""
    if timestamp is None:
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    summary_data = summarize_builds_by_class(all_characters, min_level=min_level)
    return BuildsHTMLGenerator.generate_full_builds_page(
        summary_data,
        timestamp,
        is_hardcore=is_hardcore,
    )


def _character_summary(character: Dict[str, Any], match: BuildMatch) -> Dict[str, Any]:
    return {
        "name": character.get("Name", "Unknown"),
        "level": int(character.get("Stats", {}).get("Level", 0) or 0),
        "score": match.score,
        "confidence": match.confidence,
    }


def _unmatched_character_summary(character: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "name": character.get("Name", "Unknown"),
        "class_name": character.get("Class", "Unknown"),
        "level": int(character.get("Stats", {}).get("Level", 0) or 0),
    }


def _slugify(value: str) -> str:
    return "".join(char.lower() if char.isalnum() else "-" for char in value).strip("-")


def _build_popup_character_index(all_characters: Sequence[Dict[str, Any]]) -> Dict[str, Any]:
    popup_index: Dict[str, Any] = {}
    for character in all_characters:
        if not isinstance(character, dict):
            continue
        name = str(character.get("Name", "")).strip()
        if not name or name in popup_index:
            continue

        popup_index[name] = {
            "name": name,
            "title": str(character.get("Title", "") or "").strip(),
            "class_name": str(character.get("Class", "Unknown") or "Unknown"),
            "level": int(character.get("Stats", {}).get("Level", 0) or 0),
            "is_dead": bool(character.get("IsDead")),
            "equipped": [_popup_item_summary(item) for item in _sorted_popup_items(character.get("Equipped", []))],
            "mercenary": _popup_mercenary_summary(character),
        }

    return popup_index


def _popup_mercenary_summary(character: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    mercenary_items = [_popup_item_summary(item) for item in _sorted_popup_items(character.get("MercenaryEquipped", []))]
    mercenary_name = str(character.get("MercenaryName", "") or "").strip()
    mercenary_type = str(character.get("MercenaryType", "") or "").strip()
    mercenary_level = int(character.get("MercenaryLevel", 0) or 0)

    if not mercenary_items and not mercenary_name and not mercenary_type and not mercenary_level:
        return None

    return {
        "name": mercenary_name,
        "type": mercenary_type,
        "level": mercenary_level,
        "equipped": mercenary_items,
    }


def _sorted_popup_items(items: Sequence[Dict[str, Any]]) -> List[Dict[str, Any]]:
    normalized_items = [item for item in items if isinstance(item, dict)]
    return sorted(
        normalized_items,
        key=lambda item: (
            POPUP_SLOT_ORDER.get(str(item.get("Worn", "")).strip().lower(), 99),
            str(item.get("Worn", "")).strip().lower(),
            str(item.get("Title", "")).strip().lower(),
        ),
    )


def _popup_item_summary(item: Dict[str, Any]) -> Dict[str, Any]:
    socket_lines: List[str] = []
    for socket in item.get("Sockets", []):
        if not isinstance(socket, dict):
            continue
        socket_title = str(socket.get("Title", "") or "").strip()
        if socket_title:
            socket_lines.append(f"Socketed: {socket_title}")
        socket_lines.extend(_clean_popup_text(prop) for prop in socket.get("PropertyList", []) if _clean_popup_text(prop))

    properties = [_clean_popup_text(prop) for prop in item.get("PropertyList", []) if _clean_popup_text(prop)]
    properties.extend(socket_lines)

    return {
        "slot": _format_popup_slot(item.get("Worn", "")),
        "title": str(item.get("Title", "Unknown") or "Unknown").strip(),
        "tag": str(item.get("Tag", "") or "").strip(),
        "properties": properties,
    }


def _format_popup_slot(value: Any) -> str:
    raw_value = str(value or "").strip()
    if not raw_value:
        return "Unknown Slot"
    return raw_value.replace("_", " ").title()


def _clean_popup_text(value: Any) -> str:
    return str(value or "").replace("ÿ", "").strip()


__all__ = [
    "BuildsHTMLGenerator",
    "generate_builds_page",
    "summarize_builds_by_class",
]


def _load_characters_from_json(json_file_path: Path) -> List[Dict[str, Any]]:
    with json_file_path.open(encoding="utf-8") as handle:
        payload = json.load(handle)

    if isinstance(payload, dict):
        if "ladder" in payload and isinstance(payload["ladder"], list):
            return payload["ladder"]
        if "characters" in payload and isinstance(payload["characters"], list):
            return payload["characters"]
        raise ValueError(f"Unsupported top-level dict keys: {list(payload)[:10]}")

    if isinstance(payload, list):
        return payload

    raise ValueError(f"Unsupported top-level JSON type: {type(payload).__name__}")


def _default_output_path(input_path: Path, is_hardcore: bool) -> Path:
    if is_hardcore:
        return Path(__file__).resolve().parent.parent.parent / "hcBuilds.html"
    return Path(__file__).resolve().parent.parent.parent / "Builds.html"


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Generate a standalone builds HTML page from ladder JSON data.")
    parser.add_argument(
        "input_json",
        nargs="?",
        default="sc_ladder.json",
        help="Path to the source ladder JSON file. Defaults to sc_ladder.json.",
    )
    parser.add_argument(
        "--output",
        dest="output_html",
        help="Path for the generated HTML file. Defaults to Builds.html or hcBuilds.html next to the input JSON.",
    )
    parser.add_argument(
        "--hc",
        action="store_true",
        help="Render the page in hardcore mode styling and naming.",
    )
    parser.add_argument(
        "--min-level",
        dest="min_level",
        type=int,
        default=0,
        help="Minimum character level to include (default: 0, no filtering)",
    )
    args = parser.parse_args(argv)

    input_path = Path(args.input_json).resolve()
    if not input_path.exists():
        print(f"Error: input JSON not found: {input_path}")
        return 1

    is_hardcore = args.hc or input_path.name.lower().startswith("hc")
    output_path = Path(args.output_html).resolve() if args.output_html else _default_output_path(input_path, is_hardcore)

    try:
        characters = _load_characters_from_json(input_path)
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        html_content = generate_builds_page(
            characters,
            timestamp=timestamp,
            is_hardcore=is_hardcore,
            min_level=args.min_level,
        )
        output_path.write_text(html_content, encoding="utf-8")
    except Exception as exc:
        print(f"Error generating builds page: {exc}")
        return 1

    print(f"Generated builds page: {output_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
