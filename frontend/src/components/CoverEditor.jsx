import { useState } from "react";
import { removeCover, uploadCover } from "../services/novels.js";
import Button from "./Button.jsx";
import ErrorMessage from "./ErrorMessage.jsx";
import ImagePicker from "./ImagePicker.jsx";

const PLACEHOLDER = "/static/placeholder-cover.webp";

/** Cover image of a novel: upload (saved right away, cropped to 2:3) or remove (req_011). */
export default function CoverEditor({ novelId, coverUrl, onChange }) {
  const [error, setError] = useState(null);
  const [busy, setBusy] = useState(false);

  async function run(action) {
    setBusy(true);
    setError(null);
    try {
      onChange((await action()).cover_url);
    } catch (err) {
      setError(err);
    } finally {
      setBusy(false);
    }
  }

  return (
    <fieldset className="space-y-3">
      <legend className="text-sm font-medium text-slate-700">Cover image</legend>
      <div className="flex items-end gap-4">
        <img src={coverUrl} alt="Current cover" className="aspect-[2/3] w-28 flex-none rounded-md object-cover shadow" />
        <div className="space-y-2">
          <p className="text-xs text-slate-500">JPG, PNG or WebP, up to 2 MB. Best at 600 × 900 px (2:3); other shapes are cropped.</p>
          <div className="flex flex-wrap gap-2">
            <ImagePicker label="Upload cover" maxMb={2} disabled={busy} onError={setError}
              onPick={(file) => run(() => uploadCover(novelId, file))} />
            {coverUrl !== PLACEHOLDER && (
              <Button variant="danger" disabled={busy} onClick={() => run(() => removeCover(novelId))}>Remove cover</Button>
            )}
          </div>
        </div>
      </div>
      <ErrorMessage error={error} />
    </fieldset>
  );
}
