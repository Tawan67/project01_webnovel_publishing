import { render } from "@testing-library/react";
import { MemoryRouter } from "react-router";
import App from "../App.jsx";
import AuthProvider from "../components/AuthProvider.jsx";

/** Renders the whole app (router + auth) at `path`, like opening that URL. */
export function renderPage(path) {
  return render(
    <MemoryRouter initialEntries={[path]}>
      <AuthProvider>
        <App />
      </AuthProvider>
    </MemoryRouter>,
  );
}
