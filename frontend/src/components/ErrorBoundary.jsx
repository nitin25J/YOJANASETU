import React from "react";

export class ErrorBoundary extends React.Component {
  constructor(props) {
    super(props);
    this.state = { hasError: false, errorMessage: "" };
  }

  static getDerivedStateFromError(error) {
    return {
      hasError: true,
      errorMessage: error?.message || "An unexpected error occurred while rendering this page.",
    };
  }

  componentDidCatch(error) {
    // Keep visible in console for debugging without exposing secrets
    console.error("YOJANASETU ErrorBoundary caught:", error);
  }

  render() {
    if (this.state.hasError) {
      return (
        <div className="container-narrow" style={{ paddingTop: 64, paddingBottom: 64 }}>
          <div className="surface" style={{ padding: 32, textAlign: "center" }}>
            <h1 style={{ fontFamily: "var(--font-display)", marginBottom: 12 }}>
              Something went wrong
            </h1>
            <p style={{ color: "var(--color-text-secondary)", marginBottom: 20 }}>
              {this.state.errorMessage}
            </p>
            <button
              type="button"
              className="btn btn-primary"
              onClick={() => {
                this.setState({ hasError: false, errorMessage: "" });
                window.location.reload();
              }}
            >
              Reload page
            </button>
          </div>
        </div>
      );
    }
    return this.props.children;
  }
}
