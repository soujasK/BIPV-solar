import { Loader2 } from "lucide-react";

export function Loading({ label = "Loading..." }: { label?: string }) {
  return (
    <div className="flex h-full w-full flex-col items-center justify-center gap-3 text-text-muted">
      <Loader2 size={22} className="animate-spin text-brand" />
      <span className="text-[13.5px]">{label}</span>
    </div>
  );
}

export function ErrorState({ message }: { message: string }) {
  return (
    <div className="flex h-full w-full flex-col items-center justify-center gap-2 px-6 text-center text-text-muted">
      <span className="text-[14px] font-medium text-status-critical">Something went wrong</span>
      <span className="max-w-md text-[13px] text-text-muted">{message}</span>
    </div>
  );
}
