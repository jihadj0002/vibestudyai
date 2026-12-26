import { BrowserRouter, Route, Routes } from "react-router-dom";

import { AppShell } from "@/components/layout/AppShell";
import { I18nProvider } from "@/i18n";
import { AuthProvider } from "@/lib/auth";
import { ChatPage } from "@/pages/ChatPage";
import { CourseDetailPage } from "@/pages/CourseDetailPage";
import { CoursesPage } from "@/pages/CoursesPage";
import { GuestChatPage } from "@/pages/GuestChatPage";
import { HomePage } from "@/pages/HomePage";
import { LibraryPage } from "@/pages/LibraryPage";
import { NotFoundPage } from "@/pages/NotFoundPage";
import { PlaceholderPage } from "@/pages/PlaceholderPage";
import { WalletPage } from "@/pages/WalletPage";
import { LoginPage } from "@/pages/auth/LoginPage";
import { RegisterPage } from "@/pages/auth/RegisterPage";
import { SettingsPage } from "@/pages/SettingsPage";

export function App() {
  return (
    <I18nProvider>
      <AuthProvider>
        <BrowserRouter>
          <Routes>
            <Route element={<AppShell />}>
              <Route index element={<HomePage />} />
              <Route path="chat" element={<ChatPage />} />
              <Route path="chat/:id" element={<ChatPage />} />
              <Route path="guest" element={<GuestChatPage />} />
              <Route path="library" element={<LibraryPage />} />
              <Route path="courses" element={<CoursesPage />} />
              <Route path="courses/:id" element={<CourseDetailPage />} />
              <Route
                path="materials"
                element={<PlaceholderPage title="Materials" description="Documents, links and your knowledge base." />}
              />
              <Route
                path="assignments"
                element={<PlaceholderPage title="Assignments" description="Question-by-question assignment workspace." />}
              />
              <Route
                path="exams"
                element={<PlaceholderPage title="Exam Prep" description="Practice questions, mock exams and study plans." />}
              />
              <Route
                path="activity"
                element={<PlaceholderPage title="AI Activity" description="What the background agents did and why." />}
              />
              <Route path="wallet" element={<WalletPage />} />
              <Route path="settings" element={<SettingsPage />} />
            </Route>
            <Route path="/login" element={<LoginPage />} />
            <Route path="/register" element={<RegisterPage />} />
            <Route path="*" element={<NotFoundPage />} />
          </Routes>
        </BrowserRouter>
      </AuthProvider>
    </I18nProvider>
  );
}