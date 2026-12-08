import { useState } from "react";
import { Link, useNavigate, useParams } from "react-router";
import Button from "../components/Button.jsx";
import ChapterContent from "../components/ChapterContent.jsx";
import ErrorMessage from "../components/ErrorMessage.jsx";
import RequireWriter from "../components/RequireWriter.jsx";
import TextField from "../components/TextField.jsx";
import {
  cancelBatch, confirmBatch, createBatch, reorderBatch, updateBatchChapter,
} from "../services/chapters.js";
import { htmlToText, textToHtml } from "../utils/chapterText.js";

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
 */
function ChapterUpload() {
  const { novelId } = useParams();
  const navigate = useNavigate();
  const [files, setFiles] = useState([]);
  const [batch, setBatch] = useState(null);
  const [view, setView] = useState({ mode: "list" }); // or { mode: "review" | "edit", index }
  const [edit, setEdit] = useState(null);
  const [dragId, setDragId] = useState(null);
  const [error, setError] = useState(null);
  const [busy, setBusy] = useState(false);

  async function run(action) {
    setBusy(true);
    setError(null);
    try {
      await action();
    } catch (err) {
      setError(err);
    } finally {
      setBusy(false);
    }
  }

  function handleFiles(event) {
    const chosen = [...event.target.files];
    const wrong = chosen.filter((file) => !hasAcceptedType(file));
    setError(wrong.length ? new Error(`Only .txt and .docx files are accepted: ${wrong.map((f) => f.name).join(", ")}`) : null);
    setFiles(chosen.filter(hasAcceptedType));
  }

  const handleUpload = (event) => {
    event.preventDefault();
    run(async () => setBatch(await createBatch(novelId, files)));
  };

  const publishAll = () =>
    run(async () => {
      await confirmBatch(batch.id);
      navigate(`/novels/${novelId}`);
    });

  const cancel = () =>
    run(async () => {
      await cancelBatch(batch.id);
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

  const saveEdit = (event) => {
    event.preventDefault();
    run(async () => {
      const chapter = batch.chapters[view.index];
      replaceChapter(await updateBatchChapter(batch.id, chapter.id, {
        title: edit.title, content_html: textToHtml(edit.text), reviewed: true,
      }));
      setView({ mode: "review", index: view.index });
    });
  };

  const back = <Link to={`/novels/${novelId}`} className="text-sm text-brand-600 hover:underline">Back to novel</Link>;
  const errorBox = error && <ErrorMessage>{errorText(error)}</ErrorMessage>;

  // Step 1: choose files
  if (!batch) {
    return (
      <form onSubmit={handleUpload} className="mx-auto max-w-2xl space-y-5" noValidate>
        <div>
          {back}
          <h1 className="text-2xl font-bold text-slate-900">Upload chapter files</h1>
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
  const actions = (
    <div className="flex flex-wrap gap-2 border-t border-slate-200 pt-4">
      <Button onClick={publishAll} disabled={busy}>
        {view.mode === "list" ? "Publish all" : "Skip — publish all now"}
      </Button>
      {view.mode !== "list" && <Button variant="secondary" onClick={() => setView({ mode: "list" })} disabled={busy}>Back to list</Button>}
      {view.mode === "list" && <Button variant="danger" onClick={cancel} disabled={busy}>Cancel upload</Button>}
    </div>
  );

  // Step 3b: edit one chapter
  if (view.mode === "edit") {
    return (
      <form onSubmit={saveEdit} className="mx-auto max-w-2xl space-y-5" noValidate>
        <h1 className="text-2xl font-bold text-slate-900">Edit chapter {view.index + 1} of {chapters.length}</h1>
        {errorBox}
        <TextField label="Chapter title" value={edit.title} maxLength={300} error={error?.details?.title}
          onChange={(e) => setEdit({ ...edit, title: e.target.value })} />
        <TextField as="textarea" rows={18} label="Content" value={edit.text} error={error?.details?.content_html}
          hint="Leave an empty line between paragraphs."
          onChange={(e) => setEdit({ ...edit, text: e.target.value })} />
        <div className="flex gap-2">
          <Button type="submit" disabled={busy}>Save</Button>
          <Button variant="secondary" onClick={() => setView({ mode: "review", index: view.index })} disabled={busy}>Cancel</Button>
        </div>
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
        <h2 className="text-2xl font-bold text-slate-900">{chapter.title}</h2>
        <ChapterContent html={chapter.content_html} />
        <div className="flex flex-wrap gap-2">
          <Button onClick={() => markReviewedAndNext(view.index)} disabled={busy}>
            {view.index + 1 < chapters.length ? "Looks good — next" : "Looks good — done"}
          </Button>
          <Button variant="secondary" disabled={busy} onClick={() => {
            setEdit({ title: chapter.title, text: htmlToText(chapter.content_html) });
            setView({ mode: "edit", index: view.index });
          }}>Edit</Button>
        </div>
        {actions}
      </section>
    );
  }

  // Step 2: order + list
  return (
    <section aria-labelledby="batch-heading" className="mx-auto max-w-2xl space-y-5">
      <div>
        {back}
        <h1 id="batch-heading" className="text-2xl font-bold text-slate-900">Check {chapters.length} chapters</h1>
        <p className="text-sm text-slate-600">Chapters are published in this order. Drag a row or use the arrows to move it.</p>
      </div>
      {errorBox}
      <TextField as="select" label="Order" value={batch.sort_mode} disabled={busy} onChange={(e) => sortBy(e.target.value)}>
        {SORT_MODES.map((mode) => <option key={mode.value} value={mode.value}>{mode.label}</option>)}
      </TextField>
      <ol className="divide-y divide-slate-200 rounded-lg border border-slate-200 bg-white" aria-label="Chapters to publish">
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
      </ol>
      <Button variant="secondary" onClick={() => setView({ mode: "review", index: 0 })} disabled={busy}>
        Review one by one
      </Button>
      {actions}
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
