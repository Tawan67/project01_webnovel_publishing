import { useId } from "react";
import { buttonClasses } from "./buttonClasses.js";

const TYPES = ["image/jpeg", "image/png", "image/webp"];

/**
 * A button that opens the file chooser for one JPG / PNG / WebP image (req_010, req_011).
 * Wrong type or size is reported through `onError` before anything is uploaded; the backend checks again.
 */
export default function ImagePicker({ label, maxMb, onPick, onError, disabled = false }) {
  const id = useId();

  function handleChange(event) {
    const file = event.target.files[0];
    event.target.value = ""; // allow choosing the same file again
    if (!file) return;
    if (!TYPES.includes(file.type)) {
      onError(new Error("Only JPG, PNG and WebP images are accepted."));
    } else if (file.size > maxMb * 1024 * 1024) {
      onError(new Error(`The image is larger than ${maxMb} MB.`));
    } else {
      onPick(file);
    }
  }

  return (
    <label htmlFor={id} className={`${buttonClasses("secondary")} cursor-pointer has-disabled:cursor-not-allowed has-disabled:opacity-60`}>
      {label}
      <input id={id} type="file" accept={TYPES.join(",")} className="sr-only" disabled={disabled}
        onChange={handleChange} />
    </label>
  );
}
