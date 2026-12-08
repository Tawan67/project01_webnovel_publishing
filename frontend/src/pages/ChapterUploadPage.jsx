import { useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router";
import Button from "../components/Button.jsx";
import { linkClasses } from "../components/buttonClasses.js";
import ChapterContent from "../components/ChapterContent.jsx";
import DraftNotice from "../components/DraftNotice.jsx";
import ErrorMessage from "../components/ErrorMessage.jsx";
import PageState from "../components/PageState.jsx";
import PageTitle from "../components/PageTitle.jsx";
import Panel from "../components/Panel.jsx";
import RequireWriter from "../components/RequireWriter.jsx";
import StickyActions from "../components/StickyActions.jsx";
import TextField from "../components/TextField.jsx";
import { useAction } from "../hooks/useAction.js";
import { useUnsavedWarning } from "../hooks/useUnsavedWarning.js";
import {
  cancelBatch, confirmBatch, createBatch, getBatch, reorderBatch, updateBatchChapter,
} from "../services/chapters.js";
import { htmlToText, textToHtml } from "../utils/chapterText.js";
import { clearDraft, readDraft, saveDraft } from "../utils/sessionDrafts.js";

const ACCEPTED = [".txt", ".docx"];
const SORT_MODES = [
  { value: "UPLOAD_ORDER", label: "Upload order" },
  { value: "ALPHABETICAL", label: "Alphabetical (file name)" },
  { value: "MANUAL", label: "Manual" },
];

const hasAcceptedType = (file) => ACCEPTED.some((ext) => file.name.toLowerCase().endsWith(ext));

function errorText(error) {
  const files = error?.details?.files;
  if (Array.isArray(files) && files.length && error.code !== "VALIDATION_ERROR") {
    return `${error.message} ${files.join(", ")}`;
  }
  return Array.isArray(files) ? files.join(" ") : error?.message;
}

/**
 * Mode 2 (req_005): upload several .txt / .docx files → check the order → review / edit each chapter
 * (or Skip) → publish them all. Nothing is public until "Publish all" / "Skip".
 * The batch lives on the server until it is published or cancelled; this tab remembers its id (and an
 * unsaved chapter edit) in sessionDrafts, so leaving and coming back continues the same batch.
 */
function ChapterUpload() {
  const { novelId } = useParams();
  const navigate = useNavigate();
  const [files, setFiles] = useState([]);
  const [batch, setBatch] = useState(null);
  const [view, setView] = useState({ mode: "list" }); // or { mode: "review" | "edit", index }
  const [edit, setEdit] = useState(null);
  const [dragId, setDragId] = useState(null);
  const { run, busy, error, setError } = useAction();
  const draftKey = `batch:${novelId}`;
  const [resuming, setResuming] = useState(() => readDraft(draftKey) !== null);
  const [restored, setRestored] = useState(false);

  // Coming back to the page: continue the batch this tab was working on, if it is still in preview.
  useEffect(() => {
    const kept = readDraft(draftKey);
    if (!kept) return;
    getBatch(kept.batchId)
      .then((found) => {
        if (found.status !== "PREVIEW" || String(found.novel_id) !== String(novelId)) throw new Error("Batch is closed");
        setBatch(found);
        const index = kept.edit ? found.chapters.findIndex((c) => c.id === kept.edit.chapterId) : -1;
        if (index >= 0) {
          setEdit({ title: kept.edit.title, text: kept.edit.text });
          setView({ mode: "edit", index });
        }
        setRestored(true);
      })
      .catch(() => clearDraft(draftKey))
      .finally(() => setResuming(false));
  }, [draftKey, novelId]);

  useUnsavedWarning(files.length > 0 || batch !== null);

  const remember = (batchId, unsavedEdit = null) => saveDraft(draftKey, { batchId, edit: unsavedEdit });

  function handleFiles(event) {
    const chosen = [...event.target.files];
    const wrong = chosen.filter((file) => !hasAcceptedType(file));
    setError(wrong.length ? new Error(`Only .txt and .docx files are accepted: ${wrong.map((f) => f.name).join(", ")}`) : null);
    setFiles(chosen.filter(hasAcceptedType));
  }

  const handleUpload = (event) => {
    event.preventDefault();
    run(async () => {
      const created = await createBatch(novelId, files);
      setBatch(created);
      remember(created.id);
    });
  };

  const publishAll = () =>
    run(async () => {
      await confirmBatch(batch.id);
      clearDraft(draftKey);
      navigate(`/novels/${novelId}`);
    });

  const cancel = () =>
    run(async () => {
      await cancelBatch(batch.id);
      clearDraft(draftKey);
      setBatch(null);
      setFiles([]);
      setView({ mode: "list" });
    });

  const sortBy = (sortMode) => run(async () => setBatch(await reorderBatch(batch.id, sortMode, batch.chapters.map((c) => c.id))));

  function moveTo(chapterId, toIndex) {
    const ids = batch.chapters.map((c) => c.id).filter((id) => id !== chapterId);
    ids.splice(toIndex, 0, chapterId);
    run(async () => setBatch(await reorderBatch(batch.id, "MANUAL", ids)));
  }

  const replaceChapter = (chapter) =>
    setBatch({ ...batch, chapters: batch.chapters.map((c) => (c.id === chapter.id ? chapter : c)) });

  const markReviewedAndNext = (index) =>
    run(async () => {
      replaceChapter(await updateBatchChapter(batch.id, batch.chapters[index].id, { reviewed: true }));
      setView(index + 1 < batch.chapters.length ? { mode: "review", index: index + 1 } : { mode: "list" });
    });

  function changeEdit(next) {
    setEdit(next);
    remember(batch.id, { chapterId: batch.chapters[view.index].id, ...next });
  }

  function closeEdit() {
    remember(batch.id);
    setView({ mode: "review", index: view.index });
  }

  const saveEdit = (event) => {
    event.preventDefault();
    run(async () => {
      const chapter = batch.chapters[view.index];
      replaceChapter(await updateBatchChapter(batch.id, chapter.id, {
        title: edit.title, content_html: textToHtml(edit.text), reviewed: true,
      }));
      closeEdit();
    });
  };

  const back = <Link to={`/novels/${novelId}`} className={`text-sm ${linkClasses()}`}>Back to novel</Link>;
  const errorBox = error && <ErrorMessage>{errorText(error)}</ErrorMessage>;
  const restoredNotice = restored && (
    <DraftNotice>Continuing the upload you started earlier in this tab. Nothing is published yet.</DraftNotice>
  );

  if (resuming) return <PageState loading />;

  // Step 1: choose files
  if (!batch) {
    return (
      <form onSubmit={handleUpload} className="mx-auto max-w-2xl space-y-5" noValidate>
        <div>
          {back}
          <PageTitle>Upload chapter files</PageTitle>
          <p className="text-sm text-slate-600">
            Each file becomes one chapter: the file name is the title, the text is the content. .txt (UTF-8) or .docx, up to 2 MB each, 50 files at a time.
          </p>
        </div>
        {errorBox}
        <TextField type="file" label="Chapter files" multiple accept={ACCEPTED.join(",")} onChange={handleFiles} />
        {files.length > 0 && (
          <ol className="list-inside list-decimal text-sm text-slate-700" aria-label="Chosen files">
            {files.map((file, i) => <li key={`${file.name}-${i}`}>{file.name}</li>)}
          </ol>
        )}
        <Button type="submit" disabled={busy || files.length === 0}>Upload</Button>
      </form>
    );
  }

  const chapters = batch.chapters;
  const position = `chapter ${view.index + 1} of ${chapters.length}`;

  // Step 3b: edit one chapter
  if (view.mode === "edit") {
    return (
      <form onSubmit={saveEdit} className="mx-auto max-w-2xl space-y-5" noValidate>
        <PageTitle>Edit {position}</PageTitle>
        {restoredNotice}
        {errorBox}
        <TextField label="Chapter title" value={edit.title} maxLength={300} error={error?.details?.title}
          onChange={(e) => changeEdit({ ...edit, title: e.target.value })} />
        <TextField as="textarea" rows={18} label="Content" value={edit.text} error={error?.details?.content_html}
          hint="Leave an empty line between paragraphs."
          onChange={(e) => changeEdit({ ...edit, text: e.target.value })} />
        <StickyActions label="Edit actions" status={`Editing ${position}`}>
          <Button type="submit" disabled={busy}>Save</Button>
          <Button variant="secondary" onClick={closeEdit} disabled={busy}>Cancel</Button>
        </StickyActions>
      </form>
    );
  }

  // Step 3a: review one chapter, exactly as readers will see it
  if (view.mode === "review") {
    const chapter = chapters[view.index];
    return (
      <section aria-labelledby="review-heading" className="mx-auto max-w-2xl space-y-6">
        <div className="rounded-md border border-amber-300 bg-amber-50 px-4 py-3 text-sm text-amber-800">
          <h1 id="review-heading" className="font-semibold">Preview — chapter {view.index + 1} of {chapters.length}</h1>
          <p>Nothing is published until you click Publish all or Skip.</p>
        </div>
        {errorBox}
        <PageTitle as="h2">{chapter.title}</PageTitle>
        <ChapterContent html={chapter.content_html} />
        <StickyActions label="Review actions" status={`Reviewing ${position}`}>
          <Button onClick={() => markReviewedAndNext(view.index)} disabled={busy}>
            {view.index + 1 < chapters.length ? "Looks good — next" : "Looks good — done"}
          </Button>
          <Button variant="secondary" disabled={busy} onClick={() => {
            setEdit({ title: chapter.title, text: htmlToText(chapter.content_html) });
            setView({ mode: "edit", index: view.index });
          }}>Edit</Button>
          <Button variant="secondary" onClick={() => setView({ mode: "list" })} disabled={busy}>Back to list</Button>
          <Button variant="secondary" onClick={publishAll} disabled={busy}>Skip — publish all now</Button>
        </StickyActions>
      </section>
    );
  }

  // Step 2: order + list
  return (
    <section aria-labelledby="batch-heading" className="mx-auto max-w-2xl space-y-5">
      <div>
        {back}
        <PageTitle id="batch-heading">Check {chapters.length} chapters</PageTitle>
        <p className="text-sm text-slate-600">Chapters are published in this order. Drag a row or use the arrows to move it.</p>
      </div>
      {restoredNotice}
      {errorBox}
      <TextField as="select" label="Order" value={batch.sort_mode} disabled={busy} onChange={(e) => sortBy(e.target.value)}>
        {SORT_MODES.map((mode) => <option key={mode.value} value={mode.value}>{mode.label}</option>)}
      </TextField>
      <Panel as="ol" divided aria-label="Chapters to publish">
        {chapters.map((chapter, index) => (
          <li key={chapter.id} draggable={!busy}
            onDragStart={() => setDragId(chapter.id)}
            onDragOver={(e) => e.preventDefault()}
            onDrop={() => dragId && dragId !== chapter.id && moveTo(dragId, index)}
            className="flex items-center gap-3 px-3 py-2">
            <span className="w-8 flex-none text-right text-sm text-slate-500">{index + 1}.</span>
            <div className="min-w-0 flex-1">
              <p className="truncate font-medium text-slate-900">{chapter.title}</p>
              <p className="truncate text-xs text-slate-500">
                {chapter.file_name}{chapter.reviewed && " · checked"}
              </p>
            </div>
            <Button variant="secondary" aria-label={`Move ${chapter.title} up`} disabled={busy || index === 0}
              onClick={() => moveTo(chapter.id, index - 1)}>↑</Button>
            <Button variant="secondary" aria-label={`Move ${chapter.title} down`} disabled={busy || index === chapters.length - 1}
              onClick={() => moveTo(chapter.id, index + 1)}>↓</Button>
            <Button variant="secondary" aria-label={`Review ${chapter.title}`} disabled={busy}
              onClick={() => setView({ mode: "review", index })}>Review</Button>
          </li>
        ))}
      </Panel>
      <Button variant="secondary" onClick={() => setView({ mode: "review", index: 0 })} disabled={busy}>
        Review one by one
      </Button>
      <div className="flex flex-wrap gap-2 border-t border-slate-200 pt-4">
        <Button onClick={publishAll} disabled={busy}>Publish all</Button>
        <Button variant="danger" onClick={cancel} disabled={busy}>Cancel upload</Button>
      </div>
    </section>
  );
}

export default function ChapterUploadPage() {
  return (
    <RequireWriter>
      <ChapterUpload />
    </RequireWriter>
  );
}
