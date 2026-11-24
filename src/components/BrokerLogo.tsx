interface Props {
  name: string;
  size?: 'sm' | 'md' | 'lg';
  className?: string;
  showName?: boolean;
}

export function BrokerLogo({ name, size = 'sm', className = '', showName = true }: Props) {
  const iconSize = size === 'sm' ? 'w-4 h-4' : size === 'lg' ? 'w-6 h-6' : 'w-5 h-5';

  const renderIcon = () => {
    const key = name.toLowerCase();

    if (key.includes('tql')) {
      return (
        <span className={`${iconSize} rounded-full bg-[#003884] text-white font-extrabold text-[8px] flex items-center justify-center tracking-tighter`}>
          TQL
        </span>
      );
    }
    if (key.includes('nolan')) {
      return (
        <span className={`${iconSize} rounded-full bg-[#E5A823] text-black font-extrabold text-[8px] flex items-center justify-center`}>
          NTG
        </span>
      );
    }
    if (key.includes('robinson')) {
      return (
        <span className={`${iconSize} rounded-full bg-[#00518A] text-white font-bold text-[8px] flex items-center justify-center`}>
          CHR
        </span>
      );
    }
    if (key.includes('arrive')) {
      return (
        <span className={`${iconSize} rounded-full bg-[#008542] text-white font-bold text-[8px] flex items-center justify-center`}>
          ▲
        </span>
      );
    }
    if (key.includes('emerge')) {
      return (
        <span className={`${iconSize} rounded-full bg-[#3B28CC] text-white font-bold text-[8px] flex items-center justify-center`}>
          E
        </span>
      );
    }
    if (key.includes('echo')) {
      return (
        <span className={`${iconSize} rounded-full bg-[#0074BC] text-white font-extrabold text-[8px] flex items-center justify-center`}>
          ECHO
        </span>
      );
    }
    if (key.includes('spot')) {
      return (
        <span className={`${iconSize} rounded-full bg-[#D92D20] text-white font-bold text-[8px] flex items-center justify-center`}>
          ●
        </span>
      );
    }
    if (key.includes('rxo')) {
      return (
        <span className={`${iconSize} rounded-full bg-[#FF4500] text-white font-extrabold text-[8px] flex items-center justify-center`}>
          RXO
        </span>
      );
    }
    if (key.includes('convoy')) {
      return (
        <span className={`${iconSize} rounded-full bg-[#12B76A] text-white font-bold text-[8px] flex items-center justify-center`}>
          C
        </span>
      );
    }
    if (key.includes('uber')) {
      return (
        <span className={`${iconSize} rounded-full bg-[#000000] text-white font-bold text-[8px] flex items-center justify-center`}>
          UBR
        </span>
      );
    }
    if (key.includes('mode')) {
      return (
        <span className={`${iconSize} rounded-full bg-[#1570EF] text-white font-bold text-[8px] flex items-center justify-center`}>
          M
        </span>
      );
    }
    if (key.includes('hunt') || key.includes('j.b.')) {
      return (
        <span className={`${iconSize} rounded-full bg-[#F59E0B] text-black font-extrabold text-[8px] flex items-center justify-center`}>
          JBH
        </span>
      );
    }
    if (key.includes('knx') || key.includes('knight')) {
      return (
        <span className={`${iconSize} rounded-full bg-[#7A271A] text-white font-extrabold text-[8px] flex items-center justify-center`}>
          KNX
        </span>
      );
    }
    if (key.includes('schneider')) {
      return (
        <span className={`${iconSize} rounded-full bg-[#F36F21] text-white font-bold text-[8px] flex items-center justify-center`}>
          S
        </span>
      );
    }
    if (key.includes('truckstop')) {
      return (
        <span className={`${iconSize} rounded-full bg-[#E02424] text-white font-bold text-[8px] flex items-center justify-center`}>
          TS
        </span>
      );
    }
    if (key.includes('dat')) {
      return (
        <span className={`${iconSize} rounded-full bg-[#0B4079] text-white font-extrabold text-[8px] flex items-center justify-center`}>
          DAT
        </span>
      );
    }
    if (key.includes('numeo')) {
      return (
        <span className={`${iconSize} rounded-full bg-[#1D68FE] text-white font-bold text-[9px] flex items-center justify-center`}>
          n
        </span>
      );
    }

    return (
      <span className={`${iconSize} rounded-full bg-slate-800 text-white font-bold text-[8px] flex items-center justify-center`}>
        {name.slice(0, 2).toUpperCase()}
      </span>
    );
  };

  return (
    <div className={`inline-flex items-center gap-1.5 shrink-0 ${className}`}>
      {renderIcon()}
      {showName && <span className="font-semibold text-slate-700 text-xs">{name}</span>}
    </div>
  );
}
