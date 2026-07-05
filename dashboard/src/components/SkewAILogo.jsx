import rootskewLogoMark from "../assets/rootskew-logo-mark-light.svg";

export function SkewAILogo({ size = 32, className = "" }) {
  return (
    <img
      src={rootskewLogoMark}
      width={size}
      height={size}
      alt=""
      aria-hidden="true"
      className={["rcai-brand-logo", className].filter(Boolean).join(" ")}
      draggable={false}
    />
  );
}