import { useState } from "react";
import { useAction } from "../../hooks/useAction.js";
import { useApi } from "../../hooks/useApi.js";
import { createTag, deleteTag } from "../../services/admin.js";
import { getTags } from "../../services/novels.js";
import Button from "../Button.jsx";
import ErrorMessage from "../ErrorMessage.jsx";
import PageState from "../PageState.jsx";
import TextField from "../TextField.jsx";
import { FOCUS_RING } from "../buttonClasses.js";

/** Tags tab (req_017, req_020): the tag list writers pick from. */
export default function AdminTags() {
  const { data, error, loading, reload } = useApi(getTags, "tags");
  const [name, setName] = useState("");
  const { run, error: actionError } = useAction();

  async function handleAdd(event) {
    event.preventDefault();
    if (await run(() => createTag(name))) {
      setName("");
      reload();
    }
  }

  async function handleDelete(tag) {
    if (!window.confirm(`Delete the tag "${tag.name}"? It will be removed from every novel.`)) return;
    if (await run(() => deleteTag(tag.id))) reload();
  }

  return (
    <div className="space-y-4">
      <form onSubmit={handleAdd} className="flex flex-wrap items-end gap-3">
        <div className="min-w-48 flex-1">
          <TextField label="New tag" required maxLength={50} value={name} onChange={(e) => setName(e.target.value)}
            error={actionError?.details?.name} />
        </div>
        <Button type="submit">Add tag</Button>
      </form>
      {actionError && !actionError.details?.name && <ErrorMessage error={actionError} />}
      {(loading || error) && <PageState loading={loading} error={error} />}
      {data && (
        <ul aria-label="Tags" className="flex flex-wrap gap-2">
          {data.map((tag) => (
            <li key={tag.id} className="flex items-center gap-2 rounded-full bg-brand-50 py-1 pl-3 pr-1 text-sm text-brand-700">
              {tag.name}
              <button type="button" aria-label={`Delete tag ${tag.name}`} onClick={() => handleDelete(tag)}
                className={`inline-flex min-h-8 min-w-8 items-center justify-center rounded-full text-brand-700 hover:bg-brand-100 ${FOCUS_RING}`}>
                ×
              </button>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
