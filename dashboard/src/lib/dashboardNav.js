/** Navigate to a /brief section and scroll after the route paints. */
export function navigateToBriefHash(navigate, hash, { clearView = false } = {}) {
  const path = clearView ? `/brief${hash}` : `/brief${hash}`;
  navigate(path, { replace: false });
  requestAnimationFrame(() => {
    setTimeout(() => {
      document.querySelector(hash)?.scrollIntoView({ behavior: "smooth", block: "start" });
    }, 120);
  });
}

export function scrollToHash(hash) {
  document.querySelector(hash)?.scrollIntoView({ behavior: "smooth", block: "start" });
}