import unicodedata

from django.core.validators import URLValidator
from django.db import transaction
from django.db.models import Q
from rest_framework import serializers

from accounts.serializers import UserPublicSerializer
from chapters.services import published_chapters
from social.services import is_liked

from .models import RESTORE_WINDOW, Novel, NovelStatus, NovelType, RelatedLink, Tag
from .search import QUERY_MAX_LENGTH, query_words

TRANSLATED_ONLY_FIELDS = ["original_title", "original_language", "translator"]
SYNOPSIS_MAX_LENGTH = 5000
RELATED_LINKS_MAX = 10


class TagSerializer(serializers.ModelSerializer):
    class Meta:
        model = Tag
        fields = ["id", "name", "slug"]


def tag_slug(name):
    """Lower-case words joined by "-". Unlike Django's slugify it keeps Thai vowel and tone marks."""
    def keep(char):
        return char.isalnum() or unicodedata.category(char).startswith("M")

    words = "".join(c if keep(c) else " " for c in name.lower()).split()
    return "-".join(words)


class TagCreateSerializer(serializers.ModelSerializer):
    """POST /admin/tags/ (req_020): the name is trimmed and lower-cased; the slug is made from it."""

    class Meta:
        model = Tag
        fields = ["id", "name", "slug"]
        read_only_fields = ["id", "slug"]
        extra_kwargs = {"name": {"validators": []}}  # duplicates are checked below, case-insensitively

    def validate_name(self, name):
        name = " ".join(name.split()).lower()
        if not tag_slug(name):
            raise serializers.ValidationError("Use letters or numbers.")
        if Tag.objects.filter(Q(name=name) | Q(slug=tag_slug(name))).exists():
            raise serializers.ValidationError("A tag with this name already exists.")
        return name

    def create(self, data):
        return Tag.objects.create(name=data["name"], slug=tag_slug(data["name"]))


class RelatedLinkSerializer(serializers.ModelSerializer):
    # DRF drops the model's URLValidator and uses its own (which allows ftp://), so restrict here too.
    url = serializers.URLField(max_length=500, validators=[URLValidator(schemes=["http", "https"])])

    class Meta:
        model = RelatedLink
        fields = ["id", "label", "url"]


class NovelCardSerializer(serializers.ModelSerializer):
    """`NovelCard` in API_SPEC.md (lists, Home)."""

    writer = UserPublicSerializer(read_only=True)
    cover_url = serializers.CharField(read_only=True)
    tags = TagSerializer(many=True, read_only=True)

    class Meta:
        model = Novel
        fields = ["id", "title", "cover_url", "author_name", "writer", "type", "status", "rating", "tags",
                  "total_reads", "total_likes", "last_published_at"]
        read_only_fields = fields


class MyNovelSerializer(NovelCardSerializer):
    """NovelCard + draft / scheduled chapter counts, for the writer dashboard (req_017).
    The view passes `counts` = {novel_id: (drafts, scheduled)} in the context."""

    draft_count = serializers.SerializerMethodField()
    scheduled_count = serializers.SerializerMethodField()

    class Meta(NovelCardSerializer.Meta):
        fields = NovelCardSerializer.Meta.fields + ["draft_count", "scheduled_count"]
        read_only_fields = fields

    def get_draft_count(self, novel):
        return self.context.get("counts", {}).get(novel.id, (0, 0))[0]

    def get_scheduled_count(self, novel):
        return self.context.get("counts", {}).get(novel.id, (0, 0))[1]


class DeletedNovelSerializer(MyNovelSerializer):
    """A novel in the dashboard's "Recently deleted" list (req_029)."""

    restore_until = serializers.SerializerMethodField()

    class Meta(MyNovelSerializer.Meta):
        fields = MyNovelSerializer.Meta.fields + ["deleted_at", "restore_until"]
        read_only_fields = fields

    def get_restore_until(self, novel):
        return serializers.DateTimeField().to_representation(novel.deleted_at + RESTORE_WINDOW)


