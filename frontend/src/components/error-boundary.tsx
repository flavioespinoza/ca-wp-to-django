/** The last stop for an error in the component: a message with Retry in place of an empty page (decision 420.18).
 * See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--420-brandlist-component.md#decisions
 */

import { Component, type ReactNode } from "react";
import { StatusMessage } from "./status-message.tsx";

export interface ErrorBoundaryProps {
  children: ReactNode;
}

/** React catches an error while drawing only in a class, so this part is one. It is not exported: the documentation
 * would carry every method it inherits. */
class Boundary extends Component<ErrorBoundaryProps, { failed: boolean }> {
  state = { failed: false };

  static getDerivedStateFromError() {
    return { failed: true };
  }

  render() {
    if (!this.state.failed) return this.props.children;
    return (
      <StatusMessage
        variant="error"
        message="Could not load brands."
        actionLabel="Retry"
        onAction={() => window.location.reload()}
      />
    );
  }
}

/** Show the children, or the error panel once one of them has failed to draw. Retry loads the page again.
 * See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--420-brandlist-component.md#decisions
 */
export function ErrorBoundary({ children }: ErrorBoundaryProps) {
  return <Boundary>{children}</Boundary>;
}
