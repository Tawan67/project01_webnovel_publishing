import { Route, Routes } from "react-router";
import Layout from "./components/Layout.jsx";
import AdminPage from "./pages/AdminPage.jsx";
import BannedPage from "./pages/BannedPage.jsx";
import ChapterEditorPage from "./pages/ChapterEditorPage.jsx";
import ChapterPage from "./pages/ChapterPage.jsx";
import ChapterUploadPage from "./pages/ChapterUploadPage.jsx";
import DashboardPage from "./pages/DashboardPage.jsx";
import HomePage from "./pages/HomePage.jsx";
import LikesPage from "./pages/LikesPage.jsx";
import NotFoundPage from "./pages/NotFoundPage.jsx";
import NovelFormPage from "./pages/NovelFormPage.jsx";
import NovelPage from "./pages/NovelPage.jsx";
import NovelsPage from "./pages/NovelsPage.jsx";
import SearchPage from "./pages/SearchPage.jsx";
import ProfilePage from "./pages/ProfilePage.jsx";
import SignInPage from "./pages/SignInPage.jsx";
import WriterPage from "./pages/WriterPage.jsx";

export default function App() {
  return (
    <Routes>
      <Route element={<Layout />}>
        <Route index element={<HomePage />} />
        <Route path="signin" element={<SignInPage />} />
        <Route path="banned" element={<BannedPage />} />
        <Route path="dashboard" element={<DashboardPage />} />
        <Route path="admin" element={<AdminPage />} />
        <Route path="profile" element={<ProfilePage />} />
        <Route path="likes" element={<LikesPage />} />
        <Route path="writers/:writerId" element={<WriterPage />} />
        <Route path="novels" element={<NovelsPage />} />
        <Route path="search" element={<SearchPage />} />
        <Route path="novels/new" element={<NovelFormPage />} />
        <Route path="novels/:novelId" element={<NovelPage />} />
        <Route path="novels/:novelId/edit" element={<NovelFormPage />} />
        <Route path="novels/:novelId/chapters/new" element={<ChapterEditorPage />} />
        <Route path="novels/:novelId/chapters/upload" element={<ChapterUploadPage />} />
        <Route path="chapters/:chapterId" element={<ChapterPage />} />
        <Route path="chapters/:chapterId/edit" element={<ChapterEditorPage />} />
        <Route path="*" element={<NotFoundPage />} />
      </Route>
    </Routes>
  );
}
