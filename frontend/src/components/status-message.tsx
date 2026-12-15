/** Status message component for loading, empty, and error states (decision 420.8).
 * See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--420-brandlist-component.md#decisions
 */

export interface StatusMessageProps {
  variant: "loading" | "empty" | "error";
  message: string;
  actionLabel?: string;
  onAction?: () => void;
}

/** Render a status panel with an optional recovery button.
 * See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--420-brandlist-component.md#decisions
 */
export function StatusMessage({ variant, message, actionLabel, onAction }: StatusMessageProps) {
  return (
    <div className={`status-message status-message--${variant}`}>
      <p>{message}</p>
      {actionLabel && onAction && (
        <button type="button" className="status-message__action" onClick={onAction}>
          {actionLabel}
        </button>
      )}
    </div>
  );
}
