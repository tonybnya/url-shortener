export function ErrorMessage({ children, className = "" }) {
  if (!children) {
    return null;
  }

  return (
    <p
      role="alert"
      className={`border-[3px] border-[#FF0000] px-4 py-3 font-mono text-sm text-[#FF0000] ${className}`}
    >
      {children}
    </p>
  );
}
