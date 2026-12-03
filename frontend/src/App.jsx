import {
  Navigate,
  Route,
  Routes,
  useNavigate,
  useParams,
} from "react-router-dom";
import ProtectedRoute from "./components/ProtectedRoute.jsx";
import AboutPage from "./pages/AboutPage/AboutPage.jsx";
import AuthPage from "./pages/AuthPage/AuthPage.jsx";
import MainPage from "./pages/MainPage/MainPage.jsx";
import NotFoundPage from "./pages/NotFoundPage/NotFoundPage.jsx";
import ProfilePage from "./pages/ProfilePage/ProfilePage.jsx";
import PostPage from "./pages/PostPage/PostPage.jsx";
import ReviewsPage from "./pages/ReviewsPage/ReviewsPage.jsx";
import SessionsPage from "./pages/SessionsPage/SessionsPage.jsx";
import { useAuth } from "./context/AuthContext.jsx";
import MessagesPage from "./pages/MessagesPage/MessagesPage.jsx";

function HomeRoute() {
  const auth = useAuth();

  if (auth?.isLoading) {
    return null;
  }

  return <Navigate replace to={auth?.isAuthenticated ? "/hubs" : "/about"} />;
}

function AuthRoute({ mode }) {
  const navigate = useNavigate();
  return <AuthPage initialMode={mode} navigate={navigate} />;
}

function OwnProfileRoute() {
  const navigate = useNavigate();
  return (
    <ProtectedRoute navigate={navigate}>
      <ProfilePage isOwnProfile navigate={navigate} />
    </ProtectedRoute>
  );
}

function OwnReviewsRoute() {
  const navigate = useNavigate();
  return (
    <ProtectedRoute navigate={navigate}>
      <ReviewsPage isOwnProfile />
    </ProtectedRoute>
  );
}

function SessionsRoute() {
  const navigate = useNavigate();
  return <ProtectedRoute navigate={navigate}><SessionsPage /></ProtectedRoute>;
}

function PublicProfileRoute() {
  const navigate = useNavigate();
  const { userId } = useParams();
  return <ProfilePage isOwnProfile={false} userId={userId} navigate={navigate} />;
}

function App() {
  return (
    <Routes>
      <Route path="/" element={<HomeRoute />} />
      <Route path="/about" element={<AboutPage />} />
      <Route path="/hubs" element={<MainPage />} />
      <Route path="/posts/:postId" element={<PostPage />} />
      <Route path="/messages" element={<MessagesPage />} />
      <Route path="/messages/:conversationId" element={<MessagesPage />} />
      <Route path="/login" element={<AuthRoute mode="login" />} />
      <Route path="/register" element={<AuthRoute mode="register" />} />
      <Route path="/profile" element={<OwnProfileRoute />} />
      <Route path="/profile/reviews" element={<OwnReviewsRoute />} />
      <Route path="/sessions" element={<SessionsRoute />} />
      <Route path="/users/:userId" element={<PublicProfileRoute />} />
      <Route path="/users/:userId/reviews" element={<ReviewsPage isOwnProfile={false} />} />
      <Route path="*" element={<NotFoundPage />} />
    </Routes>
  );
}

export default App;
