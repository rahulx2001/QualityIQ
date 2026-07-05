import { Link, useNavigate } from "react-router-dom";
import { SmokeyBackground, LoginForm } from "../components/ui/login-form";
import { saveSession } from "../lib/authSession";
import { getLoginUrl } from "../lib/routerBasename";

export function SignupPage() {
  const navigate = useNavigate();
  const externalLogin = getLoginUrl();

  return (
    <div className="login-page">
      <SmokeyBackground color="#7551ff" backdropBlurAmount="md" />
      <div className="login-page__content">
        <Link to="/brief" className="login-page__back">
          ← Back to dashboard
        </Link>
        <p className="login-page__demo-note">
          Demo signup — saves a local session and opens the live dashboard.
        </p>
        <LoginForm
          title="Create account"
          subtitle="Start exploring NHTSA complaint intelligence"
          signupHref={externalLogin || "/login.html"}
          signupLabel="Already have an account?"
          signupLinkText="Sign in"
          onLoginSuccess={({ email, name }) => {
            saveSession({ email, name, plan: "starter" });
            navigate("/brief", { replace: true });
          }}
        />
      </div>
    </div>
  );
}