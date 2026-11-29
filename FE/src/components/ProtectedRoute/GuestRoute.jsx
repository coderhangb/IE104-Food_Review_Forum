import { Navigate, useSearchParams } from "react-router-dom";
import { useAuth } from "../../context/AuthContext";

export default function GuestRoute({ children }) {
  const { isAuthenticated } = useAuth();
  const [searchParams] = useSearchParams();

  const rawNext = searchParams.get("next") || "";
  const nextPath =
    rawNext.startsWith("/") && !rawNext.startsWith("//") ? rawNext : "/";

  if (isAuthenticated) {
    return <Navigate to={nextPath} replace />;
  }

  return children;
}
