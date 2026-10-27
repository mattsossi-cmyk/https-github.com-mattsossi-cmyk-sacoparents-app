// Align's Privacy Policy page: a bare Align address (home page) is pointed at /privacy-policy.
export function alignPrivacyUrl(base) {
  if (!base) return base;
  try {
    const u = new URL(base);
    if (u.pathname === "/" || u.pathname === "") u.pathname = "/privacy-policy";
    return u.href;
  } catch {
    return base;
  }
}
