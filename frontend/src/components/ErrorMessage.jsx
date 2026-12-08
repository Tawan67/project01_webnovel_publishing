export default function ErrorMessage({ error, children }) {
  if (!error && !children) return null;
  return (
    <p role="alert" className="rounded-md border border-danger-200 bg-danger-50 px-4 py-3 text-sm text-danger-700">
      {children || error.message}
    </p>
  );
}
