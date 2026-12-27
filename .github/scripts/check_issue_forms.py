#!/usr/bin/env python3
"""Check the issue templates in .github/ISSUE_TEMPLATE.

GitHub drops a broken issue form from the issue chooser without telling anyone,
for every repository in the organisation. This script fails loudly instead.

It checks:
  * every *.yml / *.yaml form parses and follows GitHub's issue form schema
    (name, description, body; known top-level keys; known body element types,
    each with the attributes it needs; unique ids);
  * config.yml has only the keys GitHub reads, with the right types;
  * every *.md template has YAML front matter with name and about;
  * every `type:` is one of the organisation's issue types;
  * no two templates share a name.

Usage: check_issue_forms.py [ISSUE_TEMPLATE directory]
Exit status 0 when every file passes, 1 otherwise.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

import yaml

# The organisation's issue types. A template naming any other type is dropped.
ISSUE_TYPES = {"Task", "Bug", "Feature", "Initiative", "Epic"}

FORM_KEYS_REQUIRED = {"name", "description", "body"}
FORM_KEYS_ALLOWED = FORM_KEYS_REQUIRED | {"assignees", "labels", "title", "type", "projects"}
MD_KEYS_REQUIRED = {"name", "about"}
MD_KEYS_ALLOWED = MD_KEYS_REQUIRED | {"title", "labels", "assignees", "type", "projects"}
CONFIG_KEYS_ALLOWED = {"blank_issues_enabled", "contact_links"}
CONTACT_LINK_KEYS = {"name", "url", "about"}

ELEMENT_ATTRIBUTES = {
    "markdown": ({"value"}, {"value"}),
    "textarea": ({"label"}, {"label", "description", "placeholder", "value", "render"}),
    "input": ({"label"}, {"label", "description", "placeholder", "value"}),
    "dropdown": ({"label", "options"}, {"label", "description", "multiple", "options", "default"}),
    "checkboxes": ({"label", "options"}, {"label", "description", "options"}),
    "upload": ({"label"}, {"label", "description"}),
}
BROKEN = object()  # returned by Checker.load when the YAML does not parse
ID_PATTERN = re.compile(r"^[A-Za-z0-9_-]+$")


class Checker:
    def __init__(self) -> None:
        self.errors: list[str] = []
        self.names: dict[str, Path] = {}

    def err(self, path: Path, message: str) -> None:
        self.errors.append(f"{path}: {message}")

    def nonempty_str(self, value: object) -> bool:
        return isinstance(value, str) and value.strip() != ""

    def check_string_list(self, path: Path, key: str, value: object) -> None:
        if isinstance(value, str):
            return
        if not isinstance(value, list) or not all(self.nonempty_str(v) for v in value):
            self.err(path, f"'{key}' must be a string or a list of strings")

    def check_common(self, path: Path, data: dict) -> None:
        name = data.get("name")
        if self.nonempty_str(name):
            if name in self.names:
                self.err(path, f"name '{name}' is also used by {self.names[name]}")
            else:
                self.names[name] = path
        if "type" in data and data["type"] not in ISSUE_TYPES:
            self.err(path, f"type '{data['type']}' is not one of the organisation's issue types: "
                           + ", ".join(sorted(ISSUE_TYPES)))
        for key in ("labels", "assignees", "projects"):
            if key in data:
                self.check_string_list(path, key, data[key])
        if "title" in data and not isinstance(data["title"], str):
            self.err(path, "'title' must be a string")

    def load(self, path: Path, text: str) -> object:
        try:
            return yaml.safe_load(text)
        except yaml.YAMLError as exc:
            self.err(path, f"is not valid YAML: {exc}")
            return BROKEN

    # Issue forms -----------------------------------------------------------
    def check_form(self, path: Path) -> None:
        data = self.load(path, path.read_text(encoding="utf-8"))
        if data is BROKEN:
            return
        if not isinstance(data, dict):
            self.err(path, "must be a YAML mapping")
            return
        for key in sorted(FORM_KEYS_REQUIRED - data.keys()):
            self.err(path, f"is missing the required key '{key}'")
        for key in sorted(data.keys() - FORM_KEYS_ALLOWED):
            self.err(path, f"has an unknown top-level key '{key}'")
        for key in ("name", "description"):
            if key in data and not self.nonempty_str(data[key]):
                self.err(path, f"'{key}' must be a non-empty string")
        self.check_common(path, data)
        body = data.get("body")
        if "body" in data:
            if not isinstance(body, list) or not body:
                self.err(path, "'body' must be a non-empty list")
                return
            self.check_body(path, body)

    def check_body(self, path: Path, body: list) -> None:
        ids: set[str] = set()
        labels: set[str] = set()
        has_input = False
        for index, element in enumerate(body, start=1):
            where = f"body item {index}"
            if not isinstance(element, dict):
                self.err(path, f"{where} must be a mapping")
                continue
            kind = element.get("type")
            if kind not in ELEMENT_ATTRIBUTES:
                self.err(path, f"{where} has type '{kind}'; expected one of "
                               + ", ".join(sorted(ELEMENT_ATTRIBUTES)))
                continue
            unknown = element.keys() - {"type", "id", "attributes", "validations"}
            for key in sorted(unknown):
                self.err(path, f"{where} ({kind}) has an unknown key '{key}'")
            if kind != "markdown":
                has_input = True
            if "id" in element:
                if kind == "markdown":
                    self.err(path, f"{where}: a markdown element cannot have an id")
                element_id = element["id"]
                if not isinstance(element_id, str) or not ID_PATTERN.match(element_id):
                    self.err(path, f"{where}: id '{element_id}' may only hold letters, digits, '-' and '_'")
                elif element_id in ids:
                    self.err(path, f"{where}: id '{element_id}' is used twice")
                else:
                    ids.add(element_id)
            if "validations" in element:
                if kind == "markdown":
                    self.err(path, f"{where}: a markdown element cannot have validations")
                elif not isinstance(element["validations"], dict) or \
                        element["validations"].keys() - {"required"} or \
                        not isinstance(element["validations"].get("required", False), bool):
                    self.err(path, f"{where}: validations may only hold 'required: true|false'")
            attributes = element.get("attributes")
            if not isinstance(attributes, dict):
                self.err(path, f"{where} ({kind}) needs an 'attributes' mapping")
                continue
            required, allowed = ELEMENT_ATTRIBUTES[kind]
            for key in sorted(required - attributes.keys()):
                self.err(path, f"{where} ({kind}) is missing attributes.{key}")
            for key in sorted(attributes.keys() - allowed):
                self.err(path, f"{where} ({kind}) has an unknown attribute '{key}'")
            if "label" in attributes:
                label = attributes["label"]
                if not self.nonempty_str(label):
                    self.err(path, f"{where} ({kind}): label must be a non-empty string")
                elif label in labels:
                    self.err(path, f"{where} ({kind}): label '{label}' is used twice")
                else:
                    labels.add(label)
            if kind == "markdown" and "value" in attributes and not self.nonempty_str(attributes["value"]):
                self.err(path, f"{where} (markdown): value must be a non-empty string")
            if "options" in attributes:
                self.check_options(path, where, kind, attributes)
        if not has_input:
            self.err(path, "'body' needs at least one element that is not markdown")

    def check_options(self, path: Path, where: str, kind: str, attributes: dict) -> None:
        options = attributes["options"]
        if not isinstance(options, list) or not options:
            self.err(path, f"{where} ({kind}): options must be a non-empty list")
            return
        if kind == "dropdown":
            if not all(self.nonempty_str(o) for o in options):
                self.err(path, f"{where} (dropdown): every option must be a non-empty string")
            elif len(set(options)) != len(options):
                self.err(path, f"{where} (dropdown): options must be unique")
            default = attributes.get("default")
            if default is not None and (not isinstance(default, int) or isinstance(default, bool)
                                        or not 0 <= default < len(options)):
                self.err(path, f"{where} (dropdown): default must be an index into options")
        else:
            for n, option in enumerate(options, start=1):
                if not isinstance(option, dict) or not self.nonempty_str(option.get("label")) or \
                        option.keys() - {"label", "required"}:
                    self.err(path, f"{where} (checkboxes): option {n} must be a mapping with a "
                                   "'label' and optionally 'required'")

    # config.yml ------------------------------------------------------------
    def check_config(self, path: Path) -> None:
        data = self.load(path, path.read_text(encoding="utf-8"))
        if data is BROKEN or data is None:  # an empty config.yml is allowed
            return
        if not isinstance(data, dict):
            self.err(path, "must be a YAML mapping")
            return
        for key in sorted(data.keys() - CONFIG_KEYS_ALLOWED):
            self.err(path, f"has an unknown key '{key}'")
        if "blank_issues_enabled" in data and not isinstance(data["blank_issues_enabled"], bool):
            self.err(path, "'blank_issues_enabled' must be true or false")
        links = data.get("contact_links", [])
        if not isinstance(links, list):
            self.err(path, "'contact_links' must be a list")
            return
        for n, link in enumerate(links, start=1):
            if not isinstance(link, dict):
                self.err(path, f"contact link {n} must be a mapping")
                continue
            for key in sorted(CONTACT_LINK_KEYS - link.keys()):
                self.err(path, f"contact link {n} is missing '{key}'")
            for key in sorted(link.keys() - CONTACT_LINK_KEYS):
                self.err(path, f"contact link {n} has an unknown key '{key}'")
            for key in CONTACT_LINK_KEYS & link.keys():
                if not self.nonempty_str(link[key]):
                    self.err(path, f"contact link {n}: '{key}' must be a non-empty string")
            url = link.get("url")
            if isinstance(url, str) and not re.match(r"^(https?://|mailto:)\S+$", url):
                self.err(path, f"contact link {n}: url '{url}' must start with https://, http:// or mailto:")

    # Markdown templates ----------------------------------------------------
    def check_markdown(self, path: Path) -> None:
        text = path.read_text(encoding="utf-8")
        match = re.match(r"^---[ \t]*\r?\n(.*?)\r?\n---[ \t]*(\r?\n|$)", text, re.DOTALL)
        if not match:
            self.err(path, "must start with YAML front matter between '---' lines")
            return
        data = self.load(path, match.group(1))
        if data is BROKEN:
            return
        if not isinstance(data, dict):
            self.err(path, "front matter must be a YAML mapping")
            return
        for key in sorted(MD_KEYS_REQUIRED - data.keys()):
            self.err(path, f"front matter is missing the required key '{key}'")
        for key in sorted(data.keys() - MD_KEYS_ALLOWED):
            self.err(path, f"front matter has an unknown key '{key}'")
        for key in ("name", "about"):
            if key in data and not self.nonempty_str(data[key]):
                self.err(path, f"front matter '{key}' must be a non-empty string")
        self.check_common(path, data)


def main(argv: list[str]) -> int:
    directory = Path(argv[1] if len(argv) > 1 else ".github/ISSUE_TEMPLATE")
    if not directory.is_dir():
        print(f"{directory}: no such directory", file=sys.stderr)
        return 1
    checker = Checker()
    checked = 0
    for path in sorted(directory.iterdir()):
        if not path.is_file():
            continue
        if path.name in ("config.yml", "config.yaml"):
            checker.check_config(path)
        elif path.suffix in (".yml", ".yaml"):
            checker.check_form(path)
        elif path.suffix == ".md":
            checker.check_markdown(path)
        else:
            checker.err(path, "is not a .yml, .yaml or .md file; GitHub ignores it")
        checked += 1
    for error in checker.errors:
        file, message = error.split(": ", 1)
        message = message.replace("%", "%25").replace("\r", "").replace("\n", "%0A")
        print(f"::error file={file}::{message}")
    if checker.errors:
        print(f"{len(checker.errors)} problem(s) in {checked} file(s).", file=sys.stderr)
        return 1
    print(f"All {checked} issue template file(s) are valid.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
