import { buttonClasses } from "./buttonClasses.js";

export default function Button({ variant = "primary", className = "", type = "button", ...props }) {
  return <button type={type} className={`${buttonClasses(variant)} ${className}`} {...props} />;
}
