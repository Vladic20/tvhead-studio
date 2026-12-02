// Shared by the render page and the presenter picker.
window.presenterArtwork = function presenterArtwork(design, frame = 0, speaking = false, direction = {}) {
  const { outfit, face, ink } = design.colors;
  const reacting = direction.reacting;
  const blink = frame % 91 >= 85 ? .13 : 1;
  const open = reacting ? 10 : speaking ? 4 + 8 * Math.abs(Math.sin(frame * .65)) : 3;
  const arm = Math.sin(frame / 19) * 7 - (speaking ? (direction.staged ? 12 : 16) : 0);
  const point = direction.point || 0;
  const handX = 284 + point * 53, handY = 332 - point * 79;
  const gesture = point > .05
    ? '<path d="M239 297Q268 320 ' + handX + ' ' + handY + '" fill="none" stroke="' + ink + '" stroke-width="31" stroke-linecap="round"/>' +
      '<path d="M239 297Q268 320 ' + (handX - 7) + ' ' + (handY + 9) + '" fill="none" stroke="' + outfit + '" stroke-width="17" stroke-linecap="round"/>'
    : '';
  const animal = design.type !== 'tv';
  const ears = design.type === 'raccoon'
    ? '<path d="M66 144 51 84q-4-25 16-21l67 43m96 0 64-43q20-6 15 20l-14 65" fill="' + ink + '"/>'
    : '<circle cx="81" cy="111" r="42" fill="' + ink + '"/><circle cx="279" cy="111" r="42" fill="' + ink + '"/>';
  const mask = design.type === 'raccoon'
    ? '<path d="M58 159Q120 129 177 180Q239 129 302 159l-10 45q-40 26-115-5-80 31-112 3Z" fill="' + ink + '"/>'
    : '<ellipse cx="115" cy="192" rx="43" ry="49" fill="' + ink + '" stroke="none"/><ellipse cx="240" cy="192" rx="43" ry="49" fill="' + ink + '" stroke="none"/>';
  const head = animal ? ears +
    '<path d="M52 167Q69 98 177 100Q283 99 307 171Q328 269 210 292Q87 306 56 244Q41 217 52 167Z" fill="' + face + '"/>' + mask +
    '<path d="M158 224q22-13 44 0q-10 21-22 20q-12-1-22-20Z" fill="' + ink + '"/>'
    : '<path d="M139 111 116 69m99 42 27-44" fill="none" stroke-linecap="round"/><rect x="55" y="106" width="250" height="180" rx="36" fill="' + ink +
    '"/><rect x="72" y="123" width="216" height="144" rx="25" fill="' + face + '"/>';
  const eyes = [126,229].map(x => '<ellipse cx="' + x + '" cy="189" rx="' + (animal ? 14 : 9) + '" ry="' + 17 * blink +
    '" fill="' + (animal ? '#fff7e7' : ink) + '" stroke="none"/>' + (animal ? '<ellipse cx="' + (x + 3 + point * 4) + '" cy="190" rx="6" ry="' +
    8 * blink + '" fill="' + ink + '" stroke="none"/>' : '')).join('');
  const brows = reacting ? '<path d="M108 153q15-13 33-4m72 0q17-9 33 4" fill="none" stroke="' +
    (animal ? '#fff7e7' : ink) + '" stroke-width="6" stroke-linecap="round"/>' : '';
  const accessory = design.accessory === 'glasses'
    ? '<g fill="none" stroke="#fff9e9" stroke-width="5"><rect x="101" y="172" width="49" height="33" rx="11"/><rect x="205" y="172" width="49" height="33" rx="11"/><path d="M150 183q27-9 55 0"/></g>'
    : design.accessory === 'headphones'
      ? '<path d="M64 188C45 56 313 54 297 188" fill="none" stroke="' + ink + '" stroke-width="13"/><rect x="50" y="177" width="27" height="47" rx="10" fill="' + outfit + '"/><rect x="283" y="177" width="27" height="47" rx="10" fill="' + outfit + '"/>'
      : design.accessory === 'cap'
        ? '<path d="M103 120q10-53 77-54 66 0 84 54H103Z" fill="' + outfit + '"/><path d="M165 117h117q-10 22-111 13Z" fill="' + outfit + '"/>'
        : '';
  const shadow = direction.staged ? '' : '<ellipse cx="180" cy="396" rx="108" ry="12" opacity=".22" fill="' + ink + '" stroke="none"/>';
  return '<g stroke="' + ink + '" stroke-width="8" stroke-linejoin="round">' + shadow + '<path d="M109 286q-47 10-53 53 24 31 66-3m113-51q50 14 55 54-22 35-62-4" fill="' + ink +
    '"/><path transform="rotate(' + arm + ' 249 298)" d="M238 285q48 3 62 35 6 22-25 21l-47-21Z" fill="' + ink +
    '"/><path d="M114 349l-23 41h62l13-31m39 0 11 31h58l-22-42" fill="' + ink +
    '"/><path d="M109 274Q176 248 243 275l18 72q-10 42-82 40-68-2-88-39Z" fill="' + outfit +
    '"/><path d="M141 294q39 32 77 0m-58 17v29m41-29v29" fill="none" opacity=".42"/>' + gesture + head + eyes + brows + accessory +
    '<ellipse cx="179" cy="' + (animal ? 253 : 221) + '" rx="13" ry="' + open + '" fill="' + ink + '" stroke="none"/></g>';
};

