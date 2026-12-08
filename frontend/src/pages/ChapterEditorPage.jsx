import { useEffect, useRef, useState } from "react";
import { Link, useNavigate, useParams } from "react-router";
import Button from "../components/Button.jsx";
import { linkClasses } from "../components/buttonClasses.js";
import ChapterContent from "../components/ChapterContent.jsx";
import ErrorMessage from "../components/ErrorMessage.jsx";
import ImagePicker from "../components/ImagePicker.jsx";
import PageState from "../components/PageState.jsx";
import PageTitle from "../components/PageTitle.jsx";
import RequireWriter from "../components/RequireWriter.jsx";
import TextField from "../components/TextField.jsx";
import { createChapter, getChapter, previewChapter, updateChapter, uploadImage } from "../services/chapters.js";
import { htmlToText, imageMarker, textToHtml } from "../utils/chapterText.js";

/**
 * Mode 1 editor (req_004): write → Upload → preview (exactly as readers will see it) → Confirm.
 * Nothing is saved before Confirm. Used for a new chapter and for editing one (req_009).
 */
function ChapterEditor() {
  const { novelId, chapterId } = useParams();
  const isNew = !chapterId;
  const navigate = useNavigate();
  const [draft, setDraft] = useState(isNew ? { title: "", text: "" } : null);
  const [novel, setNovel] = useState(isNew ? { id: novelId } : null);
  const [preview, setPreview] = useState(null);
  const [errors, setErrors] = useState({});
  const [error, setError] = useState(null);
  const [busy, setBusy] = useState(false);
  const [imageError, setImageError] = useState(null);
  const contentRef = useRef(null);

  useEffect(() => {
    if (isNew) return;
    getChapter(chapterId)
      .then((chapter) => {
        setDraft({ title: chapter.title, text: htmlToText(chapter.content_html) });
        setNovel(chapter.novel);
      })
      .catch(setError);
  }, [isNew, chapterId]);

  if (!draft) return <PageState loading={!error} error={error} />;

  async function run(action) {
    setBusy(true);
    setError(null);
    try {
      await action();
    } catch (err) {
      setErrors(err.code === "VALIDATION_ERROR" ? err.details : {});
      setError(err);
      setPreview(null);
    } finally {
      setBusy(false);
    }
  }

  const handleUpload = (event) => {
    event.preventDefault();
    setErrors({});
    run(async () => setPreview(await previewChapter({ title: draft.title, content_html: textToHtml(draft.text) })));
  };

  // Confirm sends the HTML that was previewed, so what is published is what the writer saw.
  const handleConfirm = () =>
    run(async () => {
      const chapter = isNew
        ? await createChapter(novelId, preview)
        : await updateChapter(chapterId, preview);
      navigate(`/chapters/${chapter.id}`);
    });

  // Upload the image, then put it as its own paragraph where the cursor is (req_010, TC-004-07).
  async function handleImage(file) {
    setImageError(null);
    setBusy(true);
    try {
      const image = await uploadImage(file);
      const at = contentRef.current?.selectionStart ?? draft.text.length;
      const before = draft.text.slice(0, at).replace(/\s+$/, "");
      const after = draft.text.slice(at).replace(/^\s+/, "");
      const text = [before, imageMarker(image.url), after].filter(Boolean).join("\n\n");
      setDraft({ ...draft, text });
    } catch (err) {
      setImageError(err);
    } finally {
      setBusy(false);
    }
  }

  const heading = isNew ? "New chapter" : "Edit chapter";

  if (preview) {
    return (
      <section aria-labelledby="preview-heading" className="mx-auto max-w-2xl space-y-6">
        <div className="rounded-md border border-amber-300 bg-amber-50 px-4 py-3 text-sm text-amber-800">
          <h1 id="preview-heading" className="font-semibold">Preview</h1>
          <p>This is exactly how the chapter will look. Nothing is published until you click Confirm.</p>
        </div>
        <ErrorMessage error={error} />
        <PageTitle as="h2">{preview.title}</PageTitle>
        <ChapterContent html={preview.content_html} />
        <div className="flex gap-2 border-t border-slate-200 pt-4">
          <Button onClick={handleConfirm} disabled={busy}>Confirm</Button>
          <Button variant="secondary" onClick={() => setPreview(null)} disabled={busy}>Back to editing</Button>
        </div>
      </section>
    );
  }

  return (
    <form onSubmit={handleUpload} className="mx-auto max-w-2xl space-y-5" noValidate>
      <div>
        {novel && <Link to={`/novels/${novel.id}`} className={`text-sm ${linkClasses()}`}>{novel.title || "Back to novel"}</Link>}
        <PageTitle>{heading}</PageTitle>
      </div>
      <ErrorMessage error={error} />
      <TextField label="Chapter title" value={draft.title} maxLength={300} error={errors.title}
        onChange={(e) => setDraft({ ...draft, title: e.target.value })} />
      <TextField as="textarea" rows={18} label="Content" value={draft.text} error={errors.content_html}
        ref={contentRef}
        hint="Leave an empty line between paragraphs. Images appear where their [image: …] line is."
        onChange={(e) => setDraft({ ...draft, text: e.target.value })} />
      <ErrorMessage error={imageError} />
      <div className="flex flex-wrap gap-2">
        <Button type="submit" disabled={busy}>Upload</Button>
        <ImagePicker label="Insert image" maxMb={5} onPick={handleImage} onError={setImageError} disabled={busy} />
      </div>
    </form>
  );
}

export default function ChapterEditorPage() {
  return (
    <RequireWriter>
      <ChapterEditor />
    </RequireWriter>
  );
}
