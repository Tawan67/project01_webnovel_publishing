"""Chapter HTML sanitising (req_004, req_028 A05). The same function feeds preview and storage,
so the preview is exactly what readers will see."""

import nh3

ALLOWED_TAGS = {"p", "br", "strong", "em", "u", "h2", "h3", "blockquote", "hr", "img"}
ALLOWED_ATTRIBUTES = {"img": {"src", "alt", "data-image-id"}}
OWN_IMAGE_PREFIX = "/media/chapters/"  # images uploaded to this site (req_010, Phase 2)
CONTENT_MAX_LENGTH = 200_000


def _only_own_images(element, attribute, value):
    # nh3 keeps relative URLs such as "//evil.example/x.png"; allow only our own image path.
    if element == "img" and attribute == "src" and not value.startswith(OWN_IMAGE_PREFIX):
        return None
    return value


def sanitize_chapter_html(html):
    return nh3.clean(
        html,
        tags=ALLOWED_TAGS,
        attributes=ALLOWED_ATTRIBUTES,
        attribute_filter=_only_own_images,
        url_schemes=set(),  # no absolute URLs at all
        strip_comments=True,
        link_rel=None,
    ).strip()
