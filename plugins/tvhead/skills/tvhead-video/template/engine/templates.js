// Five reusable title and diagram layouts. Typography follows the timeline.
const TEMPLATE_PALETTES = {
  minimal: ['#f4f0e7', '#211c1a', '#f04b24', '#73655d'],
  paper: ['#f7f0dc', '#152448', '#264fdb', '#dfa717'],
  stack: ['#132920', '#f9efce', '#f6c463', '#6f9884'],
  street: ['#16121f', '#fff8e4', '#d2ff3f', '#ee4ab1'],
  layers: ['#102833', '#edfbfb', '#53e6dc', '#f9ab59'],
};
function templateFrame(t) {
  const kind = TL.template;
  if (!kind) return null;
  const [bg, ink, color, alt] = TEMPLATE_PALETTES[kind];
  const accent = /^#[0-9a-f]{6}$/i.test(TL.finish?.accent) ? TL.finish.accent : color;
  const i = sceneIndex(t), sc = TL.scenes[i], card = sc.card;
  if (!card) return null;
  const time = Math.max(0, t - sc.from), progress = Math.min(1, time / Math.max(.3, sc.to - sc.from));
  const appear = delay => Math.max(0, Math.min(1, (time - delay) * 4));
  const left = W * .105, available = W - 2 * left, banner = H * .17;
  const unit = Math.min(W, H);
  const titleSize = unit * (kind === 'street' ? .136 : .107);
  const ending = i === TL.scenes.length - 1 && TL.finish?.cta && TL.finish.text;
  const heading = card.title;
  const mini = String(i + 1).padStart(2, '0') + ' / ' + String(TL.scenes.length).padStart(2, '0');
  const label = (value, x, y, size, fill = ink, attrs = '') => '<text x="' + x + '" y="' + y + '" fill="' + fill +
    '" font-family="Arial, sans-serif" font-weight="800" font-size="' + size + '" ' + attrs + '>' + esc(value) + '</text>';
  const rect = (x, y, w, h, fill, extra = '') => '<rect x="' + x + '" y="' + y + '" width="' + w + '" height="' + h + '" fill="' + fill + '" ' + extra + '/>';
  const line = (x1,y1,x2,y2,stroke,w=2) => '<line x1="' + x1 + '" x2="' + x2 + '" y1="' + y1 + '" y2="' + y2 +
    '" stroke="' + stroke + '" stroke-width="' + w + '"/>';
  const dots = (step, fill, opacity) => '<defs><pattern id="template-dots" width="' + step + '" height="' + step +
    '" patternUnits="userSpaceOnUse"><circle cx="2" cy="2" r="1.1" fill="' + fill + '"/></pattern></defs>' +
    rect(0, 0, W, H, 'url(#template-dots)', 'opacity="' + opacity + '"');
  const caption = (value, x, y, max, size, fill = ink, spacing = 1.02, lines = 3) => {
    const limit = Math.max(9, Math.floor(max / (size * .635))), wrapped = [];
    let line = '';
    for (const word of String(value || '').split(/\s+/).filter(Boolean)) {
      if ((line + ' ' + word).trim().length > limit && line) { wrapped.push(line); line = word; }
      else line = (line + ' ' + word).trim();
    }
    if (line) wrapped.push(line);
    if (wrapped.length > lines) wrapped[lines - 1] = wrapped[lines - 1].slice(0, Math.max(5, limit - 1)) + '…';
    return wrapped.slice(0, lines).map((text,j) => {
      const px = Math.min(size, max / Math.max(1, text.length * .62));
      return label(text, x, y + j * size * spacing, px, fill);
    }).join('');
  };
  const lower = PORTRAIT ? H * .53 : H * .55;
  const lowerWidth = available * (sc.presenter ? .63 : .95);
  const details = (start, width = lowerWidth) => {
    const rows = card.items.length ? card.items : card.detail ? [card.detail] : [];
    return rows.map((row,j) => {
      const yy = start + j * unit * .061;
      return '<g opacity="' + appear(.16 + j * .12) + '">' + label('•', left, yy, unit * .029, accent) +
        caption(row, left + unit * .035, yy, width - unit * .043, unit * .029, ink, 1, 1) + '</g>';
    }).join('');
  };
  let art = rect(0,0,W,H,bg);
  if (ending && progress > .59) {
    const cardW = available * (sc.presenter ? .69 : 1);
    const y = H * .34, height = Math.min(H * .33, unit * .36);
    const rgb = accent.slice(1).match(/../g).map(value => parseInt(value,16));
    const onAccent = rgb[0]*.299 + rgb[1]*.587 + rgb[2]*.114 > 144 ? '#1d1822' : '#fffaf0';
    const op = Math.min(1,(progress-.59)*12);
    return art + '<g opacity="' + op + '" transform="translate(0 ' + (1-op)*24 + ')">' +
      rect(left,y,cardW,height,accent,'rx="18"') +
      caption(ending,left+unit*.043,y+unit*.106,cardW-unit*.086,unit*.068,onAccent,1.05,3) + '</g>';
  }
  if (kind === 'minimal') {
    const track = left + available * .86;
    art += label(card.kicker || mini, left, banner, unit * .026, alt);
    art += caption(heading, left, H * .305, available, titleSize);
    art += line(left,lower,track,lower,'#d7cbbd',3);
    const x = left + (track - left) * (.08 + .9 * Math.sin(progress * Math.PI / 2));
    art += line(left,lower,x,lower,accent,4) + '<circle cx="' + x + '" cy="' + lower + '" r="' + unit * .018 + '" fill="' + accent + '"/>';
    art += details(lower + unit * .077);
  } else if (kind === 'paper') {
    art += dots(19, ink, .18) + label(card.kicker || mini, left,banner,unit*.029,accent);
    art += rect(left - 9,H*.229,available*.82*appear(.05), unit*.055,'#f8d84d','transform="rotate(-2 ' + left + ' ' + H*.229 + ')" opacity=".8"');
    art += caption(heading, left,H*.29,available,titleSize,ink);
    const rows = card.items.length ? card.items : card.detail ? [card.detail] : [heading];
    art += rows.map((row,j) => {
      const y = lower - unit*.013 + j*unit*.072, op = appear(.2 + j*.16);
      return '<g opacity="' + op + '" transform="translate(' + 16*(1-op) + ' 0)">' +
        rect(left,y,lowerWidth,unit*.059,'#fffaf0','rx="4" stroke="#d4c7a6"') +
        label('✓',left+unit*.014,y+unit*.04,unit*.028,accent) +
        caption(row,left+unit*.052,y+unit*.04,lowerWidth-unit*.075,unit*.029,ink,1,1) + '</g>';
    }).join('');
  } else if (kind === 'stack') {
    art += dots(23, alt, .36) + label(card.kicker || mini,left,banner,unit*.027,accent);
    art += caption(heading,left,H*.27,available,titleSize*.86,ink);
    const rows = TL.scenes.slice(Math.max(0,i-3),i+1).map(scene => scene.card.title);
    const step = unit*.071, base = H*(PORTRAIT ? .722 : .776);
    art += line(left,base+8,left+lowerWidth,base+8,accent,2);
    art += rows.map((row,j) => {
      const y = base - (j+1)*step, active = j===rows.length-1, op = active ? appear(.05) : 1;
      return '<g opacity="' + op + '" transform="translate(0 ' + -36*(1-op) + ')">' +
        rect(left+unit*.042,y,lowerWidth-unit*.041,step-4,active ? accent : ink) +
        label(String(i+2-rows.length+j).padStart(2,'0'),left,y+step*.65,unit*.024,accent) +
        caption(row,left+unit*.067,y+step*.68,lowerWidth-unit*.085,unit*.04,bg,1,1) + '</g>';
    }).join('');
  } else if (kind === 'street') {
    art += dots(13, '#f4a8f4', .23);
    art += '<g transform="rotate(-4 ' + left + ' ' + banner + ')">' + rect(left-8,banner-unit*.036,unit*.4,unit*.06,alt) +
      label(card.kicker || mini,left,banner+unit*.008,unit*.032,bg) + '</g>';
    const ox = 13 * Math.max(0,1-time*5), title = heading.toLocaleUpperCase(TL.lang);
    const rendered = caption(title,left+ox,H*.32,available,titleSize,accent,.91,4);
    const sweep = Math.min(1,.17+time*3.6), stripe = H*(PORTRAIT ? .64 : .69);
    art += '<defs><clipPath id="poster-sweep">' + rect(left-2,H*.20,available*sweep+21,H*.49,'#fff') + '</clipPath></defs>' +
      '<g clip-path="url(#poster-sweep)">' + rendered + '</g>';
    art += '<g transform="rotate(6 ' + left + ' ' + stripe + ')">' + line(left,stripe,left+lowerWidth*.75*sweep,stripe,alt,unit*.018) + '</g>';
    if (card.detail) art += caption(card.detail,left,stripe+unit*.067,lowerWidth,unit*.033,ink,1.12,2);
  } else if (kind === 'layers') {
    art += dots(21, accent, .24) + label(card.kicker || mini,left,banner,unit*.027,accent);
    art += caption(heading,left,H*.29,available,titleSize*.91,ink);
    const cx = left + lowerWidth*.43, cy = H*(PORTRAIT ? .676 : .716), half = Math.min(lowerWidth*.43,unit*.24), depth = half*.36;
    const ring = '<ellipse cx="' + cx + '" cy="' + (cy+depth*1.25) + '" rx="' + half*1.3 + '" ry="' + depth*1.06 +
      '" fill="none" stroke="' + accent + '" opacity=".5" stroke-dasharray="4 8"/>';
    art += ring;
    const poly = (pts, fill) => '<polygon points="' + pts.map(p => p.join(',')).join(' ') + '" fill="' + fill + '" stroke="#4aa5a1" stroke-width="1.4"/>';
    for (let j = 0; j < 4; j++) {
      const yy = cy - j*(unit*.018 + unit*.042*Math.sin(Math.PI * Math.min(.95,progress+.17)));
      const d = unit*.023, active = j===i%4, a=[cx-half,yy], b=[cx,yy-depth], c=[cx+half,yy], e=[cx,yy+depth];
      art += poly([a,e,[e[0], e[1]+d],[a[0],a[1]+d]],'#1b6167') +
        poly([e,c,[c[0],c[1]+d],[e[0],e[1]+d]],'#0e3c4b') + poly([a,b,c,e],active?accent:'#1e5964');
      if (active) art += line(cx+half*.3,yy,cx+half*.96,yy-unit*.09,alt,2) + '<circle cx="' + (cx+half*.3) + '" cy="' + yy + '" r="4" fill="' + alt + '"/>';
    }
    if (card.detail) art += caption(card.detail,left,H*.475,lowerWidth,unit*.032,ink,1.12,2);
  }
  return art;
}
