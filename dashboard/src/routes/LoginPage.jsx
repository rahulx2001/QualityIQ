import { useNavigate } from "react-router-dom";
import { Link } from "react-router-dom";
import { SmokeyBackground, LoginForm } from "../components/ui/login-form";
import { saveSession } from "../lib/authSession";
import { getSignupUrl } from "../lib/routerBasename";

export function LoginPage() {
  const navigate = useNavigate();
  const externalSignup = getSignupUrl();

  return (
    <div className="login-page">
      <SmokeyBackground color="#0075ff" backdropBlurAmount="md" />
      <div className="login-page__content">
        <Link to="/brief" className="login-page__back">
          ← Back to dashboard
        </Link>
        <p className="login-page__demo-note">
          Demo mode — any valid email and password signs you in. No account is created.
        </p>
        <LoginForm
          signupHref={externalSignup || "/signup.html"}
          onLoginSuccess={({ email, name }) => {
            saveSession({ email, name });
            navigate("/brief", { replace: true });
          }}
        />
      </div>
    </div>
  );
}