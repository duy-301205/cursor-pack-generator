declare module "@phosphor-icons/react" {
  import type { ComponentType, SVGProps } from "react";

  export interface IconProps extends SVGProps<SVGSVGElement> {
    size?: number | string;
    weight?: "thin" | "light" | "regular" | "bold" | "fill" | "duotone";
    mirrored?: boolean;
  }

  export type Icon = ComponentType<IconProps>;

  export const ArrowClockwise: Icon;
  export const ArrowCounterClockwise: Icon;
  export const ArrowDown: Icon;
  export const ArrowsClockwise: Icon;
  export const ArrowUp: Icon;
  export const CaretLeft: Icon;
  export const CaretRight: Icon;
  export const CheckCircle: Icon;
  export const Clock: Icon;
  export const Crosshair: Icon;
  export const Export: Icon;
  export const Eye: Icon;
  export const EyeSlash: Icon;
  export const FilmStrip: Icon;
  export const FolderOpen: Icon;
  export const GridFour: Icon;
  export const HandGrabbing: Icon;
  export const Lightbulb: Icon;
  export const Lock: Icon;
  export const LockOpen: Icon;
  export const MagnifyingGlassMinus: Icon;
  export const MagnifyingGlassPlus: Icon;
  export const Moon: Icon;
  export const Pause: Icon;
  export const Play: Icon;
  export const Selection: Icon;
  export const ShieldCheck: Icon;
  export const Sparkle: Icon;
  export const SpinnerGap: Icon;
  export const SquareHalf: Icon;
  export const SquaresFour: Icon;
  export const Stack: Icon;
  export const Sun: Icon;
  export const UploadSimple: Icon;
  export const Warning: Icon;
  export const X: Icon;
  export const XCircle: Icon;
}
