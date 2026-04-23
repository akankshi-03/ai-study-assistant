export function Avatar({
  label,
  tone = "primary"
}: {
  label: string;
  tone?: "primary" | "secondary";
}) {
  const palette =
    tone === "primary"
      ? "bg-primary text-primary-foreground"
      : "bg-secondary text-secondary-foreground";

  return (
    <div
      className={`flex h-10 w-10 items-center justify-center rounded-2xl text-sm font-semibold ${palette}`}
    >
      {label.slice(0, 2).toUpperCase()}
    </div>
  );
}
