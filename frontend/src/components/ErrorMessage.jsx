export default function ErrorMessage({ error, children }) {
  if (!error && !children) return null;
  return (
    <p role="alert" className="rounded-md border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
      {children || error.message}
    </p>
  );
}
