from __future__ import annotations

from datetime import datetime, timedelta
from html import escape
import pathlib
import re
from urllib.parse import quote, unquote, urlparse, urlsplit, urlunsplit

from bs4 import BeautifulSoup

from docutils import nodes

from sphinx import addnodes
from sphinx.application import Sphinx
from sphinx.util.docutils import SphinxRole
from sphinx.util.typing import ExtensionMetadata

RoleResult = tuple[list[nodes.Node], list[nodes.system_message]]

active_timeline_id: str | None = None
timelines: dict[str, datetime] = {}
timeline_time_nodes: dict[str, list[nodes.Text]] = {}


def _parse_duration(value: str) -> timedelta:
    """Parse the timeline's signed H:MM duration format."""
    sign = -1 if value.startswith("-") else 1
    hours_text, minutes_text = value.removeprefix("-").split(":", maxsplit=1)
    return sign * timedelta(hours=int(hours_text), minutes=int(minutes_text))


def _role_error(role: SphinxRole, message: str) -> RoleResult:
    system_message = role.inliner.reporter.error(message, line=role.lineno)
    problematic = role.inliner.problematic(role.rawtext, role.rawtext, system_message)
    return [problematic], [system_message]


def _require_active_timeline() -> str:
    if active_timeline_id is None:
        raise ValueError("timeline role used before timeline-header")
    return active_timeline_id


def _timeline_check(role: SphinxRole, comparator: str, time: str) -> RoleResult:
    try:
        timeline_id = _require_active_timeline()
    except ValueError as exc:
        return _role_error(role, str(exc))
    if role.env.app.builder.name == "markdown":
        node: nodes.Node = nodes.strong("", time)
    else:
        source = (
            f'<span class="{escape(timeline_id, quote=True)} check" '
            f'data-comparator="{comparator}">{escape(time)}</span>'
        )
        node = nodes.raw("", source, format="html")
    return [node], []


class TimelineHeaderRole(SphinxRole):
    def run(self) -> RoleResult:
        global active_timeline_id
        try:
            timeline_id, start = self.text.split(maxsplit=1)
            start_time = datetime.strptime(start, "%H:%M")
        except ValueError:
            return _role_error(self, "expected 'ID HH:MM' for timeline-header")

        active_timeline_id = timeline_id
        timelines[timeline_id] = start_time
        timeline_time_nodes[timeline_id] = []

        if self.env.app.builder.name == "markdown":
            node: nodes.Node = nodes.strong("", start)
        else:
            source = (
                '<span class="editable">'
                f'<input type="text" id="{escape(timeline_id, quote=True)}" '
                f'class="timeline-header time-editor" value="{escape(start, quote=True)}" '
                'autocomplete="off"/></span>'
            )
            node = nodes.raw("", source, format="html")
        return [node], []


class TimelineOffsetRole(SphinxRole):
    def run(self) -> RoleResult:
        try:
            timeline_id = _require_active_timeline()
        except ValueError as exc:
            return _role_error(self, str(exc))
        duration = self.text
        try:
            duration_delta = _parse_duration(duration)
        except ValueError:
            return _role_error(self, "expected a duration in signed H:MM format")

        if duration_delta < timedelta():
            time = timelines[timeline_id] - abs(duration_delta)
            new_nodes: list[nodes.Text] = []
            for node in timeline_time_nodes[timeline_id]:
                that_time = datetime.strptime(node.astext(), "%H:%M")
                new_node = nodes.Text((that_time + duration_delta).strftime("%H:%M"))
                if node.parent is not None:
                    node.parent.replace(node, new_node)
                new_nodes.append(new_node)
            timeline_time_nodes[timeline_id] = new_nodes
        else:
            time = timelines[timeline_id]
            timelines[timeline_id] += duration_delta

        if self.env.app.builder.name == "markdown":
            time_node = nodes.Text(f"{time.strftime('%H:%M')}")
            duration_node = nodes.Text(f" (+{duration.strip('-')})")

            timeline_time_nodes[timeline_id].append(time_node)
            return [time_node, duration_node], []
        source = (
            f'<span class="{escape(timeline_id, quote=True)}" '
            f'data-duration="{escape(duration, quote=True)}">'
            f'{time.strftime("%H:%M")} (+{escape(duration.removeprefix("-"))})</span>'
        )
        node = nodes.raw("", source, format="html")
        return [node], []


