# UI probe body (iter 189) is inlined in the browser tool; this file documents the sheet-label check JS.
SHEET_JS = """() => Array.from(document.querySelectorAll('.sheet')).map(s => {
  const h = s.querySelector('.section-title'); const t = s.innerText;
  const tag = (t.match(/(Amendment draft · Version \\d+|Draft · Version \\d+|Signed · Version ID [^\\n]+)/) || [null])[0];
  const mark = (t.match(/AMENDMENT DRAFT – not signed yet|DRAFT – not legally binding/i) || [null])[0];
  return (h ? h.innerText : '?') + ' :: ' + tag + ' :: ' + mark; })"""
