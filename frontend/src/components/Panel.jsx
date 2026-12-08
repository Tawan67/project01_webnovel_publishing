/** White box with a grey border for lists and cards. `divided` adds lines between the children (list rows). */
export default function Panel({ as: Element = "div", divided = false, className = "", ...props }) {
  const lines = divided ? "divide-y divide-line" : "";
  return <Element className={`rounded-lg border border-line bg-surface ${lines} ${className}`} {...props} />;
}
