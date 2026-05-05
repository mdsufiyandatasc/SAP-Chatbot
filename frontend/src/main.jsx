import React, { StrictMode, Component } from "react";
import { createRoot } from "react-dom/client";
import App from "./App.jsx";
import "./index.css";

// --- Simple Error Boundary ---
class ErrorBoundary extends Component {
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
        <main style={{ padding: 24, fontFamily: "sans-serif", color: "#0f172a" }}>
          <h1 style={{ margin: "0 0 8px", fontSize: 24 }}>Frontend Error</h1>
          <p style={{ margin: "0 0 12px" }}>The application encountered an unexpected error:</p>
          <pre style={{ whiteSpace: "pre-wrap", background: "#fee2e2", border: "1px solid #fecaca", borderRadius: 8, padding: 12 }}>
            {this.state.error.message}
          </pre>
        </main>
      );
    }
    return this.props.children;
  }
}

createRoot(document.getElementById("root")).render(
  <StrictMode>
    <ErrorBoundary>
      <App />
    </ErrorBoundary>
  </StrictMode>
);
