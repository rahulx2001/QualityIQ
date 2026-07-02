import { Component } from "react";
import { AlertTriangle } from "lucide-react";

export class ErrorBoundary extends Component {
  constructor(props) {
    super(props);
    this.state = { error: null };
  }

  static getDerivedStateFromError(error) {
    return { error };
  }

  render() {
    if (this.state.error) {
      return (
        <div className="error-boundary rs-error-boundary" role="alert">
          <div className="rs-error-boundary__icon" aria-hidden="true">
            <AlertTriangle size={24} />
          </div>
          <h2>Something went wrong</h2>
          <p>{this.state.error.message || "An unexpected error occurred."}</p>
          <button
            type="button"
            className="btn btn-primary"
            onClick={() => {
              this.setState({ error: null });
              window.location.assign(
                window.location.pathname.includes("/dashboard") ? "/dashboard/brief" : "/brief",
              );
            }}
          >
            Return to dashboard
          </button>
        </div>
      );
    }
    return this.props.children;
  }
}