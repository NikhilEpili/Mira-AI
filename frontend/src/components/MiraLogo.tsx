import Image from "next/image";

export const MIRA_LOGO_SRC = "/mira-logo.png";

const INTRINSIC_WIDTH = 2172;
const INTRINSIC_HEIGHT = 724;

type MiraLogoProps = {
  height?: number;
  className?: string;
  priority?: boolean;
};

export function MiraLogo({ height = 40, className = "", priority = false }: MiraLogoProps) {
  return (
    <Image
      src={MIRA_LOGO_SRC}
      alt="Mira"
      width={INTRINSIC_WIDTH}
      height={INTRINSIC_HEIGHT}
      priority={priority}
      className={`w-auto max-w-full object-contain ${className}`}
      style={{ height: `${height}px` }}
    />
  );
}