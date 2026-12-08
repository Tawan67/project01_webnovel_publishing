import { useState } from "react";
import { useApi } from "../../hooks/useApi.js";
import { createTag, deleteTag, getTags } from "../../services/admin.js";
import Button from "../Button.jsx";
import ErrorMessage from "../ErrorMessage.jsx";
import PageState from "../PageState.jsx";
import TextField from "../TextField.jsx";

/** Tags tab (req_017, req_020): the tag list writers pick from. */
export default function AdminTags() {
  const { data, error, loading, reload } = useApi(getTags, "tags");
  const [name, setName] = useState("");
  const [actionError, setActionError] = useState(null);

  async function run(action) {
    setActionError(null);
    try {
      await action();
      reload();
      return true;
    } catch (err) {
      setActionError(err);
      return false;
    }
  }

  async function handleAdd(event) {
    event.preventDefault();
    if (await run(() => createTag(name))) setName("");
  }

  function handleDelete(tag) {
    if (!window.confirm(`Delete the tag "${tag.name}"? It will be removed from every novel.`)) return;
    run(() => deleteTag(tag.id));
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
                className="rounded-full px-2 text-brand-700 hover:bg-brand-100">
                ×
              </button>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
