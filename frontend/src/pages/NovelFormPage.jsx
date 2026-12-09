import { useEffect, useState } from "react";
import { useNavigate, useParams } from "react-router";
import Button from "../components/Button.jsx";
import CoverEditor from "../components/CoverEditor.jsx";
import NovelTagsEditor from "../components/NovelTagsEditor.jsx";
import ErrorMessage from "../components/ErrorMessage.jsx";
import PageState from "../components/PageState.jsx";
import PageTitle from "../components/PageTitle.jsx";
import RequireWriter from "../components/RequireWriter.jsx";
import TagPicker from "../components/TagPicker.jsx";
import TextField from "../components/TextField.jsx";
import { useApi } from "../hooks/useApi.js";
import { createNovel, getNovel, getTags, updateNovel } from "../services/novels.js";

const MAX_LINKS = 10;
const EMPTY = {
  title: "", author_name: "", illustrator: "", synopsis: "",
  type: "ORIGINAL", status: "ONGOING", rating: "GENERAL",
  original_title: "", original_language: "", translator: "",
  related_links: [],
};
const TRANSLATED_ONLY = ["original_title", "original_language", "translator"];

function toForm(novel) {
  const form = { ...EMPTY };
  for (const key of Object.keys(EMPTY)) form[key] = novel[key] ?? EMPTY[key];
  form.related_links = novel.related_links.map(({ label, url }) => ({ label, url }));
  return form;
}

function toPayload(form, tagIds) {
  const payload = { ...form, related_links: form.related_links.filter((l) => l.url.trim()) };
  if (form.type === "ORIGINAL") TRANSLATED_ONLY.forEach((key) => delete payload[key]);
  else if (!payload.translator.trim()) delete payload.translator; // backend defaults it to the writer's name
  if (tagIds) payload.tag_ids = tagIds; // only when creating: an existing novel changes tags with PUT /tags/
  return payload;
}

function NovelForm() {
  const { novelId } = useParams();
  const isNew = !novelId;
  const navigate = useNavigate();
  const [form, setForm] = useState(isNew ? EMPTY : null);
  const [novel, setNovel] = useState(null);
  const [newTagIds, setNewTagIds] = useState([]);
  const tags = useApi(getTags, "tags");
  const [loadError, setLoadError] = useState(null);
  const [errors, setErrors] = useState({});
  const [submitError, setSubmitError] = useState(null);
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    if (isNew) return;
    getNovel(novelId)
      .then((novel) => {
        setForm(toForm(novel));
        setNovel(novel);
      })
      .catch(setLoadError);
  }, [isNew, novelId]);

  if (!form) return <PageState loading={!loadError} error={loadError} />;

  const set = (key) => (event) => setForm({ ...form, [key]: event.target.value });
  const setLink = (index, key, value) =>
    setForm({ ...form, related_links: form.related_links.map((l, i) => (i === index ? { ...l, [key]: value } : l)) });

  async function handleSubmit(event) {
    event.preventDefault();
    setSaving(true);
    setErrors({});
    setSubmitError(null);
    try {
      const payload = toPayload(form, isNew ? newTagIds : null);
      const novel = isNew ? await createNovel(payload) : await updateNovel(novelId, payload);
      navigate(`/novels/${novel.id}`);
    } catch (error) {
      if (error.code === "VALIDATION_ERROR") setErrors(error.details);
      setSubmitError(error);
    } finally {
      setSaving(false);
    }
  }

  return (
    <form onSubmit={handleSubmit} className="mx-auto max-w-2xl space-y-5" noValidate>
      <PageTitle>{isNew ? "Create novel" : "Edit novel"}</PageTitle>
      <ErrorMessage error={submitError} />

      {isNew ? (
        <p className="text-sm text-fg-subtle">You can add a cover image after creating the novel.</p>
      ) : (
        novel && (
          <CoverEditor novelId={novelId} coverUrl={novel.cover_url}
            onChange={(coverUrl) => setNovel((n) => ({ ...n, cover_url: coverUrl }))} />
        )
      )}

      <TextField label="Title" value={form.title} onChange={set("title")} error={errors.title} required maxLength={200} />
      <TextField label="Author name" value={form.author_name} onChange={set("author_name")} error={errors.author_name} required maxLength={200} />
      <TextField label="Illustrator" value={form.illustrator} onChange={set("illustrator")} error={errors.illustrator} />

      <div className="grid gap-4 sm:grid-cols-3">
        <TextField as="select" label="Type" value={form.type} onChange={set("type")} error={errors.type}>
          <option value="ORIGINAL">Original</option>
          <option value="TRANSLATED">Translated</option>
        </TextField>
        <TextField as="select" label="Status" value={form.status} onChange={set("status")} error={errors.status}>
          <option value="ONGOING">Ongoing</option>
          <option value="COMPLETED">Completed</option>
        </TextField>
        <TextField as="select" label="Rating" value={form.rating} onChange={set("rating")} error={errors.rating}>
          <option value="GENERAL">General</option>
          <option value="ADULT_18">18+</option>
        </TextField>
      </div>

      {form.type === "TRANSLATED" && (
        <fieldset className="space-y-4 rounded-lg border border-line p-4">
          <legend className="px-1 text-sm font-semibold text-fg-body">Translated novel</legend>
          <TextField label="Original title" value={form.original_title} onChange={set("original_title")} error={errors.original_title} />
          <TextField label="Original language" value={form.original_language} onChange={set("original_language")} error={errors.original_language} />
          <TextField label="Translator" value={form.translator} onChange={set("translator")} error={errors.translator}
            hint="Leave empty to use your display name." />
        </fieldset>
      )}

      {tags.data && (isNew ? (
        <TagPicker tags={tags.data} selected={newTagIds} onChange={setNewTagIds}
          hint="What the story is about. Picking tags now does not lock them." />
      ) : (
        novel && <NovelTagsEditor novel={novel} tags={tags.data} />
      ))}

      <TextField as="textarea" rows={6} label="Synopsis" value={form.synopsis} onChange={set("synopsis")}
        error={errors.synopsis} maxLength={5000} />

      <fieldset className="space-y-3">
        <legend className="text-sm font-medium text-fg-body">Related links</legend>
        {form.related_links.map((link, index) => (
          <div key={index} className="flex items-end gap-2">
            <div className="flex-1">
              <TextField label={`Link ${index + 1} label`} value={link.label} onChange={(e) => setLink(index, "label", e.target.value)} />
            </div>
            <div className="flex-[2]">
              <TextField label={`Link ${index + 1} URL`} type="url" placeholder="https://" value={link.url}
                onChange={(e) => setLink(index, "url", e.target.value)} error={errors.related_links?.[index]?.url} />
            </div>
            <Button variant="secondary" aria-label={`Remove link ${index + 1}`}
              onClick={() => setForm({ ...form, related_links: form.related_links.filter((_, i) => i !== index) })}>
              ✕
            </Button>
          </div>
        ))}
        {form.related_links.length < MAX_LINKS && (
          <Button variant="secondary" onClick={() => setForm({ ...form, related_links: [...form.related_links, { label: "", url: "" }] })}>
            Add link
          </Button>
        )}
      </fieldset>

      <div className="flex gap-2">
        <Button type="submit" disabled={saving}>{isNew ? "Create novel" : "Save changes"}</Button>
        <Button variant="secondary" onClick={() => navigate(-1)}>Cancel</Button>
      </div>
    </form>
  );
}

export default function NovelFormPage() {
  return (
    <RequireWriter>
      <NovelForm />
    </RequireWriter>
  );
}
