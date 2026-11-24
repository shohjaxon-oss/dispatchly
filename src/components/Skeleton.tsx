interface SkeletonProps {
  className?: string;
}

export function Skeleton({ className = '' }: SkeletonProps) {
  return (
    <div
      className={`animate-pulse bg-slate-200/70 rounded-lg ${className}`}
    />
  );
}

export function LoadRowSkeleton() {
  return (
    <div className="p-4 border-b border-slate-100 flex items-center justify-between gap-4">
      <div className="flex items-center gap-3">
        <Skeleton className="w-8 h-8 rounded-full" />
        <div className="space-y-1.5">
          <Skeleton className="w-48 h-3.5" />
          <Skeleton className="w-24 h-2.5" />
        </div>
      </div>
      <div className="flex items-center gap-4">
        <Skeleton className="w-16 h-3" />
        <Skeleton className="w-20 h-4" />
        <Skeleton className="w-24 h-8 rounded-xl" />
      </div>
    </div>
  );
}
