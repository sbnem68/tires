import React from "react";

/**
 * Top-level crash guard so an unexpected runtime error on any driver, shop, or admin screen
 * renders a calm recovery card instead of a blank white page.
 */
export default class ErrorBoundary extends React.Component {
  constructor(props) {
    super(props);
    this.state = { hasError: false };
  }

  static getDerivedStateFromError() {
    return { hasError: true };
  }

  componentDidCatch(error, info) {
    if (typeof console !== "undefined" && typeof console.error === "function") {
      console.error("Unhandled UI error:", error, info);
    }
  }

  render() {
    if (this.state.hasError) {
      return (
        <main
          className="mx-auto flex min-h-screen max-w-lg flex-col justify-center px-6 py-16 text-left"
          role="alert"
          data-testid="app-error-boundary"
        >
          <p className="text-xs font-semibold uppercase tracking-widest text-muted-foreground">
            Tires4Today
          </p>
          <h1 className="mt-2 text-2xl font-bold tracking-tight">
            Something went wrong on this screen
          </h1>
          <p className="mt-2 text-sm leading-relaxed text-muted-foreground">
            Nothing was charged and your browser progress is safe. Reload this page or return to
            the homepage to continue.
          </p>
          <div className="mt-6 flex flex-wrap gap-3">
            <button
              type="button"
              onClick={() => window.location.reload()}
              className="t4t-btn-primary t4t-focus min-h-11 px-4 text-sm"
            >
              Reload page
            </button>
            <a
              href="/"
              className="t4t-btn-secondary t4t-focus inline-flex min-h-11 items-center px-4 text-sm"
            >
              Go to homepage
            </a>
          </div>
        </main>
      );
    }
    return this.props.children;
  }
}
