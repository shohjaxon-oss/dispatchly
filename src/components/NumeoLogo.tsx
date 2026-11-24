interface Props {
  className?: string;
  size?: 'sm' | 'md' | 'lg';
  collapsed?: boolean;
}

export function NumeoLogo({ className = '', size = 'md', collapsed = false }: Props) {
  const iconSize = size === 'sm' ? 22 : size === 'lg' ? 32 : 26;

  return (
    <div className={`flex items-center gap-2 select-none ${className}`}>
      {/* Numeo Icon: stylized 'n' with dot */}
      <svg
        width={iconSize}
        height={iconSize}
        viewBox="0 0 32 32"
        fill="none"
        xmlns="http://www.w3.org/2000/svg"
        className="shrink-0"
      >
        <path
          d="M8 24V14.5C8 10.91 10.91 8 14.5 8C18.09 8 21 10.91 21 14.5V24"
          stroke="#1D68FE"
          strokeWidth="4"
          strokeLinecap="round"
        />
        <circle cx="25" cy="7" r="2.5" fill="#1D68FE" />
      </svg>

      {!collapsed && (
        <span
          className={`font-semibold tracking-tight text-slate-900 ${
            size === 'sm' ? 'text-lg' : size === 'lg' ? 'text-2xl' : 'text-xl'
          }`}
        >
          numeo
        </span>
      )}
    </div>
  );
}
