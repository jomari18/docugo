export function WakeBanner({ failed }: { failed: boolean }) {
  return (
    <div
      role="status"
      className="flex items-center gap-3 rounded-2xl border border-accent/40 bg-accent/10 px-4 py-3 text-sm text-fg"
    >
      {!failed && (
        <span className="size-2.5 animate-pulse rounded-full bg-accent" aria-hidden="true" />
      )}
      {failed
        ? "The server didn't wake up. Please refresh the page in a minute."
        : "Waking up the server… (up to a minute on the free plan)"}
    </div>
  );
}
