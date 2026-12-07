import PageState from "../components/PageState.jsx";

export default function NotFoundPage() {
  return <PageState error={{ status: 404 }} />;
}
