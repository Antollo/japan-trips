from __future__ import annotations
from typing import cast, List
import re
from urllib.parse import unquote, urlparse
import pandas as pd
import pathlib
from bs4 import BeautifulSoup

from docutils import nodes
from docutils.nodes import Node
from docutils.parsers.rst.directives import images

from sphinx.application import Sphinx
from sphinx.util.docutils import SphinxRole
from sphinx.util.typing import ExtensionMetadata
from sphinx.util import logging


logger = logging.getLogger(__name__)

id = None
timelines = dict()
timeline_time_nodes = dict()


class TimelineHeaderRole(SphinxRole):
    def run(self) -> tuple[list[nodes.Node], list[nodes.system_message]]:
        global id, timelines
        id, start = self.text.split(" ")

        timelines[id] = pd.to_datetime(start)
        timeline_time_nodes[id] = []

        if self.env.app.builder.name == "markdown":
            node = nodes.strong()
            node += nodes.Text(start)
        else:
            source = f'<span class="editable"><input type="text" id="{id}" class="timeline-header time-editor" value="{start}" autocomplete="off"/></span>'
            node = nodes.raw(source, source, format="html")
        return [node], []


class TimelineOffsetRole(SphinxRole):
    def run(self) -> tuple[list[nodes.Node], list[nodes.system_message]]:
        global id
        duration = self.text

        duration_delta = pd.Timedelta(duration + ":00")

        if duration_delta.value < 0:
            time = timelines[id] - abs(duration_delta)
            new_nodes = []
            for node in timeline_time_nodes[id]:
                that_time = pd.to_datetime(node.astext())
                new_node = nodes.Text((that_time + duration_delta).strftime("%H:%M"))
                node.parent.replace(node, new_node)
                new_nodes.append(new_node)
            timeline_time_nodes[id] = new_nodes
        else:
            time = timelines[id]
            timelines[id] = timelines[id] + abs(duration_delta)

        if self.env.app.builder.name == "markdown":
            time_node = nodes.Text(f"{time.strftime('%H:%M')}")
            duration_node = nodes.Text(f" (+{duration.strip('-')})")

            timeline_time_nodes[id].append(time_node)
            return [time_node, duration_node], []
        else:
            source = f'<span class="{id}" duration="{duration}">({duration})"</span>'
            node = nodes.raw(source, source, format="html")
        return [node], []


class TimelineCheck(SphinxRole):
    def run(self) -> tuple[list[nodes.Node], list[nodes.system_message]]:
        global id
        cmp, time = self.text.split(" ")

        if self.env.app.builder.name == "markdown":
            node = nodes.strong()
            node += nodes.Text(time)
        else:
            source = f'<span class="{id} check" cmp="{cmp}">{time}</span>'
            node = nodes.raw(source, source, format="html")

        return [node], []


class TimelineStart(SphinxRole):
    def run(self) -> tuple[list[nodes.Node], list[nodes.system_message]]:
        rst_string = f"{{timeline-check}}`> {self.text}`"
        parsed_nodes, messages = self.inliner.parse(
            rst_string, self.lineno, {}, self.inliner.parent
        )
        return parsed_nodes, messages


class TimelineEnd(SphinxRole):
    def run(self) -> tuple[list[nodes.Node], list[nodes.system_message]]:
        rst_string = f"{{timeline-check}}`< {self.text}`"
        parsed_nodes, messages = self.inliner.parse(
            rst_string, self.lineno, {}, self.inliner.parent
        )
        return parsed_nodes, messages


class InlineHeaderRole(SphinxRole):
    def run(self):
        text = self.text

        if self.env.app.builder.name == "markdown":
            node = nodes.strong()
            node += nodes.Text(text)
        else:
            target_id = f"inline-{text.lower().replace(' ', '-')}"
            node = nodes.target(text, text, ids=[target_id], classes=["inline-header"])

            # Hackery Part 1: We build a fake section + title
            # Sphinx's TocTreeCollector looks for `nodes.section` + `nodes.title` to build TOCs.
            # We give the section Furo's 'visually-hidden' class (or standard hidden class)
            # so it doesn't render an ugly redundant Header tag in the actual content.
            # Note: We bind the section to the SAME target_id as the inline anchor!
            section_node = nodes.section(
                "", ids=[target_id], classes=["visually-hidden", "remove-me"]
            )
            title_node = nodes.title(text, text)
            section_node += title_node

            # Hackery Part 2: Walk up the docutils tree to find the nearest valid structural parent
            # Roles are executed inside inline scopes (e.g. paragraphs).
            # We bypass the parser restrictions by dynamically injecting the section node
            # directly into the parent section during parse time.
            parent = self.inliner.parent
            while parent is not None and not isinstance(parent, nodes.section):
                parent = parent.parent

            if parent is not None:
                parent.append(section_node)
            else:
                self.inliner.document.append(section_node)

        return [node], []


