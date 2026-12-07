interface StatusBadgeProps {
  healthy: boolean;
}

export function StatusBadge({ healthy }: StatusBadgeProps) {
  return (
    <span
      className={`rounded-full px-3 py-1 text-xs font-medium ${
        healthy
          ? "bg-green-100 text-green-700"
          : "bg-red-100 text-red-700"
      }`}
    >
      {healthy ? "Healthy" : "Unavailable"}
    </span>
  );
}