class TimelineCheck(SphinxRole):
    def run(self) -> RoleResult:
        try:
            comparator, time = self.text.split(maxsplit=1)
        except ValueError:
            return _role_error(self, "expected 'COMPARATOR HH:MM' for timeline-check")
        if comparator not in {"<", ">"}:
            return _role_error(self, "timeline comparator must be '<' or '>'")
        return _timeline_check(self, comparator, time)


class TimelineStart(SphinxRole):
    def run(self) -> RoleResult:
        return _timeline_check(self, ">", self.text)


class TimelineEnd(SphinxRole):
    def run(self) -> RoleResult:
        return _timeline_check(self, "<", self.text)


class InlineHeaderRole(SphinxRole):
    def run(self) -> RoleResult:
        if ";" in self.text:
            categories_text, label_text = self.text.rsplit(";", maxsplit=1)
            categories = [part.strip() for part in categories_text.split("|")]
            label_text = label_text.strip()
            if not label_text or any(not category for category in categories):
                return _role_error(
                    self, "expected 'Category | Category; Label' for header"
                )
        else:
            categories = []
            label_text = self.text.strip()

        if "<" in label_text or ">" in label_text:
            match = re.fullmatch(r"(.+?)\s*<([^<>]+)>", label_text)
            if not match:
                return _role_error(self, "expected 'Display <Canonical>' for header")
            display_text = match.group(1).strip()
            canonical_text = match.group(2).strip()
        else:
            display_text = label_text
            canonical_text = label_text

        if not display_text or not canonical_text:
            return _role_error(self, "header cannot be empty")

        index_paths = [f"{category}; {canonical_text}" for category in categories]

        if self.env.app.builder.name == "markdown":
            node: nodes.Node = nodes.strong("", display_text)
            result: list[nodes.Node] = [node]
        else:
            target_id = f"inline-{canonical_text.lower().replace(' ', '-')}"
            node = nodes.target(
                display_text, display_text, ids=[target_id], classes=["inline-header"]
            )

            entry_names = dict.fromkeys([canonical_text, *index_paths])
            entries = [("single", name, target_id, "", None) for name in entry_names]
            index_node = addnodes.index(entries=entries)
            self.set_source_info(index_node)
            result = [index_node, node]

            # TocTreeCollector only recognizes structural section/title nodes. Insert a
            # temporary section so an inline role can participate in the page TOC; the
            # build-finished hook removes it from rendered HTML.
            section_node = nodes.section(
                "", ids=[target_id], classes=["visually-hidden", "remove-me"]
            )
            title_node = nodes.title(canonical_text, canonical_text)
            section_node += title_node

            # Roles are parsed inside paragraphs, where a section is invalid. Attach the
            # synthetic section to the nearest real section instead.
            parent: nodes.Element | None = self.inliner.parent
            while parent is not None and not isinstance(parent, nodes.section):
                parent = parent.parent

            if parent is not None:
                parent.append(section_node)
            else:
                self.inliner.document.append(section_node)

        return result, []


class MyMapRole(SphinxRole):
    def run(self) -> RoleResult:
        parts = self.text.split()

        map_id = parts[0] if len(parts) > 0 else ""
        lat = parts[1] if len(parts) > 1 else "0"
        lon = parts[2] if len(parts) > 2 else "0"
        z = parts[3] if len(parts) > 3 else "10"

        if self.env.app.builder.name == "markdown":
            viewer_url = (
                f"https://www.google.com/maps/d/viewer?mid={map_id}"
                f"&ll={lat},{lon}&z={z}"
            )
            return [nodes.reference("", "Mapa (Google My Maps)", refuri=viewer_url)], []

        safe_map_id = escape(map_id, quote=True)
        safe_lat = escape(lat, quote=True)
        safe_lon = escape(lon, quote=True)
        safe_zoom = escape(z, quote=True)
        embed_url = (
            f"https://www.google.com/maps/d/embed?mid={safe_map_id}"
            f"&amp;ll={safe_lat},{safe_lon}&amp;z={safe_zoom}"
        )
        viewer_url = (
            f"https://www.google.com/maps/d/viewer?mid={safe_map_id}"
            f"&amp;ll={safe_lat},{safe_lon}&amp;z={safe_zoom}"
        )

        html_content = f"""
        <div class="my-map-container">
          <div class="my-map-wrapper">
            <iframe class="my-map-iframe" src="{embed_url}"></iframe>
            <div class="my-map-links">
                <a href="{viewer_url}" target="_blank" class="my-map-link muted-link"></a>
                <button type="button" class="my-map-refresh-btn my-map-link muted-link">Odśwież</button>
            </div>
          </div>
        </div>
        """

        node: nodes.Node = nodes.raw("", html_content, format="html")
        return [node], []


