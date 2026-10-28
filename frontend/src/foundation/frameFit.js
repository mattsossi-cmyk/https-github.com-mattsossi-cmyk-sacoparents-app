// Same-site frames grow to their content, so the page scrolls normally on phones (no scroll inside a scroll).
export function fitFrame(frame) {
  const win = frame && frame.contentWindow;
  if (!win || !win.document || !win.document.body) return () => {};
  const body = win.document.body;
  const fit = () => {
    frame.style.height = `${Math.ceil(body.getBoundingClientRect().height) + 8}px`;
  };
  const ro = new win.ResizeObserver(fit);
  ro.observe(body);
  fit();
  return () => ro.disconnect();
}
