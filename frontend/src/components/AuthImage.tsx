import { useAuthBlobUrl } from "../api/hooks";

interface AuthImageProps {
  src: string | null | undefined;
  alt: string;
  className?: string;
  style?: React.CSSProperties;
  width?: number;
  height?: number;
  pixelated?: boolean;
  cacheBust?: string | number;
  fallback?: React.ReactNode;
}

export function AuthImage({
  src,
  alt,
  className = "",
  style,
  width,
  height,
  pixelated = true,
  cacheBust,
  fallback = null,
}: AuthImageProps) {
  const { blobUrl, loading, error } = useAuthBlobUrl(src, cacheBust);

  if (!src || error) {
    return <>{fallback}</>;
  }

  if (loading && !blobUrl) {
    return (
      <div
        className={`animate-pulse ${className}`}
        style={{
          width: width ?? "100%",
          height: height ?? "100%",
          background: "var(--surface-elevated)",
          ...style,
        }}
        aria-busy="true"
        aria-label={alt}
      />
    );
  }

  if (!blobUrl) return <>{fallback}</>;

  return (
    <img
      src={blobUrl}
      alt={alt}
      width={width}
      height={height}
      className={`${pixelated ? "pixelated" : ""} ${className}`}
      style={style}
    />
  );
}
