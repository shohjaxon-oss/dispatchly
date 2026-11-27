import React from 'react';
import { ChevronDown } from 'lucide-react';

interface CustomSelectProps extends React.SelectHTMLAttributes<HTMLSelectElement> {
  label?: string;
  containerClassName?: string;
}

export function CustomSelect({
  label,
  children,
  className = '',
  containerClassName = '',
  ...props
}: CustomSelectProps) {
  return (
    <div className={`relative ${containerClassName}`}>
      {label && (
        <label className="block text-[10px] font-bold text-slate-400 uppercase tracking-wider mb-1">
          {label}
        </label>
      )}
      <div className="relative">
        <select
          {...props}
          className={`appearance-none w-full bg-[var(--color-bg)] border border-[var(--color-border)] rounded-lg pl-3 pr-8 py-2 text-xs font-semibold text-[var(--color-ink)] outline-none hover:border-[var(--color-grey)] focus:border-[var(--color-ink)] transition-colors cursor-pointer ${className}`}
        >
          {children}
        </select>
        <ChevronDown
          size={14}
          className="absolute right-2.5 top-1/2 -translate-y-1/2 text-slate-400 pointer-events-none stroke-[2.5]"
        />
      </div>
    </div>
  );
}
