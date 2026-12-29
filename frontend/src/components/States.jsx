import { PrimaryButton, SecondaryButton } from "./Controls";

export function LoadingState({ message = "Loading information from YOJANASETU…" }) {
  return (
    <div className="state-box" role="status" aria-live="polite">
      <div className="spinner" aria-hidden="true" />
      <p style={{ marginBottom: 0 }}>{message}</p>
    </div>
  );
}

export function EmptyState({ title, description, actionLabel, actionTo, onAction }) {
  return (
    <div className="state-box">
      <h3>{title}</h3>
      <p>{description}</p>
      {actionLabel && actionTo && <PrimaryButton to={actionTo}>{actionLabel}</PrimaryButton>}
      {actionLabel && !actionTo && onAction && (
        <SecondaryButton onClick={onAction}>{actionLabel}</SecondaryButton>
      )}
    </div>
  );
}

export function ErrorState({ title = "Something went wrong", message, onRetry }) {
  return (
    <div className="notice notice-red" role="alert" style={{ padding: "20px 24px", alignItems: "center", justifyContent: "space-between", flexWrap: "wrap" }}>
      <div>
        <span className="notice-title">{title}</span>
        <span>{message || "Unable to load data right now. Please try again."}</span>
      </div>
      {onRetry && (
        <SecondaryButton size="sm" onClick={onRetry}>
          Try again
        </SecondaryButton>
      )}
    </div>
  );
}
