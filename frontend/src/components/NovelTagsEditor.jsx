import { useState } from "react";
import { useAction } from "../hooks/useAction.js";
import { setNovelTags } from "../services/novels.js";
import { formatDate } from "../utils/formatDate.js";
import Button from "./Button.jsx";
import ErrorMessage from "./ErrorMessage.jsx";
import TagPicker from "./TagPicker.jsx";

const sameSet = (a, b) => a.length === b.length && a.every((v) => b.includes(v));

/**
 * Tags of an existing novel (req_020): saved on their own with PUT /novels/{id}/tags/.
 * After a change the tags are locked for 7 days; the date they unlock comes from the API.
 */
export default function NovelTagsEditor({ novel, tags }) {
  const [saved, setSaved] = useState({ ids: novel.tags.map((t) => t.id), next: novel.next_tag_change_at });
  const [selected, setSelected] = useState(saved.ids);
  const { run, busy, error } = useAction();
  const locked = Boolean(saved.next) && new Date(saved.next) > new Date();

  async function save() {
    if (!window.confirm("Save these tags?\n\nAfter saving you cannot change this novel's tags again for 7 days.")) return;
    await run(async () => {
      try {
        const result = await setNovelTags(novel.id, selected);
        setSaved({ ids: result.tags.map((t) => t.id), next: result.next_tag_change_at });
      } catch (err) {
        if (err.code === "TAG_COOLDOWN") setSaved((s) => ({ ...s, next: err.details.next_tag_change_at }));
        throw err;
      }
    });
  }

  return (
    <div className="space-y-3 rounded-lg border border-line p-4">
      <TagPicker tags={tags} selected={selected} onChange={setSelected} disabled={locked || busy}
        hint={locked
          ? `You can change tags again on ${formatDate(saved.next)}.`
          : "Tags are saved on their own. After a change they are locked for 7 days."} />
      {error?.code !== "TAG_COOLDOWN" && <ErrorMessage error={error} />}
      <Button variant="secondary" onClick={save} disabled={locked || busy || sameSet(selected, saved.ids)}>
        Save tags
      </Button>
    </div>
  );
}
