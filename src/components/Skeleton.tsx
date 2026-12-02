/**
 * Skeleton loading components (Step UI).
 * - Uses `.sk` CSS class: grey opacity-pulse, NO colours
 * - Matches real element shapes exactly to avoid layout shift
 */

interface SkeletonProps {
  className?: string;
}

export function Skeleton({ className = '' }: SkeletonProps) {
  return <div className={`sk ${className}`} aria-hidden="true" />;
}

/** Matches a row in the Load Hub list */
export function LoadRowSkeleton() {
  return (
    <div className="flex items-center justify-between gap-4 border-b border-[var(--color-border)] px-4 py-3.5">
      <div className="flex items-center gap-3">
        <Skeleton className="h-8 w-8 rounded-full" />
        <div className="space-y-1.5">
          <Skeleton className="h-3 w-48" />
          <Skeleton className="h-2.5 w-24" />
        </div>
      </div>
      <div className="flex items-center gap-4">
        <Skeleton className="h-3 w-16" />
        <Skeleton className="h-4 w-20" />
        <Skeleton className="h-7 w-24 rounded-lg" />
      </div>
    </div>
  );
}

/** Matches the LoadCard detail panel */
export function LoadCardSkeleton() {
  return (
    <div className="flex flex-col gap-4 p-4">
      <Skeleton className="h-5 w-2/3" />
      <Skeleton className="h-3.5 w-1/2" />
      <div className="mt-2 space-y-2">
        <Skeleton className="h-3 w-full" />
        <Skeleton className="h-3 w-full" />
        <Skeleton className="h-3 w-3/4" />
      </div>
      <div className="mt-4 grid grid-cols-3 gap-3">
        <Skeleton className="h-14 rounded-lg" />
        <Skeleton className="h-14 rounded-lg" />
        <Skeleton className="h-14 rounded-lg" />
      </div>
      <Skeleton className="mt-2 h-24 rounded-lg" />
      <Skeleton className="h-9 rounded-lg" />
    </div>
  );
}

/** Matches a sidebar nav item */
export function SidebarNavSkeleton() {
  return (
    <div className="space-y-1 px-3 pt-3">
      {[1, 2, 3, 4, 5].map((i) => (
        <div key={i} className="flex items-center gap-3 rounded-lg px-3 py-2">
          <Skeleton className="h-4 w-4 rounded-lg" />
          <Skeleton className="h-3 w-28" />
        </div>
      ))}
    </div>
  );
}

/** Matches a data table row */
export function TableRowSkeleton({ cols = 5 }: { cols?: number }) {
  return (
    <tr>
      {Array.from({ length: cols }).map((_, i) => (
        <td key={i} className="px-4 py-3">
          <Skeleton className="h-3 w-full" />
        </td>
      ))}
    </tr>
  );
}

/** Matches a modal form with label+input pairs */
export function FormSkeleton({ rows = 4 }: { rows?: number }) {
  return (
    <div className="space-y-4 p-4">
      {Array.from({ length: rows }).map((_, i) => (
        <div key={i} className="space-y-1.5">
          <Skeleton className="h-2.5 w-24" />
          <Skeleton className="h-9 w-full rounded-lg" />
        </div>
      ))}
      <Skeleton className="mt-2 h-9 w-full rounded-lg" />
    </div>
  );
}

/** Matches a stat card (MarketIntel / Dashboard) */
export function StatCardSkeleton() {
  return (
    <div className="rounded-lg border border-[var(--color-border)] p-4">
      <Skeleton className="mb-2 h-2.5 w-20" />
      <Skeleton className="h-6 w-32" />
      <Skeleton className="mt-2 h-2.5 w-16" />
    </div>
  );
}

/** Matches the DriverPanel */
export function DriverPanelSkeleton() {
  return (
    <div className="flex flex-col gap-4 p-4">
      <Skeleton className="h-4 w-32" />
      <div className="space-y-2 rounded-lg border border-[var(--color-border)] p-3">
        <Skeleton className="h-3.5 w-40" />
        <Skeleton className="h-2.5 w-24" />
      </div>
      <div className="space-y-2 rounded-lg border border-[var(--color-border)] p-3">
        <Skeleton className="h-3 w-full" />
        <Skeleton className="h-3 w-3/4" />
        <Skeleton className="mt-2 h-7 w-full rounded-lg" />
      </div>
    </div>
  );
}
