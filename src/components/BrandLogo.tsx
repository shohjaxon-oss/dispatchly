interface Props {
  className?: string;
  size?: 'sm' | 'md' | 'lg';
  collapsed?: boolean;
  showText?: boolean;
}

export function BrandLogo({
  className = '',
  size = 'md',
  collapsed = false,
  showText = true,
}: Props) {
  const iconSize = size === 'sm' ? 22 : size === 'lg' ? 32 : 26;

  return (
    <div className={`flex items-center gap-2 select-none ${className}`}>
      <svg
        width={iconSize}
        height={iconSize}
        viewBox="0 0 32 32"
        fill="none"
        xmlns="http://www.w3.org/2000/svg"
        className="shrink-0"
        aria-hidden="true"
      >
        <rect x="3" y="3" width="26" height="26" rx="7" fill="#1D68FE" />
        <path
          d="M10 10L16 17.5L22 10M16 17.5V23"
          stroke="#FFFFFF"
          strokeWidth="2.8"
          strokeLinecap="round"
          strokeLinejoin="round"
        />
      </svg>

      {!collapsed && showText && (
        <span
          className={`font-bold tracking-tight text-slate-900 dark:text-white ${
            size === 'sm' ? 'text-base' : size === 'lg' ? 'text-xl' : 'text-lg'
          }`}
        >
          YOLBARS
        </span>
      )}
    </div>
  );
}
