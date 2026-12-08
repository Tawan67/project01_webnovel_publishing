/**
 * Pick tags from the admin-managed list (req_020): one checkbox per tag, drawn as a chip.
 * `selected` is a list of tag ids (or slugs, with `valueKey="slug"`).
 */
export default function TagPicker({ tags, selected, onChange, disabled = false, legend = "Tags", hint, valueKey = "id" }) {
  function toggle(value, checked) {
    onChange(checked ? [...selected, value] : selected.filter((v) => v !== value));
  }
  return (
    <fieldset className="space-y-2" disabled={disabled}>
      <legend className="text-sm font-medium text-fg-body">{legend}</legend>
      {hint && <p className="text-xs text-fg-subtle">{hint}</p>}
      <div className="flex flex-wrap gap-2">
        {tags.map((tag) => {
          const value = tag[valueKey];
          return (
            <label key={tag.id}
              className="inline-flex min-h-10 cursor-pointer items-center gap-1.5 rounded-full border border-line-strong bg-surface px-3 text-sm text-fg-soft transition-colors hover:bg-surface-strong has-checked:border-brand-600 has-checked:bg-brand-50 has-checked:text-brand-700 has-disabled:cursor-not-allowed has-disabled:text-disabled has-focus-visible:outline-2 has-focus-visible:outline-offset-2 has-focus-visible:outline-brand-600">
              <input type="checkbox" className="peer sr-only" checked={selected.includes(value)}
                onChange={(e) => toggle(value, e.target.checked)} />
              <span aria-hidden="true" className="hidden peer-checked:inline">✓</span>
              {tag.name}
            </label>
          );
        })}
      </div>
    </fieldset>
  );
}