class NovelDetailSerializer(serializers.ModelSerializer):
    """`NovelDetail` in API_SPEC.md; also the body of POST / PATCH /novels/."""

    writer = UserPublicSerializer(read_only=True)
    cover_url = serializers.CharField(read_only=True)
    tags = TagSerializer(many=True, read_only=True)
    tag_ids = serializers.PrimaryKeyRelatedField(
        queryset=Tag.objects.all(), many=True, write_only=True, required=False, source="tags"
    )
    related_links = RelatedLinkSerializer(many=True, required=False, max_length=RELATED_LINKS_MAX)
    synopsis = serializers.CharField(required=False, allow_blank=True, max_length=SYNOPSIS_MAX_LENGTH)
    chapter_count = serializers.SerializerMethodField()
    tags_changed_at = serializers.SerializerMethodField()
    next_tag_change_at = serializers.SerializerMethodField()
    is_liked = serializers.SerializerMethodField()
    is_owner = serializers.SerializerMethodField()

    class Meta:
        model = Novel
        fields = [
            # NovelCard
            "id", "title", "cover_url", "author_name", "writer", "type", "status", "rating", "tags",
            "total_reads", "total_likes", "last_published_at",
            # NovelDetail
            "synopsis", "illustrator", "original_title", "original_language", "translator",
            "related_links", "chapter_count", "tags_changed_at", "next_tag_change_at",
            "is_liked", "is_owner", "created_at", "updated_at",
            # write only
            "tag_ids",
        ]
        read_only_fields = ["total_reads", "total_likes", "last_published_at", "created_at", "updated_at"]

    # --- read ---

    def _user(self):
        request = self.context.get("request")
        return request.user if request else None

    def _is_owner(self, novel):
        user = self._user()
        return bool(user and user.is_authenticated and novel.writer_id == user.id)

    def get_chapter_count(self, novel):
        return published_chapters(novel).count()

    def get_tags_changed_at(self, novel):
        if not self._is_owner(novel) or novel.tags_changed_at is None:
            return None
        return serializers.DateTimeField().to_representation(novel.tags_changed_at)

    def get_next_tag_change_at(self, novel):
        next_at = novel.next_tag_change_at()
        if not self._is_owner(novel) or next_at is None:
            return None
        return serializers.DateTimeField().to_representation(next_at)

    def get_is_liked(self, novel):
        return is_liked(self._user(), novel)

    def get_is_owner(self, novel):
        return self._is_owner(novel)

    # --- write ---

    def validate(self, attrs):
        if self.instance is not None and "tag_ids" in self.initial_data:
            raise serializers.ValidationError({"tag_ids": ["Use PUT /novels/{id}/tags/ to change tags."]})

        novel_type = attrs.get("type", getattr(self.instance, "type", None))
        if novel_type == NovelType.ORIGINAL:
            sent = [f for f in TRANSLATED_ONLY_FIELDS if attrs.get(f)]
            if sent:
                raise serializers.ValidationError(
                    {f: ["Only allowed when type is TRANSLATED."] for f in sent}
                )
            for field in TRANSLATED_ONLY_FIELDS:
                attrs[field] = None
        elif novel_type == NovelType.TRANSLATED:
            translator = attrs.get("translator", getattr(self.instance, "translator", None))
            if not translator:
                writer = self.instance.writer if self.instance else self._user()
                attrs["translator"] = writer.display_name
        return attrs

    @transaction.atomic
    def create(self, validated_data):
        links = validated_data.pop("related_links", [])
        tags = validated_data.pop("tags", [])
        novel = Novel.objects.create(**validated_data)
        novel.tags.set(tags)  # tags chosen at creation do not start the cooldown
        RelatedLink.objects.bulk_create(RelatedLink(novel=novel, **link) for link in links)
        return novel

    @transaction.atomic
    def update(self, novel, validated_data):
        links = validated_data.pop("related_links", None)
        novel = super().update(novel, validated_data)
        if links is not None:  # sent → replaces the whole list
            novel.related_links.all().delete()
            RelatedLink.objects.bulk_create(RelatedLink(novel=novel, **link) for link in links)
        return novel


class NovelTagsSerializer(serializers.Serializer):
    """PUT /novels/{id}/tags/ (req_020): the full new set of tag ids, from the admin-managed list."""

    tag_ids = serializers.PrimaryKeyRelatedField(queryset=Tag.objects.all(), many=True, allow_empty=True)


class NovelListQuerySerializer(serializers.Serializer):
    """Query params of GET /novels/: filters (req_020) and title search `q` (req_015)."""

    q = serializers.CharField(required=False, allow_blank=True, trim_whitespace=True, max_length=QUERY_MAX_LENGTH)
    tags = serializers.CharField(required=False, allow_blank=True)
    writer = serializers.IntegerField(required=False, min_value=1)
    type = serializers.ChoiceField(choices=NovelType.choices, required=False)
    status = serializers.ChoiceField(choices=NovelStatus.choices, required=False)
    sort = serializers.ChoiceField(choices=["relevance", "recent", "likes", "reads"], required=False)

    def validate_tags(self, value):
        slugs = [s.strip() for s in value.split(",") if s.strip()]
        if len(slugs) > 10:
            raise serializers.ValidationError("At most 10 tags.")
        return slugs

    def validate(self, attrs):
        # A query with no words (empty, only spaces or punctuation) means "no search".
        words = query_words(attrs.pop("q", ""))
        if words:
            attrs["words"] = words
        sort = attrs.get("sort")
        if sort == "relevance" and not words:
            raise serializers.ValidationError({"sort": ["relevance needs a search query (q)."]})
        attrs["sort"] = sort or ("relevance" if words else "recent")
        return attrs
