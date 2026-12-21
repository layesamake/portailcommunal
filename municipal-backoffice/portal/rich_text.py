import re
from urllib.parse import urlsplit

import nh3
from django import forms
from django.utils.html import escape, linebreaks, strip_tags
from html import unescape
from django.utils.safestring import mark_safe

RICH_MARKER = "<!--municipal-rich-->"
FORMATTING_CLASSES = {"ql-align-center", "ql-align-right", "ql-align-justify"}


def filter_attribute(tag, name, value):
    if name == "class":
        return " ".join(token for token in value.split() if token in FORMATTING_CLASSES) or None
    if name == "src":
        if tag == "img" and re.fullmatch(r"/publications/medias/[0-9a-fA-F-]{36}/", value):
            return value
        try:
            url = urlsplit(value)
        except ValueError:
            return None
        if url.scheme != "https" or not url.hostname or url.username or url.password:
            return None
        if tag == "iframe":
            if url.netloc == "www.youtube-nocookie.com" and re.fullmatch(r"/embed/[A-Za-z0-9_-]{11}", url.path):
                return "https://" + url.netloc + url.path
            if url.netloc == "player.vimeo.com" and re.fullmatch(r"/video/[0-9]+", url.path):
                return "https://" + url.netloc + url.path
            return None
        return value
    return value


def sanitize_html(value):
    return nh3.clean(value, tags={"p", "br", "strong", "b", "em", "i", "u", "s", "strike",
        "h2", "h3", "h4", "ul", "ol", "li", "blockquote", "pre", "code", "a", "img", "iframe", "span"},
        clean_content_tags={"script", "style", "object", "embed", "form", "svg", "math"},
        attributes={"a": {"href"}, "img": {"src", "alt"}, "iframe": {"src", "title", "allowfullscreen"},
            "p": {"class"}, "h2": {"class"}, "h3": {"class"}, "h4": {"class"}},
        attribute_filter=filter_attribute, url_schemes={"https", "http", "mailto", "tel"},
        link_rel="noopener noreferrer")


def is_rich(value):
    return isinstance(value, str) and value.startswith(RICH_MARKER)


def clean_rich(value):
    if not is_rich(value):
        return value
    cleaned = sanitize_html(value[len(RICH_MARKER):])
    if cleaned.strip() in ("", "<p><br></p>", "<p></p>"):
        return ""
    return RICH_MARKER + cleaned


def display_rich(value):
    if is_rich(value):
        return mark_safe(sanitize_html(value[len(RICH_MARKER):]))
    return mark_safe(linebreaks(escape(value or "")))


def rich_api_value(value):
    if not is_rich(value):
        return {"value": value}
    safe_html = sanitize_html(value[len(RICH_MARKER):])
    return {"value": unescape(strip_tags(safe_html)), "html": safe_html}


class RichTextWidget(forms.Textarea):
    def __init__(self, attrs=None):
        super().__init__({"class": "municipal-rich-input", **(attrs or {})})

    def format_value(self, value):
        return super().format_value(clean_rich(value) if is_rich(value) else value)

    class Media:
        css = {"all": ("portal/editor/quill.snow.css", "portal/editor/municipal-editor.css")}
        js = ("portal/editor/quill.js", "portal/editor/municipal-editor.js")


class RichTextFormField(forms.CharField):
    widget = RichTextWidget

    def to_python(self, value):
        return clean_rich(super().to_python(value))