def apply_myst_substitutions(app: Sphinx, path: str) -> str:
    """Helper to apply substitutions from conf.py to a path string."""
    config = app.config
    myst_subs = getattr(config, "myst_substitutions", {})

    new_path = unquote(path)

    for key, value in myst_subs.items():
        if not isinstance(key, str) or not isinstance(value, str):
            continue
        pattern = r"\{\{\s*" + re.escape(key) + r"\s*\}\}"
        new_path = re.sub(pattern, value, new_path)
        if value in new_path:
            is_absolute_variable = value.startswith("/") or value.startswith("http")
            if is_absolute_variable:
                idx = new_path.find(value)
                new_path = new_path[idx:]

    return new_path


def _markdown_link_uri(uri: str) -> str:
    """Remove browser text directives and escape Markdown link delimiters."""
    parts = urlsplit(uri)
    fragment = parts.fragment.split(":~:", maxsplit=1)[0]
    normalized = urlunsplit(parts._replace(fragment=fragment))
    return quote(normalized, safe=":/?#[]@!$&'*+,;=%~_-")


def process_nodes(app: Sphinx, doctree: nodes.document) -> None:
    for node in doctree.findall(nodes.image):
        if "uri" in node:
            original_uri = str(node["uri"])
            new_uri = apply_myst_substitutions(app, original_uri)
            node["uri"] = new_uri

    if app.builder.name == "markdown":
        # The Markdown writer has no figure/caption visitors. Flatten figures into
        # ordinary blocks so captions, legends, and their inline markup survive.
        for node in list(doctree.findall(nodes.caption)):
            node.replace_self(nodes.paragraph("", "", *node.children))
        for node in list(doctree.findall(nodes.legend)):
            node.replace_self(list(node.children))
        for node in list(doctree.findall(nodes.figure)):
            node.replace_self(list(node.children))

        for node in list(doctree.findall(nodes.image)):
            node["uri"] = _markdown_link_uri(str(node["uri"]))
            if not isinstance(node.parent, nodes.TextElement):
                paragraph = nodes.paragraph()
                node.replace_self(paragraph)
                paragraph += node

        for node in doctree.findall(nodes.reference):
            if "refuri" in node:
                node["refuri"] = _markdown_link_uri(str(node["refuri"]))
                if not node.children:
                    url = urlparse(str(node["refuri"])).netloc
                    node += nodes.Text(url)


def modify_html(app: Sphinx, exception: Exception | None) -> None:
    if exception is not None or app.builder.format != "html":
        return

    outdir = pathlib.Path(app.outdir)
    for file_path in outdir.rglob("*.html"):
        content = file_path.read_text(encoding="utf-8")
        soup = BeautifulSoup(content, "html.parser")
        for div in soup.find_all("section", class_="remove-me"):
            div.decompose()
        file_path.write_text(str(soup), encoding="utf-8")


def setup(app: Sphinx) -> ExtensionMetadata:
    app.add_role("timeline-header", TimelineHeaderRole())
    app.add_role("timeline-duration", TimelineOffsetRole())
    app.add_role("timeline-check", TimelineCheck())
    app.add_role("timeline-start", TimelineStart())
    app.add_role("timeline-end", TimelineEnd())
    app.add_role("header", InlineHeaderRole())
    app.add_role("my-map", MyMapRole())

    app.connect("doctree-read", process_nodes, priority=1)
    app.connect("build-finished", modify_html)

    return {
        "version": "0.1",
        "parallel_read_safe": False,
        "parallel_write_safe": False,
    }
