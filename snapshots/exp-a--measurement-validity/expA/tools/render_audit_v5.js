// Runs in Chromium on a local, static fixture. HTML IDs locate fields; the
// decoded DOM text is a browser diagnostic, not an independent image read.
function auditSnapshot() {
  const pages = [...document.querySelectorAll('.page')];
  const roots = pages.length ? pages : [document.body];
  const box = r => [r.left, r.top, r.right, r.bottom];
  function visible(e) {
    if (!e || !e.getClientRects().length) return false;
    for (let a=e; a; a=a.parentElement) {
      const s=getComputedStyle(a);
      if (s.display==='none'||s.visibility!=='visible'||Number(s.opacity)===0) return false;
    }
    return true;
  }
  function textRanges(root) {
    const tw=document.createTreeWalker(root,NodeFilter.SHOW_TEXT);
    const result=[];
    for(let n; (n=tw.nextNode());) {
      if (!n.textContent.trim()||!visible(n.parentElement)||n.parentElement.closest('script,style')) continue;
      const rg=document.createRange();
      rg.selectNodeContents(n);
      for(const r of rg.getClientRects()) if(r.width&&r.height) result.push(r);
    }
    return result;
  }
  const desc=roots.map(root=>{
    const r=root.getBoundingClientRect();
    const ranges=textRanges(root);
    const limit=r.top+r.width*1.414*1.03;
    return {box:box(r), height_ratio:r.height/r.width,
            page_overflow:r.height>r.width*1.414*1.03 || ranges.some(t=>t.bottom>limit),
            overflowing_text_fragments:ranges.filter(t=>t.bottom>limit).length};
  });
  const fields=[...document.querySelectorAll('[data-field]')].map(e=>{
    const parent=e.closest('td,th')||e;
    const r=e.getBoundingClientRect(), pr=parent.getBoundingClientRect();
    const slot=visible(parent) && pr.width>0 && pr.height>0;
    const page=roots.findIndex(root=>root.contains(e));
    let clipped=false;
    for (const t of textRanges(e)) {
      for(let a=e; a && a!==document.body;a=a.parentElement) {
        const s=getComputedStyle(a), ar=a.getBoundingClientRect();
        const cut=v=>['hidden','clip','scroll','auto'].includes(v);
        if ((cut(s.overflowX)&&(t.left<ar.left-1||t.right>ar.right+1)) ||
            (cut(s.overflowY)&&(t.top<ar.top-1||t.bottom>ar.bottom+1))) clipped=true;
      }
    }
    const raw=e.textContent.trim();
    const ranges=textRanges(e);
    const state=raw&&!ranges.length?'empty':clipped?'unreadable':raw?'filled':'empty';
    return {id:e.dataset.field, slot, page, box:box(slot?pr:r),
            text_boxes:ranges.map(box), state, value:state==='filled'?raw:''};
  });
  return {pages:desc, fields};
}
