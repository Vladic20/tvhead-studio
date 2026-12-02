// Five reusable title and diagram layouts. Typography follows the timeline.
const TEMPLATE_PALETTES = {
  minimal: ['#f4f0e7', '#211c1a', '#f04b24', '#73655d'],
  paper: ['#f7f0dc', '#152448', '#264fdb', '#dfa717'],
  stack: ['#132920', '#f9efce', '#f6c463', '#6f9884'],
  street: ['#16121f', '#fff8e4', '#d2ff3f', '#ee4ab1'],
  layers: ['#191816', '#fff3de', '#ff8653', '#d2bd9e'],
};
function templateFrame(t) {
  const kind = TL.template;
  if (!kind) return null;
  const i = sceneIndex(t), sc = TL.scenes[i], card = sc.card;
  if (!card) return null;
  const [bg, ink, color, alt] = kind === 'layers' && !card.visual
    ? ['#102833', '#edfbfb', '#53e6dc', '#f9ab59'] : TEMPLATE_PALETTES[kind];
  const accent = /^#[0-9a-f]{6}$/i.test(TL.finish?.accent) ? TL.finish.accent : color;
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
  const stage = presenterStage(sc);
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
    const cardW = stage ? (PORTRAIT ? available : stage.contentRight - left) : available * (sc.presenter ? .69 : 1);
    const y = H * (stage && PORTRAIT ? .41 : .34), height = Math.min(H * .33, unit * .36);
    const rgb = accent.slice(1).match(/../g).map(value => parseInt(value,16));
    const onAccent = rgb[0]*.299 + rgb[1]*.587 + rgb[2]*.114 > 144 ? '#1d1822' : '#fffaf0';
    const op = Math.min(1,(progress-.59)*12);
    return art + '<g opacity="' + op + '" transform="translate(0 ' + (1-op)*24 + ')">' +
      rect(left,y,cardW,height,accent,'rx="18"') +
      caption(ending,left+unit*.043,y+unit*.106,cardW-unit*.086,unit*.068,onAccent,1.05,3) + '</g>';
  }
  if (card.visual) return art + evidenceFrame({
    card, kind, bg, ink, accent, alt, left, available, unit, mini, sc, stage, progress, appear, rect, line, label, caption, dots,
  });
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

