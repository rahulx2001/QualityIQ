export function PlaceholderPanel({ icon: Icon, title, description, action, variant = "default" }) {
  return (
    <div className={`rs-placeholder rs-placeholder--${variant}`}>
      <div className="rs-placeholder__glow" aria-hidden="true" />
      {Icon && (
        <div className="rs-placeholder__icon" aria-hidden="true">
          <Icon size={28} strokeWidth={1.75} />
        </div>
      )}
      <h2 className="rs-placeholder__title">{title}</h2>
      <p className="rs-placeholder__desc">{description}</p>
      {action}
    </div>
  );
}