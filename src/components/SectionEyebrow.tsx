import { cn } from "@/lib/utils";

export function SectionEyebrow({ label, className }: { label: string; className?: string }) {
  return (
    <div className={cn("flex items-center gap-3", className)}>
      <span className="h-px w-10 bg-foreground/40" />
      <span className="text-xs uppercase tracking-widest-xl text-muted-foreground">{label}</span>
    </div>
  );
}