function evidenceFrame({ card, kind, bg, ink, accent, alt, left, available, unit, mini, sc, stage, progress, appear, rect, line, label, caption, dots }) {
  const visual = card.visual;
  const paper = kind === 'layers' ? '#f6e8ce' : ink;
  const paperInk = kind === 'layers' ? '#241b16' : bg;
  const top = H * (visual.type === 'metric' ? (stage && PORTRAIT ? .39 : .37) : stage && PORTRAIT ? .416 : .398);
  const titleWidth = stage ? stage.contentRight - left : available;
  const width = stage ? (PORTRAIT ? available : titleWidth) : available * (sc.presenter ? .77 : 1);
  const height = H * (PORTRAIT ? .315 : .36);
  const ease = x => 1 - (1 - x) ** 3;
  const beat = Math.min(.60, (sc.to - sc.from) * .105);
  const reveal = (markup, delay, dx = 0) => {
    const p = ease(appear(delay));
    return '<g opacity="' + p + '" transform="translate(' + dx * (1 - p) + ' ' + (1 - p) * unit * .022 + ')">' + markup + '</g>';
  };
  const measure = (str, max, size, mono = false) => {
    const est = mono ? .62 : .66;
    return Math.min(size, max / Math.max(1, str.length * est));
  };
  const fitted = (str, x, y, max, size, fill, mono = false) =>
    label(str, x, y, measure(str, max, size, mono), fill, mono ? 'style="font-family:Consolas,monospace;font-weight:600"' : '');
  const gutter = unit * .033;
  const idx = card.kicker || mini;
  const arrow = (x1, y1, x2, y2) => {
    const d = unit * .011;
    const angle = Math.atan2(y2 - y1, x2 - x1);
    const point = [x2, y2], leftTip = [x2 - d * Math.cos(angle - .55), y2 - d * Math.sin(angle - .55)];
    const rightTip = [x2 - d * Math.cos(angle + .55), y2 - d * Math.sin(angle + .55)];
    return line(x1, y1, x2, y2, accent, 2.5) + '<polygon points="' +
      [point, leftTip, rightTip].map(pt => pt.join(',')).join(' ') + '" fill="' + accent + '"/>';
  };
  const panel = (x, y, w, h, fill, stroke) => {
    const shift = unit * .013;
    const edge = kind === 'layers' ? rect(x + shift, y + shift, w, h, bg, 'stroke="' + alt + '" opacity=".45"')
      : kind === 'stack' ? rect(x + shift * 1.5, y + shift, w, h, alt) + rect(x + shift*.75, y + shift*.5, w, h, bg, 'stroke="' + alt + '"')
      : '';
    return edge + rect(x, y, w, h, fill, stroke ? 'stroke="' + stroke + '" stroke-width="2"' : '');
  };
  let art = kind === 'minimal' ? '' : dots(kind === 'street' ? 13 : 23, alt, .2);
  if (kind === 'paper') {
    for (let y = H*.105; y < H*.9; y += unit*.061) art += line(left, y, left + available, y, '#dfd1af', 1);
    art += rect(left - unit*.013, H*.235, available*.67*ease(appear(.04)), unit*.064, '#f4d257',
      'transform="rotate(-2 ' + left + ' ' + H*.235 + ')" opacity=".7"');
  }
  art += line(left, H*.112, left + available, H*.112, alt, 1);
  if (kind === 'street') {
    art += '<g transform="rotate(-4 ' + left + ' ' + H*.151 + ')">' +
      rect(left - unit*.008, H*.127, Math.min(available, unit*.06 + idx.length*unit*.022), unit*.039, accent) +
      label(idx, left, H*.151, unit*.028, bg, 'letter-spacing="1.5"') + '</g>';
  } else {
    art += label(idx, left, H*.151, unit*.028, ink, 'letter-spacing="1.5"');
    art += rect(left + available - unit*.08, H*.139, unit*.08, unit*.01, accent);
  }
  const titleY = H * .233;
  const title = kind === 'street' ? card.title.toLocaleUpperCase(TL.lang) : card.title;
  art += reveal(caption(title, left, titleY, titleWidth, unit * (stage && PORTRAIT ? .073 : kind === 'street' ? .106 : .089), kind === 'street' ? accent : ink, .97, PORTRAIT ? 3 : 2), 0);
  if (visual.type === 'metric' || visual.type === 'statement') {
    const metric = visual.type === 'metric';
    const valueSize = measure(visual.value, width - gutter * 2, unit * (metric ? .263 : .16));
    const baseline = top + height * .63;
    const bar = top + height * .81;
    const content = panel(left, top, width, height, paper)
      + rect(left, top, unit * .017, height, accent)
      + label(visual.value, left + gutter, baseline, valueSize, paperInk)
      + (metric ? rect(left + gutter, bar, (width - 2 * gutter) * ease(appear(beat)), unit*.007, paperInk) : '');
    art += reveal(content, .12);
    if (visual.label) art += reveal(caption(visual.label, left, top + height + unit*.06, width, unit*.035, ink, 1.15, 2), .16 + beat);
  } else if (visual.type === 'code') {
    const bar = unit * .076, step = Math.min(unit * .069, (height - bar - unit*.021) / (visual.lines.length + .07));
    const yy = top + bar;
    art += reveal(panel(left, yy, width, height - bar, kind === 'layers' ? '#292620' : bg, alt)
      + rect(left, top, width, bar, paper)
      + fitted(visual.label || '›_', left + gutter, top + bar*.65, width - gutter*2, unit*.034, paperInk, true), .1);
    visual.lines.forEach((value, i) => {
      const row = yy + step*(i + .76);
      const tx = left + unit*.079;
      art += reveal(line(left + gutter, row + step*.26, left + width - gutter, row + step*.26, alt, .55)
        + label(String(i + 1).padStart(2, '0'), left + gutter, row, unit*.022, ink)
        + fitted(value, tx, row, width - (tx - left) - gutter, unit*.042, ink, true), .21 + i*beat);
    });
  } else if (visual.type === 'compare') {
    const step = height * .48;
    visual.lines.forEach((value, i) => {
      const y = top + i * (height - step);
      art += reveal(panel(left, y, width, step, i ? paper : bg, i ? accent : alt)
        + rect(left, y, unit*.012, step, i ? accent : alt)
        + caption(value, left + gutter, y + step * .45, width - 2*gutter, unit * .049, i ? paperInk : ink, 1.06, 2), .12 + i*beat, unit * (i ? .07 : -.07));
    });
  } else {
    const boxH = height * .208, gap = (height - boxH) / (visual.lines.length - 1);
    const block = (value, x, y, w, active) => panel(x, y, w, boxH, active ? paper : bg, active ? accent : alt)
      + caption(value, x + gutter*.64, y + boxH*.61, w - gutter*1.28, unit*.038, active ? paperInk : ink, 1, 1);
    visual.lines.forEach((value, i, all) => {
      const y = visual.branch && i ? top + height - boxH : top + gap*i;
      const w = visual.branch && i ? width*.475 : width;
      const x = visual.branch && i === 2 ? left + width - w : left;
      const cx = x + w/2;
      const delay = (visual.branch && i ? 1 : i) * beat;
      if (i) art += reveal(arrow(visual.branch ? left + width/2 : cx,
        visual.branch ? top + boxH + unit*.008 : y - gap + boxH + unit*.008, cx, y - unit*.009), .12 + delay);
      art += reveal(block(value, x, y, w, i === all.length - 1 || (visual.branch && i > 0)), .20 + delay);
    });
  }
  const divider = H * (PORTRAIT ? .904 : .92);
  art += line(left, divider, left + available, divider, alt, 1);
  art += line(left, divider, left + available * progress, divider, accent, unit*.005);
  return art;
}