class MyMapRole(SphinxRole):
    def run(self):
        if self.env.app.builder.name == "markdown":
            return [], []

        parts = self.text.split()

        map_id = parts[0] if len(parts) > 0 else ""
        lat = parts[1] if len(parts) > 1 else "0"
        lon = parts[2] if len(parts) > 2 else "0"
        z = parts[3] if len(parts) > 3 else "10"

        embed_url = (
            f"https://www.google.com/maps/d/embed?mid={map_id}&ll={lat},{lon}&z={z}"
        )
        viewer_url = (
            f"https://www.google.com/maps/d/viewer?mid={map_id}&ll={lat},{lon}&z={z}"
        )

        html_content = f"""
        <div class="my-map-container">
          <div class="my-map-wrapper">
            <iframe class="my-map-iframe" src="{embed_url}"></iframe>
            <div class="my-map-links">
                <a href="{viewer_url}" target="_blank" class="my-map-link muted-link"></a>
                <a class="my-map-refresh-btn my-map-link muted-link">Odśwież</a>
            </div>
          </div>
        </div>
        """

        node = nodes.raw("", html_content, format="html")
        return [node], []


class CustomFigure(images.Figure):
    def run(self) -> List[Node]:
        if self.env.app.builder.name == "markdown":
            return []

        env = self.state.document.settings.env
        config = env.config
        myst_subs = getattr(config, "myst_substitutions", {})

        name = self.options.pop("name", None)
        path = self.arguments[0]

        for key, value in myst_subs.items():
            if not isinstance(value, str):
                continue
            pattern = r"\{\{\s*" + re.escape(key) + r"\s*\}\}"
            path = re.sub(pattern, value, path)

        self.arguments[0] = path

        result = super().run()
        if len(result) == 2 or isinstance(result[0], nodes.system_message):
            return result

        assert len(result) == 1
        figure_node = cast(nodes.figure, result[0])
        if name:
            self.options["name"] = name
            self.add_name(figure_node)

        if figure_node.line is None and len(figure_node) == 2:
            caption = cast(nodes.caption, figure_node[1])
            figure_node.line = caption.line

        return [figure_node]


def apply_myst_substitutions(app, path: str) -> str:
    """Helper to apply substitutions from conf.py to a path string."""
    config = app.config
    myst_subs = getattr(config, "myst_substitutions", {})

    path = unquote(path)

    for key, value in myst_subs.items():
        if not isinstance(value, str):
            continue
        pattern = r"\{\{\s*" + re.escape(key) + r"\s*\}\}"
        new_path = re.sub(pattern, value, path)
        if value in new_path:
            is_absolute_variable = value.startswith("/") or value.startswith("http")
            if is_absolute_variable:
                idx = new_path.find(value)
                new_path = new_path[idx:]
            # logger.info(f"[Sub] Replaced '{{{{ {key} }}}}' in '{path}' -> '{new_path}'")

    return new_path


def process_nodes(app, doctree):
    for node in doctree.findall(nodes.image):
        if "uri" in node:
            original_uri = node["uri"]
            new_uri = apply_myst_substitutions(app, original_uri)
            node["uri"] = new_uri

    if app.builder.name == "markdown":
        for node in doctree.findall(nodes.reference):
            if "refuri" in node and not node.children:
                url = node["refuri"]
                url = urlparse(url).netloc
                node += nodes.Text(url)

        for node in list(doctree.findall(nodes.image)):
            node.parent.remove(node)

        for node in list(doctree.findall(nodes.figure)):
            node.parent.remove(node)


def modify_html(app: Sphinx, exception):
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

    # directives.register_directive("figure", CustomFigure)

    app.connect("doctree-read", process_nodes, priority=1)
    app.connect("build-finished", modify_html)

    return {
        "version": "0.1",
        "parallel_read_safe": False,
        "parallel_write_safe": False,
    }