// The template and performer use the same stage, so neither guesses the other's margins.
function presenterStage(sc) {
  if (TL.presenter?.staging !== 'scene' || !sc.presenter || !TL.template || !sc.card?.visual) return null;
  const width = Math.min(W * (PORTRAIT ? .26 : .25), H * .38);
  const x = W * .895 - width;
  const floor = H * (PORTRAIT ? .365 : .74);
  return { x, width, floor, contentRight: x - W * .037 };
}

function renderPresenter(t) {
  const cfg = TL.presenter, sc = TL.scenes[sceneIndex(t)];
  if (!cfg || !sc.presenter) return '';
  const frame = Math.floor(t * 30), local = t - sc.from;
  const action = sc.presenterAction;
  const reacting = action === 'react';
  const speaking = !reacting && (sc.presenterSpeech || []).some(([a,b]) => a <= t && t <= b);
  const stage = presenterStage(sc);
  const previous = TL.scenes[sc.index - 1];
  const next = TL.scenes[sc.index + 1];
  const progress = (t - sc.from) / (sc.to - sc.from);
  const endCard = sc.index === TL.scenes.length - 1 && TL.finish?.cta && TL.finish.text && progress > .59;
  const pointAt = Math.min(.60, (sc.to - sc.from) * .105) + .17;
  const clampUnit = n => Math.max(0, Math.min(1, n));
  const autoPoint = stage && !endCard && !['explain', 'point', 'react'].includes(action);
  const automaticGesture = autoPoint ? Math.sin(Math.PI * clampUnit((local - pointAt) / .86)) : 0;
  const point = action === 'point' ? Math.min(clampUnit((progress - .10) * 8), clampUnit((.94 - progress) * 9)) : automaticGesture;
  const reaction = reacting ? Math.sin(Math.PI * clampUnit((progress - .14) * 2.85)) : 0;
  const exit = next?.presenterAction === 'off' ? 1 - clampUnit((sc.to - t) / .24) : 0;
  let width, x, y, opacity, platform = '';
  if (stage) {
    ({ width, x } = stage);
    const enter = presenterStage(previous || {}) ? 1 : Math.min(1, local / .26);
    const leave = !next || presenterStage(next) ? 1 : Math.min(1, (sc.to - t) / .2);
    opacity = Math.max(0, Math.min(enter, leave));
    const bob = (speaking ? 2 : 1) * Math.sin(local * 4);
    y = stage.floor - width * 1.09 + bob;
    const accent = /^#[0-9a-f]{6}$/i.test(TL.finish?.accent) ? TL.finish.accent : TEMPLATE_PALETTES[TL.template][2];
    const edge = stage.floor + width * .022;
    platform = '<ellipse cx="' + (x + width * .5) + '" cy="' + edge + '" rx="' + width * .32 +
      '" ry="' + width * .038 + '" fill="#000" opacity=".23"/><path d="M' + (x + width * .04) + ' ' + edge +
      'h' + width * .92 + '" fill="none" stroke="' + accent + '" stroke-width="2"/>';
  } else {
    width = Math.min(W * (PORTRAIT ? .30 : .21), H * .34);
    x = W - width - (PORTRAIT ? .09 : .065) * W;
    y = H * .78 - width * 1.16 + 4 * Math.sin(t * 3);
    opacity = previous?.presenter ? 1 : Math.min(1, Math.max(0, local * 7));
  }
  opacity = Math.min(opacity, 1 - exit);
  x += width * (exit * .08 - point * .055);
  y -= width * reaction * .04;
  let figure;
  if (cfg.design) {
    const scale = width / 360;
    const mirrored = stage || action === 'point' ? ' translate(360 0) scale(-1 1)' : '';
    const nod = reacting ? ' rotate(' + (-4 - reaction * 5) + ' 180 385)' : '';
    figure = '<g transform="translate(' + x + ' ' + y + ') scale(' + scale + ')' + mirrored + '">' +
      window.presenterArtwork(cfg.design, frame, speaking, { staged: Boolean(stage), point, reacting }) + '</g>';
  } else {
    const pose = cfg.images[speaking && cfg.images.length > 1 ? 1 : 0];
    const height = width * (stage ? 1.09 : 1.16);
    figure = '<image href="' + esc(pose) + '" x="' + x + '" y="' + (stage ? stage.floor - height - width * reaction * .04 : y) + '" width="' + width +
      '" height="' + height + '" preserveAspectRatio="xMidYMax meet"/>';
  }
  return '<g data-presenter="' + (stage ? 'scene' : 'corner') + '" opacity="' + opacity + '">' + platform + figure + '</g>';
}
