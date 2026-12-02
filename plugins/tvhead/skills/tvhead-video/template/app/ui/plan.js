// The Plan tab (3.0), the app's start screen: idea → angles → refine → brief and handoff. Free OpenRouter models do the thinking
// through /api/plans (app/plan-api.mjs); without a key the same steps work as a hand-written planner. Remote text always goes through h().
(() => {
Object.assign(I18N.ru, {
  'plan.h': 'План ролика', 'plan.lead': 'Выбери подход, собери сцены и передай бриф на раскадровку.',
  'plan.step1': '1. Идея', 'plan.step2': '2. Подходы', 'plan.step3': '3. Доработка', 'plan.step4': '4. Бриф и передача', 'plan.steps.aria': 'Шаги плана',
  'plan.idea': 'Идея', 'plan.idea.ph': 'Напиши как есть, сырой мыслью: о чём ролик, для кого, что зритель должен унести', 'plan.ex.h': 'Например:',
  'plan.ex1': 'Почему мы устаём, даже когда высыпаемся', 'plan.ex2': 'Как работает сложный процент: объяснить на одной шоколадке', 'plan.ex3': 'Что будет, если неделю не открывать соцсети',
  'plan.format': 'Формат', 'plan.duration': 'Длительность:', 'plan.lang': 'Язык озвучки', 'plan.lang.both': 'RU + EN',
  'plan.look': 'Как выглядит', 'plan.look.auto': 'Авто', 'plan.look.auto.d': 'план сам предложит', 'plan.look.motion': 'Этот вид всегда вертикальный и с одной озвучкой.',
  'plan.notes': 'Пожелания', 'plan.notes.ph': 'Тон, что обязательно показать, чего не надо, проверенные факты и ссылки',
  'plan.refs': 'Референсы', 'plan.refs.empty': 'Пока пусто. Найди ролик с подходящим ритмом или подачей и нажми у него «Использовать».', 'plan.refs.open': 'Открыть референсы',
  'plan.ref.keep': 'Что взять из «{t}»', 'plan.ref.keep.def': 'порядок элементов, ритм, движение камеры', 'plan.ref.rm': 'Убрать референс «{t}»', 'plan.ref.untitled': 'без названия',
  'plan.pack': 'Пакет стиля', 'plan.pack.rm': 'Убрать пакет', 'plan.pack.hint': 'Настройки пакета подставлены, его правила уйдут в план и в задание.',
  'plan.suggest': 'Предложить подходы', 'plan.auto': 'Авто: составь план за меня', 'plan.auto.send': 'Создать раскадровку сразу после плана', 'plan.manual': 'Написать план вручную',
  'plan.nokey': 'Нет ключа для бесплатных моделей. Добавь строку OPENROUTER_API_KEY=… в файл .env в папке студии (ключ бесплатный: openrouter.ai/keys) и перезапусти приложение. А пока план можно написать вручную.',
  'plan.need.idea': 'Сначала напиши идею: хватит одной фразы.',
  'plan.busy.ideate': 'Придумываю подходы', 'plan.busy.refine': 'Дорабатываю выбранный подход', 'plan.busy.start': 'готовлю запрос…', 'plan.busy.model': 'спрашиваю {m}, попытка {n}', 'plan.busy.sec': '{s} с',
  'plan.busy.hint': 'Бесплатные модели отвечают от 15 секунд до пары минут. Если одна занята или ответила мусором, спрашиваю следующую.', 'plan.cancel': 'Отменить', 'plan.toidea': 'Назад к идее',
  'plan.angles.h': 'Выбери подход', 'plan.angles.lead': 'Это разные способы рассказать одну идею. Выбери ближайший: на следующем шаге его можно править.',
  'plan.rec': 'советую', 'plan.rec.why': 'Почему советую: {w}', 'plan.hook': 'Хук', 'plan.hook.line': 'Первая фраза (3–5 секунд)', 'plan.hook.visual': 'Что в кадре в первую секунду',
  'plan.score.hook': 'хук', 'plan.score.clarity': 'ясность', 'plan.score.visual': 'картинка', 'plan.score.novelty': 'новизна', 'plan.score.aria': '{k}: {n} из 5',
  'plan.look.suggest': 'Вид: {l}', 'plan.scenes.n': 'Сцены: {n}, всего {s} с', 'plan.pick': 'Взять этот подход', 'plan.more': 'Другие варианты', 'plan.round': 'Заход {n}', 'plan.rounds.aria': 'Заходы с вариантами',
  'plan.hooks.h': 'Другие первые фразы', 'plan.hooks.hint': 'Нажми на фразу, и она заменит хук в выбранном подходе.', 'plan.hooks.hint3': 'Нажми, чтобы заменить первую фразу.',
  'plan.risks.h': 'Что проверить', 'plan.metaphors.h': 'Ещё идеи для картинки', 'plan.by': 'Ответила модель {m} за {s} с, попыток: {n}', 'plan.by.cached': 'Ответ из кеша ({m})',
  'plan.beat.hook': 'хук', 'plan.beat.setup': 'завязка', 'plan.beat.turn': 'поворот', 'plan.beat.escalation': 'нарастание', 'plan.beat.proof': 'доказательство', 'plan.beat.payoff': 'развязка', 'plan.beat.cta': 'призыв', 'plan.beat.beat': 'сцена',
  'plan.pace.fast': 'быстро', 'plan.pace.steady': 'ровно', 'plan.pace.pause': 'пауза', 'plan.pace.aria': 'Темп сцены {n}',
  'plan.arc.heartbeat': 'Объяснение: хук → миф → секрет → правда → вопрос', 'plan.arc.payoff': 'Короткая история: завязка → нарастание → развязка', 'plan.arc.custom': 'Своя дуга', 'plan.arc.auto': 'На усмотрение автора раскадровки',
  'plan.edit.h': 'Доработай подход', 'plan.edit.lead': 'Это каркас будущей раскадровки. Правь прямо здесь или попроси модель улучшить.',
  'plan.title': 'Название подхода', 'plan.pitch': 'Почему он сработает', 'plan.arc': 'Дуга', 'plan.arc.note': 'Где напряжение, поворот и развязка',
  'plan.timing': 'Ритм', 'plan.timing.sum': '{s} с из {d} с', 'plan.timing.over': 'на {n} с длиннее цели', 'plan.timing.under': 'на {n} с короче цели', 'plan.timing.ok': 'попадает в длительность', 'plan.timing.aria': 'Сцены по секундам и темпу',
  'plan.scene.beat': 'Роль сцены {n}', 'plan.scene.sec': 'Секунды сцены {n}', 'plan.scene.summary': 'Что происходит', 'plan.scene.say': 'Черновик фразы', 'plan.scene.visual': 'Картинка-метафора',
  'plan.scene.up': 'Поднять сцену {n}', 'plan.scene.down': 'Опустить сцену {n}', 'plan.scene.del': 'Удалить сцену {n}', 'plan.scene.add': 'Добавить сцену',
  'plan.ending': 'Концовка', 'plan.ending.ph': 'Последняя фраза ролика', 'plan.ending.other': 'Другие варианты (нажми, чтобы взять):',
  'plan.warn.h': 'Где может быть скучно', 'plan.warn.novisual': 'Сцена {n}: нет картинки. Зрителю не на что смотреть.', 'plan.warn.long': 'Сцена {n}: {s} с без смены. Раздели или добавь перемену в кадре.',
  'plan.warn.flat': 'Сцены {a}–{b}: одинаковый темп подряд. Нужна пауза или ускорение.', 'plan.warn.hook': 'Хук длиннее 12 слов: первые секунды должны цеплять сразу.', 'plan.warn.nohook': 'Нет первой фразы.', 'plan.warn.none': 'Явных провисаний не видно.',
  'plan.refine.notes': 'Что улучшить', 'plan.refine.ph': 'Например: хук жёстче, убрать мораль в конце, больше конкретики в третьей сцене', 'plan.refine': 'Улучшить с ИИ', 'plan.refine.nokey': 'Нужен ключ OpenRouter (см. шаг 1).',
  'plan.changes.h': 'Что изменила модель', 'plan.hist.h': 'Версии', 'plan.hist.orig': 'Исходный', 'plan.hist.n': 'Правка {n}', 'plan.hist.aria': 'Вернуться к версии',
  'plan.toangles': 'К подходам', 'plan.tobrief': 'Собрать бриф', 'plan.saving': 'Сохраняю…', 'plan.need.scene': 'Заполни хотя бы одну сцену и название подхода.',
  'plan.brief.h': 'Бриф готов', 'plan.brief.lead': 'Это уйдёт автору раскадровки. Он сохранит подход, хук, порядок и ритм, а формулировки доведёт.',
  'plan.b.topic': 'Тема', 'plan.b.angle': 'Подход', 'plan.b.format': 'Формат и длина', 'plan.b.lang': 'Озвучка', 'plan.b.look': 'Вид', 'plan.b.look.aria': 'Вид ролика', 'plan.b.arc': 'Дуга', 'plan.b.ending': 'Концовка',
  'plan.b.scenes': 'Сцены', 'plan.b.refs': 'Референсы', 'plan.b.pack': 'Пакет', 'plan.b.notes': 'Текст для автора раскадровки', 'plan.b.model': 'План помогла собрать модель {m}, заходов: {n}', 'plan.b.manual': 'План написан вручную',
  'plan.who': 'Кто готовит раскадровку', 'plan.eng.cli': 'Claude Code (приложение запустит само)', 'plan.eng.session': 'Вручную через чат или экспорт', 'plan.eng.codex': 'Codex CLI (приложение запустит само)',
  'plan.autorender': 'Рендерить сразу, без проверки раскадровки', 'plan.send': 'Отправить в работу', 'plan.sending': 'Отправляю…',
  'plan.sent': 'Отправлено: задание «{id}».', 'plan.sent.open': 'Открыть в студии', 'plan.again': 'Отправить ещё раз',
  'plan.export.h': 'Или забери пакет файлов', 'plan.export.hint': 'Папка с брифом, планом и подсказкой для агента: открой её в Claude Code или Codex Desktop.',
  'plan.export.claude': 'Экспорт для Claude', 'plan.export.codex': 'Экспорт для Codex Desktop', 'plan.exporting': 'Собираю папку…', 'plan.export.na': 'Экспорт пока недоступен в этой сборке. Отправь задание кнопкой выше.',
  'plan.export.dir': 'Папка: {d}', 'plan.export.files': 'Файлы: {f}', 'plan.copy': 'Скопировать подсказку', 'plan.copied': 'Скопировано', 'plan.copy.fail': 'Не получилось скопировать: выдели текст вручную.', 'plan.prompt': 'Подсказка для агента',
  'plan.back.edit': 'Вернуться к правкам', 'plan.mine': 'Мои планы', 'plan.mine.empty': 'Здесь появятся твои планы: к любому можно вернуться.', 'plan.new': 'Новый план',
  'plan.open': 'Открыть план: {t}', 'plan.del': 'удалить', 'plan.del.aria': 'Удалить план: {t}', 'plan.del.confirm': 'Удалить этот план?',
  'plan.st.ideating': 'думает', 'plan.st.angles': 'подходы', 'plan.st.chosen': 'доработка', 'plan.st.refining': 'думает', 'plan.st.brief': 'бриф', 'plan.st.sent': 'отправлен', 'plan.st.error': 'ошибка', 'plan.st.draft': 'черновик',
  'plan.err.h': 'Не получилось', 'plan.err.no_key': 'Нет ключа OPENROUTER_API_KEY. Добавь его в .env студии и перезапусти приложение.',
  'plan.err.all_failed': 'Все бесплатные модели сейчас заняты или ответили мусором. Обычно это проходит за несколько минут: попробуй ещё раз.',
  'plan.err.blocked': 'OpenRouter не пускает из этой сети (обычно блокировка по региону). Включи VPN или запусти приложение с переменной HTTPS_PROXY.',
  'plan.err.bad_key': 'OpenRouter не принял ключ. Проверь OPENROUTER_API_KEY в .env студии.', 'plan.err.interrupted': 'Приложение перезапустили, пока модель думала. Запусти заход ещё раз.',
  'plan.err.busy': 'Модель ещё думает над этим планом. Дождись ответа или отмени.', 'plan.err.no_idea': 'Сначала напиши идею.', 'plan.err.tried': 'Спрашивал: {m}',
  'plan.auto.note': 'Модель не смогла доработать подход, поэтому в брифе первый вариант. Его можно поправить вручную.',
  'plan.ref.added': 'Референс «{t}» добавлен в план.', 'plan.ref.max': 'В плане уже 8 референсов: убери лишний.', 'plan.pack.applied': 'Пакет «{t}» применён.',
});
Object.assign(I18N.en, {
  'plan.h': 'Plan the video', 'plan.lead': 'Choose an angle, outline the scenes, and hand off the brief for storyboarding.',
  'plan.step1': '1. Idea', 'plan.step2': '2. Angles', 'plan.step3': '3. Refine', 'plan.step4': '4. Brief and handoff', 'plan.steps.aria': 'Plan steps',
  'plan.idea': 'Idea', 'plan.idea.ph': 'Write it raw: what the video is about, who it is for, what the viewer should take away', 'plan.ex.h': 'For example:',
  'plan.ex1': 'Why we feel tired even after a full night of sleep', 'plan.ex2': 'How compound interest works, explained with one chocolate bar', 'plan.ex3': 'What happens if you stay off social media for a week',
  'plan.format': 'Format', 'plan.duration': 'Length:', 'plan.lang': 'Narration language', 'plan.lang.both': 'RU + EN',
  'plan.look': 'Look', 'plan.look.auto': 'Auto', 'plan.look.auto.d': 'let the plan suggest', 'plan.look.motion': 'This look is always vertical with one narration.',
  'plan.notes': 'Notes', 'plan.notes.ph': 'Tone, what must be shown, what to avoid, checked facts and links',
  'plan.refs': 'References', 'plan.refs.empty': 'Nothing yet. Find a video with the right rhythm or delivery and press “Use” on it.', 'plan.refs.open': 'Open references',
  'plan.ref.keep': 'What to keep from “{t}”', 'plan.ref.keep.def': 'order of elements, rhythm, camera move', 'plan.ref.rm': 'Remove the reference “{t}”', 'plan.ref.untitled': 'untitled',
  'plan.pack': 'Style pack', 'plan.pack.rm': 'Remove the pack', 'plan.pack.hint': 'The pack settings are filled in; its rules go into the plan and the job.',
  'plan.suggest': 'Suggest angles', 'plan.auto': 'Auto: make the plan for me', 'plan.auto.send': 'Create a storyboard as soon as the plan is ready', 'plan.manual': 'Write the plan by hand',
  'plan.nokey': 'There is no key for the free models. Add the line OPENROUTER_API_KEY=… to the .env file in the studio folder (the key is free: openrouter.ai/keys) and restart the app. Until then you can write the plan by hand.',
  'plan.need.idea': 'Write the idea first: one sentence is enough.',
  'plan.busy.ideate': 'Thinking of angles', 'plan.busy.refine': 'Improving the chosen angle', 'plan.busy.start': 'preparing the request…', 'plan.busy.model': 'asking {m}, attempt {n}', 'plan.busy.sec': '{s} s',
  'plan.busy.hint': 'Free models answer in 15 seconds to a couple of minutes. If one is busy or answers with junk, the next one is asked.', 'plan.cancel': 'Cancel', 'plan.toidea': 'Back to the idea',
  'plan.angles.h': 'Pick an angle', 'plan.angles.lead': 'These are different ways to tell one idea. Pick the closest: you can edit it in the next step.',
  'plan.rec': 'recommended', 'plan.rec.why': 'Why it is recommended: {w}', 'plan.hook': 'Hook', 'plan.hook.line': 'First line (3–5 seconds)', 'plan.hook.visual': 'On screen in the first second',
  'plan.score.hook': 'hook', 'plan.score.clarity': 'clarity', 'plan.score.visual': 'visual', 'plan.score.novelty': 'novelty', 'plan.score.aria': '{k}: {n} of 5',
  'plan.look.suggest': 'Look: {l}', 'plan.scenes.n': 'Scenes: {n}, {s} s in total', 'plan.pick': 'Take this angle', 'plan.more': 'Other variants', 'plan.round': 'Round {n}', 'plan.rounds.aria': 'Rounds of variants',
  'plan.hooks.h': 'Other first lines', 'plan.hooks.hint': 'Click a line and it replaces the hook of the angle you pick.', 'plan.hooks.hint3': 'Click to replace the first line.',
  'plan.risks.h': 'What to check', 'plan.metaphors.h': 'More picture ideas', 'plan.by': 'Answered by {m} in {s} s, attempts: {n}', 'plan.by.cached': 'Answer from the cache ({m})',
  'plan.beat.hook': 'hook', 'plan.beat.setup': 'setup', 'plan.beat.turn': 'turn', 'plan.beat.escalation': 'escalation', 'plan.beat.proof': 'proof', 'plan.beat.payoff': 'payoff', 'plan.beat.cta': 'call to action', 'plan.beat.beat': 'scene',
  'plan.pace.fast': 'fast', 'plan.pace.steady': 'steady', 'plan.pace.pause': 'pause', 'plan.pace.aria': 'Pace of scene {n}',
  'plan.arc.heartbeat': 'Explainer: hook → myth → secret → truth → question', 'plan.arc.payoff': 'Short story: setup → escalation → payoff', 'plan.arc.custom': 'A custom arc', 'plan.arc.auto': 'Up to the storyboard author',
  'plan.edit.h': 'Refine the angle', 'plan.edit.lead': 'This is the skeleton of the storyboard. Edit it right here or ask the model to improve it.',
  'plan.title': 'Angle title', 'plan.pitch': 'Why it will work', 'plan.arc': 'Arc', 'plan.arc.note': 'Where the tension, the turn and the payoff are',
  'plan.timing': 'Rhythm', 'plan.timing.sum': '{s} s of {d} s', 'plan.timing.over': '{n} s over the target', 'plan.timing.under': '{n} s under the target', 'plan.timing.ok': 'fits the length', 'plan.timing.aria': 'Scenes by seconds and pace',
  'plan.scene.beat': 'Role of scene {n}', 'plan.scene.sec': 'Seconds of scene {n}', 'plan.scene.summary': 'What happens', 'plan.scene.say': 'Draft line', 'plan.scene.visual': 'Visual metaphor',
  'plan.scene.up': 'Move scene {n} up', 'plan.scene.down': 'Move scene {n} down', 'plan.scene.del': 'Delete scene {n}', 'plan.scene.add': 'Add a scene',
  'plan.ending': 'Ending', 'plan.ending.ph': 'The last line of the video', 'plan.ending.other': 'Other options (click to use):',
  'plan.warn.h': 'Where it may get boring', 'plan.warn.novisual': 'Scene {n}: no picture. The viewer has nothing to look at.', 'plan.warn.long': 'Scene {n}: {s} s without a change. Split it or add a change on screen.',
  'plan.warn.flat': 'Scenes {a}–{b}: the same pace in a row. It needs a pause or a faster stretch.', 'plan.warn.hook': 'The hook is longer than 12 words: the first seconds must grab at once.', 'plan.warn.nohook': 'There is no first line.', 'plan.warn.none': 'No obvious sagging spots.',
  'plan.refine.notes': 'What to improve', 'plan.refine.ph': 'For example: a sharper hook, no moral at the end, more specifics in scene three', 'plan.refine': 'Improve with AI', 'plan.refine.nokey': 'This needs the OpenRouter key (see step 1).',
  'plan.changes.h': 'What the model changed', 'plan.hist.h': 'Versions', 'plan.hist.orig': 'Original', 'plan.hist.n': 'Pass {n}', 'plan.hist.aria': 'Go back to a version',
  'plan.toangles': 'To the angles', 'plan.tobrief': 'Build the brief', 'plan.saving': 'Saving…', 'plan.need.scene': 'Fill in at least one scene and the angle title.',
  'plan.brief.h': 'The brief is ready', 'plan.brief.lead': 'This goes to the storyboard author. They keep the angle, the hook, the order and the rhythm, and polish the wording.',
  'plan.b.topic': 'Topic', 'plan.b.angle': 'Angle', 'plan.b.format': 'Format and length', 'plan.b.lang': 'Narration', 'plan.b.look': 'Look', 'plan.b.look.aria': 'Video look', 'plan.b.arc': 'Arc', 'plan.b.ending': 'Ending',
  'plan.b.scenes': 'Scenes', 'plan.b.refs': 'References', 'plan.b.pack': 'Pack', 'plan.b.notes': 'Text for the storyboard author', 'plan.b.model': 'The plan was drafted with {m}, rounds: {n}', 'plan.b.manual': 'The plan was written by hand',
  'plan.who': 'Storyboard author', 'plan.eng.cli': 'Claude Code (the app runs it)', 'plan.eng.session': 'Manually via chat or export', 'plan.eng.codex': 'Codex CLI (the app runs it)',
  'plan.autorender': 'Render right away, skip the storyboard review', 'plan.send': 'Send to production', 'plan.sending': 'Sending…',
  'plan.sent': 'Sent: job “{id}”.', 'plan.sent.open': 'Open in the studio', 'plan.again': 'Send once more',
  'plan.export.h': 'Or take a folder of files', 'plan.export.hint': 'A folder with the brief, the plan and a prompt for the agent: open it in Claude Code or Codex Desktop.',
  'plan.export.claude': 'Export for Claude', 'plan.export.codex': 'Export for Codex Desktop', 'plan.exporting': 'Building the folder…', 'plan.export.na': 'Export is not available in this build yet. Send the job with the button above.',
  'plan.export.dir': 'Folder: {d}', 'plan.export.files': 'Files: {f}', 'plan.copy': 'Copy prompt', 'plan.copied': 'Copied', 'plan.copy.fail': 'Could not copy: select the text by hand.', 'plan.prompt': 'Prompt for the agent',
  'plan.back.edit': 'Back to editing', 'plan.mine': 'My plans', 'plan.mine.empty': 'Your plans will appear here: you can come back to any of them.', 'plan.new': 'New plan',
  'plan.open': 'Open the plan: {t}', 'plan.del': 'delete', 'plan.del.aria': 'Delete the plan: {t}', 'plan.del.confirm': 'Delete this plan?',
  'plan.st.ideating': 'thinking', 'plan.st.angles': 'angles', 'plan.st.chosen': 'refining', 'plan.st.refining': 'thinking', 'plan.st.brief': 'brief', 'plan.st.sent': 'sent', 'plan.st.error': 'error', 'plan.st.draft': 'draft',
  'plan.err.h': 'It did not work', 'plan.err.no_key': 'There is no OPENROUTER_API_KEY. Add it to the studio .env and restart the app.',
  'plan.err.all_failed': 'All free models are busy right now or answered with junk. It usually passes in a few minutes: try again.',
  'plan.err.blocked': 'OpenRouter refuses this network (usually a region block). Turn on a VPN or start the app with HTTPS_PROXY set.',
  'plan.err.bad_key': 'OpenRouter rejected the key. Check OPENROUTER_API_KEY in the studio .env.', 'plan.err.interrupted': 'The app was restarted while the model was thinking. Run the round again.',
  'plan.err.busy': 'The model is still thinking about this plan. Wait for the answer or cancel.', 'plan.err.no_idea': 'Write the idea first.', 'plan.err.tried': 'Asked: {m}',
  'plan.auto.note': 'The model could not improve the angle, so the brief has the first version. You can edit it by hand.',
  'plan.ref.added': 'The reference “{t}” is in the plan.', 'plan.ref.max': 'The plan already has 8 references: remove one.', 'plan.pack.applied': 'The pack “{t}” is applied.',
});

const root = $('#planView');
const BEATS = ['hook', 'setup', 'turn', 'escalation', 'proof', 'payoff', 'cta'], PACES = ['fast', 'steady', 'pause'], EXTRA = ['music', 'arc', 'captions', 'voices', 'library', 'castIdeas', 'worldIdeas'];
const BUSY = ['ideating', 'refining'];
const tk = (key, def) => (I18N.en[key] ? t(key) : def);   // dynamic keys (beats, looks, error codes) fall back to the raw value
const clone = o => JSON.parse(JSON.stringify(o));
const blank = () => ({ idea: '', format: state.format === '9:16' ? '9:16' : '16:9', duration: 60, lang: UI === 'ru' ? 'ru' : 'en', look: 'auto', notes: '', references: [], pack: null, extra: {} });
const P = { draft: { ...blank(), ...LS.get('planDraft', {}) }, plan: null, angle: null, plans: [], step: 1, looks: [], key: null, round: -1, hookPick: null, notes: '', msg: '', err: '', busy: '',
  engine: LS.get('planEngine', ''), autoRender: false, autoSend: false, exp: null, t0: 0, loaded: false };
if (!Array.isArray(P.draft.references)) P.draft.references = [];
if (!P.draft.extra || typeof P.draft.extra !== 'object') P.draft.extra = {};

// ─── data ────────────────────────────────────────────────────────────────────────────────────
const saveDraft = () => LS.set('planDraft', P.draft);
const lookOfId = id => P.looks.find(l => l.id === id);
const lookName = id => (id === 'auto' ? t('plan.look.auto') : tk('look.' + id, lookOfId(id)?.label || id));
const isMotionLook = id => lookOfId(id)?.family === 'motion';
const langsOf = d => (d.lang === 'both' ? (UI === 'ru' ? ['ru', 'en'] : ['en', 'ru']) : [d.lang]);
const inputOf = () => ({ idea: P.draft.idea.trim(), format: P.draft.format, duration: +P.draft.duration || 60, languages: langsOf(P.draft), look: P.draft.look, notes: P.draft.notes, references: P.draft.references,
  pack: P.draft.pack, looks: P.looks.map(l => ({ id: l.id, label: l.label, family: l.family })), uiLang: UI, ...Object.fromEntries(EXTRA.map(k => [k, P.draft.extra[k] ?? null])) });
const fromInput = i => ({ idea: i.idea || '', format: i.format || '16:9', duration: i.duration || 60, lang: (i.languages || []).length > 1 ? 'both' : (i.languages || ['en'])[0], look: i.look || 'auto', notes: i.notes || '',
  references: clone(i.references || []), pack: i.pack || null, extra: Object.fromEntries(EXTRA.filter(k => i[k] != null).map(k => [k, i[k]])) });
const ideaRounds = p => (p?.rounds || []).map((r, i) => ({ ...r, i })).filter(r => r.kind === 'ideate');
const refineRounds = p => (p?.rounds || []).filter(r => r.kind === 'refine' && r.angleId === p.chosen);
const isBusy = p => !!p && BUSY.includes(p.status);
const reach = p => (!p ? 1 : p.brief && ['brief', 'sent'].includes(p.status) ? 4 : p.chosen && p.angle ? 4 : ideaRounds(p).length ? 2 : 1);   // the furthest step the plan allows
const home = p => (!p ? 1 : ['brief', 'sent'].includes(p.status) && p.brief ? 4 : p.chosen && p.angle ? 3 : ideaRounds(p).length ? 2 : 1);
const errText = e => { const code = e?.code || ''; return tk('plan.err.' + code, e?.message || String(e || '')); };
const stateOf = p => (p.status === 'angles' ? (p.chosen ? 'chosen' : p.rounds ? 'angles' : 'draft') : p.status);

function setPlan(plan, keepStep) {
  P.plan = plan; P.angle = plan?.angle ? clone(plan.angle) : null; P.exp = null;
  LS.set('plan', plan ? plan.id : null);
  if (plan) { P.draft = fromInput(plan.input); saveDraft(); if (!keepStep) P.step = home(plan); if (P.round < 0 || P.round >= ideaRounds(plan).length) P.round = ideaRounds(plan).length - 1; }
  if (isBusy(plan)) startPoll();
}
async function loadPlans() { P.plans = await api('/api/plans').catch(() => P.plans); }
async function call(path, body, busyKey) {   // a plan mutation: shows the error in place instead of throwing
  P.err = ''; P.msg = '';
  if (busyKey) { P.busy = busyKey; render(); }
  try { return await api(path, { method: 'POST', body: body || {} }); }
  catch (e) { P.err = e.message; return null; }
  finally { P.busy = ''; }
}

let pollT = null;
function startPoll() {
  if (pollT) return;
  P.t0 = Date.parse(P.plan?.progress?.startedAt || '') || Date.now();
  let n = 0;
  pollT = setInterval(async () => {
    const el = root.querySelector('#planElapsed'); if (el) el.textContent = t('plan.busy.sec', { s: Math.max(0, Math.round((Date.now() - P.t0) / 1000)) });
    if (!P.plan) return stopPoll();
    if (++n % 2) return;
    const id = P.plan.id, fresh = await api(`/api/plans/${id}`).catch(() => null);
    if (!fresh || P.plan?.id !== id) { if (!P.plan) stopPoll(); return; }
    if (isBusy(fresh)) { if (JSON.stringify(fresh.progress) !== JSON.stringify(P.plan.progress)) { P.plan = fresh; drawBusyLine(); } return; }
    stopPoll(); P.round = -1; setPlan(fresh); if (fresh.status === 'angles' && fresh.rounds.at(-1)?.kind === 'ideate') P.step = 2; await loadPlans();
    if (fresh.status === 'brief' && P.autoSend) { P.autoSend = false; render(); return send(engines().includes(P.engine) ? P.engine : defaultEngine(state.status)); }
    P.autoSend = false; render();
  }, 1000);
}
function stopPoll() { clearInterval(pollT); pollT = null; }

// ─── pieces ──────────────────────────────────────────────────────────────────────────────────
const seg = (act, cur, opts, label, cls = '') => `<div class="seg ${cls}" role="radiogroup" aria-label="${h(label)}">${opts.map(([v, text, dis]) =>
  `<button type="button" role="radio" data-act="${act}" data-v="${h(v)}" aria-checked="${v === cur}"${dis ? ' disabled' : ''}>${h(text)}</button>`).join('')}</div>`;
const dots = sc => `<div class="plan-score">${['hook', 'clarity', 'visual', 'novelty'].map(k => { const n = Math.max(1, Math.min(5, +sc?.[k] || 3));
  return `<span class="plan-dots" role="img" aria-label="${h(t('plan.score.aria', { k: t('plan.score.' + k), n }))}"><small>${h(t('plan.score.' + k))}</small>${'<i class="on"></i>'.repeat(n)}${'<i></i>'.repeat(5 - n)}</span>`; }).join('')}</div>`;
const beatName = b => tk('plan.beat.' + b, b);
const sumSec = a => (a?.structure || []).reduce((s, x) => s + (+x.seconds || 0), 0);
const notice = () => `${P.err ? `<p class="notice plan-err" role="alert">${h(P.err)}</p>` : ''}${P.msg ? `<p class="plan-msg" role="status">${h(P.msg)}</p>` : ''}`;
function planError() {
  const e = P.plan?.status === 'error' && P.plan.error; if (!e) return '';
  return `<div class="notice plan-err" role="alert"><b>${h(t('plan.err.h'))}.</b> ${h(errText(e))}${e.tried?.length ? `<br><small>${h(t('plan.err.tried', { m: e.tried.map(x => `${x.model} (${x.error})`).join(', ') }))}</small>` : ''}</div>`;
}
function timingHtml() {
  const a = P.angle, d = +P.draft.duration || 60, total = sumSec(a), max = Math.max(total, d, 1), diff = Math.round(total - d); let at = 0;
  return `<div class="plan-timing" role="img" aria-label="${h(t('plan.timing.aria'))}">${a.structure.map((s, i) => { const from = at; at += +s.seconds || 0;
    return `<i class="pace-${h(s.pace)}" style="width:${((+s.seconds || 0) / max * 100).toFixed(2)}%" title="${h(`${i + 1}. ${beatName(s.beat)}: ${from}–${at} ${t('sec')}, ${t('plan.pace.' + s.pace)}`)}"><b>${i + 1}</b></i>`; }).join('')}
    <span class="mark" style="left:${(d / max * 100).toFixed(2)}%"></span></div>
    <p class="meta"><b>${h(t('plan.timing.sum', { s: total, d }))}</b> · ${h(Math.abs(diff) <= Math.max(2, d * 0.1) ? t('plan.timing.ok') : t(diff > 0 ? 'plan.timing.over' : 'plan.timing.under', { n: Math.abs(diff) }))}
    <span class="plan-legend">${PACES.map(p => `<span><i class="pace-${p}"></i>${h(t('plan.pace.' + p))}</span>`).join('')}</span></p>`;
}
function warnings() {   // honest local checks plus what the model flagged
  const a = P.angle, d = +P.draft.duration || 60, out = [], words = a.hook.line.trim().split(/\s+/).filter(Boolean).length;
  if (!words) out.push(t('plan.warn.nohook')); else if (words > 12) out.push(t('plan.warn.hook'));
  a.structure.forEach((s, i) => {
    if ((s.summary || s.say_sample) && !s.visual_metaphor.trim()) out.push(t('plan.warn.novisual', { n: i + 1 }));
    if (+s.seconds > Math.max(14, d * 0.34)) out.push(t('plan.warn.long', { n: i + 1, s: s.seconds }));
  });
  for (let i = 0, run = 1; i < a.structure.length; i++) {
    if (i && a.structure[i].pace === a.structure[i - 1].pace) run++; else run = 1;
    if (run === 3 && (i + 1 === a.structure.length || a.structure[i + 1].pace !== a.structure[i].pace)) out.push(t('plan.warn.flat', { a: i - 1, b: i + 1 }));
    else if (run > 3 && (i + 1 === a.structure.length || a.structure[i + 1].pace !== a.structure[i].pace)) out.push(t('plan.warn.flat', { a: i - run + 2, b: i + 1 }));
  }
  const last = refineRounds(P.plan).at(-1), idea = ideaRounds(P.plan).at(-1);
  const model = [...(last?.result?.risk_notes || []), ...(last ? [] : idea?.result?.risk_notes || [])];
  return { local: out, model };
}
function drawTiming() { const el = root.querySelector('#planTiming'); if (el) el.innerHTML = timingHtml(); const w = root.querySelector('#planWarn'); if (w) w.innerHTML = warnHtml(); }
function warnHtml() {
  const w = warnings();
  return `<h4>${h(t('plan.warn.h'))}</h4>${w.local.length || w.model.length ? `<ul>${w.local.map(x => `<li>${h(x)}</li>`).join('')}${w.model.map(x => `<li class="ai">${h(x)}</li>`).join('')}</ul>` : `<p class="meta">${h(t('plan.warn.none'))}</p>`}`;
}
function drawBusyLine() {
  const el = root.querySelector('#planBusyLine'), pr = P.plan?.progress; if (!el) return;
  el.textContent = pr?.model ? t('plan.busy.model', { m: pr.model, n: pr.attempt || 1 }) : t('plan.busy.start');
  const hd = root.querySelector('#planBusyH'); if (hd) hd.textContent = t(pr?.stage === 'refine' ? 'plan.busy.refine' : 'plan.busy.ideate');
}

// ─── steps ───────────────────────────────────────────────────────────────────────────────────
function stepsHtml() {
  const max = isBusy(P.plan) ? P.step : Math.max(reach(P.plan), 1);
  return `<ol class="steps" aria-label="${h(t('plan.steps.aria'))}">${[1, 2, 3, 4].map(n => `<li><button type="button" class="step${n === P.step ? ' now' : n < P.step ? ' done' : ''}" data-act="step" data-i="${n}"${n === P.step ? ' aria-current="step"' : ''}${n > max && n !== P.step ? ' disabled' : ''}>${h(t('plan.step' + n))}</button></li>`).join('')}</ol>`;
}
function busyHtml() {
  return `<section class="card plan-card"><div class="wait" role="status">${tvSvg()}<div><h3 id="planBusyH"></h3><p><span id="planBusyLine"></span> · <span id="planElapsed"></span></p><small class="hint">${h(t('plan.busy.hint'))}</small></div></div>
    <div class="plan-actions"><button type="button" class="btn" data-act="cancel">${h(t('plan.cancel'))}</button></div></section>`;
}
function ideaHtml() {
  const d = P.draft, motion = isMotionLook(d.look), key = P.key !== false;
  return `<section class="card plan-card">
    <label class="field"><span>${h(t('plan.idea'))}</span><textarea id="planIdea" data-d="idea" rows="4" maxlength="2000" placeholder="${h(t('plan.idea.ph'))}">${h(d.idea)}</textarea></label>
    <div class="plan-examples" id="planEx"${d.idea.trim() ? ' hidden' : ''}><span class="meta">${h(t('plan.ex.h'))}</span> ${[1, 2, 3].map(n => `<button type="button" class="chip" data-act="ex" data-i="${n}">${h(t('plan.ex' + n))}</button>`).join(' ')}</div>
    <div class="plan-grid">
      <div class="field"><span>${h(t('plan.format'))}</span>${seg('fmt', motion ? '9:16' : d.format, [['16:9', '▭ 16:9', motion], ['9:16', '▯ 9:16']], t('plan.format'))}</div>
      <div class="field"><span>${h(t('plan.lang'))}</span>${seg('lang', d.lang, [['ru', 'RU'], ['en', 'EN'], ['both', t('plan.lang.both'), motion]], t('plan.lang'))}</div>
      <label class="field"><span>${h(t('plan.duration'))} <b id="planDur">${+d.duration} ${h(t('sec'))}</b></span><input type="range" data-d="duration" min="15" max="180" step="5" value="${+d.duration}"></label>
    </div>
    <div class="field"><span>${h(t('plan.look'))}</span>
      ${lookPicker([{ id: 'auto', label: t('look.auto') }, ...P.looks], d.look, t('plan.look'))}
      ${motion ? `<small class="hint">${h(t('plan.look.motion'))}</small>` : ''}</div>
    <label class="field"><span>${h(t('plan.notes'))}</span><textarea data-d="notes" rows="2" maxlength="3000" placeholder="${h(t('plan.notes.ph'))}">${h(d.notes)}</textarea></label>
    <div class="field"><span>${h(t('plan.refs'))}</span>
      ${d.references.length ? `<ul class="plan-refs">${d.references.map((r, i) => { const title = r.title || t('plan.ref.untitled');
        return `<li><span class="chip">${h(title)} <button type="button" class="plan-x" data-act="rmref" data-i="${i}" aria-label="${h(t('plan.ref.rm', { t: title }))}">×</button></span>
          <input type="text" data-keep="${i}" value="${h(r.keep || '')}" maxlength="1000" aria-label="${h(t('plan.ref.keep', { t: title }))}" placeholder="${h(t('plan.ref.keep.def'))}"></li>`; }).join('')}</ul>` : `<p class="meta">${h(t('plan.refs.empty'))}</p>`}
      <button type="button" class="btn plan-small" data-act="refs">${h(t('plan.refs.open'))}</button></div>
    ${d.pack ? `<div class="field"><span>${h(t('plan.pack'))}</span><span class="chip plan-pack">${h(d.pack.title || d.pack.id || '')} <button type="button" class="plan-x" data-act="rmpack" aria-label="${h(t('plan.pack.rm'))}">×</button></span><small class="hint">${h(t('plan.pack.hint'))}</small></div>` : ''}
    ${key ? '' : `<p class="notice">${h(t('plan.nokey'))}</p>`}${planError()}${notice()}
    <div class="plan-actions">
      ${key ? `<button type="button" class="btn primary" data-act="suggest"${P.busy ? ' disabled' : ''}>${h(t('plan.suggest'))}</button>
        <button type="button" class="btn" data-act="auto"${P.busy ? ' disabled' : ''}>${h(t('plan.auto'))}</button>
        <label class="check"><input type="checkbox" data-c="autoSend"${P.autoSend ? ' checked' : ''}> <span>${h(t('plan.auto.send'))}</span></label>` : ''}
      <button type="button" class="btn${key ? '' : ' primary'}" data-act="manual"${P.busy ? ' disabled' : ''}>${h(t('plan.manual'))}</button>
    </div></section>`;
}
function anglesHtml() {
  const rounds = ideaRounds(P.plan), r = rounds[Math.min(Math.max(P.round, 0), rounds.length - 1)]; if (!r) return ideaHtml();
  const res = r.result, rec = res.recommended?.id;
  const card = a => `<article class="plan-angle${a.id === rec ? ' rec' : ''}">
      <header><h3>${h(a.title)}</h3>${a.id === rec ? `<span class="chip plan-rec">${h(t('plan.rec'))}</span>` : ''}</header>
      <p>${h(a.pitch)}</p>
      <div class="plan-hook"><b>${h(t('plan.hook'))}</b><q>${h(a.hook.line)}</q>${a.hook.visual ? `<small>${h(a.hook.visual)}</small>` : ''}</div>
      ${dots(a.score)}
      <p class="meta">${a.look_suggestion ? `${h(t('plan.look.suggest', { l: lookName(a.look_suggestion.id) }))}${a.look_suggestion.why ? ` · ${h(a.look_suggestion.why)}` : ''}<br>` : ''}${h(tk('plan.arc.' + a.arc, a.arc))}${a.arc_note ? ` · ${h(a.arc_note)}` : ''}</p>
      ${a.id === rec && res.recommended.why ? `<p class="meta">${h(t('plan.rec.why', { w: res.recommended.why }))}</p>` : ''}
      <details><summary>${h(t('plan.scenes.n', { n: a.structure.length, s: sumSec(a) }))}</summary><ol class="plan-outline">${a.structure.map(s => `<li><span class="chip beat">${h(beatName(s.beat))}</span> <span class="meta">${+s.seconds} ${h(t('sec'))} · ${h(t('plan.pace.' + s.pace))}</span>
        <div>${h(s.summary)}</div>${s.say_sample ? `<q>${h(s.say_sample)}</q>` : ''}${s.visual_metaphor ? `<small>${h(s.visual_metaphor)}</small>` : ''}</li>`).join('')}</ol>
        ${a.endings.length ? `<p class="meta"><b>${h(t('plan.ending'))}:</b> ${a.endings.map(e => h(e)).join(' / ')}</p>` : ''}</details>
      <button type="button" class="btn primary" data-act="pick" data-id="${h(a.id)}"${P.busy ? ' disabled' : ''}>${h(t('plan.pick'))}</button></article>`;
  return `<section class="plan-card">
    <div class="plan-top"><div><h3>${h(t('plan.angles.h'))}</h3><p class="plan-lead">${h(t('plan.angles.lead'))}</p></div>
      ${rounds.length > 1 ? seg('round', String(rounds.indexOf(r)), rounds.map((x, i) => [String(i), t('plan.round', { n: i + 1 })]), t('plan.rounds.aria'), 'small plan-rounds') : ''}</div>
    ${planError()}${notice()}
    <div class="plan-angles">${res.angles.map(card).join('')}</div>
    <div class="plan-side">
      ${res.hook_options.length ? `<div class="card"><h4>${h(t('plan.hooks.h'))}</h4><p class="meta">${h(t('plan.hooks.hint'))}</p><div class="plan-hooks">${res.hook_options.map((x, i) => `<button type="button" class="chip" data-act="hookpick" data-i="${i}" aria-pressed="${P.hookPick === x}">${h(x)}</button>`).join('')}</div></div>` : ''}
      ${res.risk_notes.length ? `<div class="card plan-risks"><h4>${h(t('plan.risks.h'))}</h4><ul>${res.risk_notes.map(x => `<li>${h(x)}</li>`).join('')}</ul></div>` : ''}
      ${res.visual_metaphors.length ? `<div class="card"><h4>${h(t('plan.metaphors.h'))}</h4><ul>${res.visual_metaphors.map(x => `<li>${h(x)}</li>`).join('')}</ul></div>` : ''}
    </div>
    <p class="meta">${h(r.cached ? t('plan.by.cached', { m: r.served || r.model }) : t('plan.by', { m: r.served || r.model, s: Math.round((r.ms || 0) / 1000), n: r.attempts || 1 }))}</p>
    <div class="plan-actions"><button type="button" class="btn" data-act="toidea">${h(t('plan.toidea'))}</button>
      <button type="button" class="btn" data-act="more"${P.key === false || P.busy ? ' disabled' : ''}>${h(t('plan.more'))}</button></div></section>`;
}
function editHtml() {
  const a = P.angle; if (!a) return anglesHtml();
  const key = P.key !== false, refs = refineRounds(P.plan), last = refs.at(-1), hooks = ideaRounds(P.plan).at(-1)?.result?.hook_options || [];
  const ta = (path, label, val, rows = 2) => `<label class="field"><span>${h(label)}</span><textarea data-a="${path}" rows="${rows}" maxlength="320">${h(val)}</textarea></label>`;
  const scene = (s, i) => { const n = i + 1; return `<li class="plan-scene">
      <div class="plan-scene-head"><b class="num">${n}</b>
        <select data-a="s.${i}.beat" aria-label="${h(t('plan.scene.beat', { n }))}">${[...new Set([...BEATS, s.beat])].map(b => `<option value="${h(b)}"${b === s.beat ? ' selected' : ''}>${h(beatName(b))}</option>`).join('')}</select>
        <label class="plan-sec"><input type="number" data-a="s.${i}.seconds" min="1" max="120" step="0.5" value="${+s.seconds}" aria-label="${h(t('plan.scene.sec', { n }))}"> ${h(t('sec'))}</label>
        ${seg('pace', s.pace, PACES.map(p => [p, t('plan.pace.' + p)]), t('plan.pace.aria', { n }), 'small plan-pace').replace(/data-act="pace"/g, `data-act="pace" data-i="${i}"`)}
        <span class="plan-move"><button type="button" class="plan-ico" data-act="up" data-i="${i}" aria-label="${h(t('plan.scene.up', { n }))}"${i ? '' : ' disabled'}>↑</button>
          <button type="button" class="plan-ico" data-act="down" data-i="${i}" aria-label="${h(t('plan.scene.down', { n }))}"${i < a.structure.length - 1 ? '' : ' disabled'}>↓</button>
          <button type="button" class="plan-ico" data-act="delscene" data-i="${i}" aria-label="${h(t('plan.scene.del', { n }))}"${a.structure.length > 1 ? '' : ' disabled'}>×</button></span></div>
      <div class="plan-scene-body">${ta(`s.${i}.summary`, t('plan.scene.summary'), s.summary)}${ta(`s.${i}.say_sample`, t('plan.scene.say'), s.say_sample)}${ta(`s.${i}.visual_metaphor`, t('plan.scene.visual'), s.visual_metaphor)}</div></li>`; };
  return `<section class="card plan-card">
    <h3>${h(t('plan.edit.h'))}</h3><p class="plan-lead">${h(t('plan.edit.lead'))}</p>${planError()}${notice()}
    <div class="plan-grid two"><label class="field"><span>${h(t('plan.title'))}</span><input type="text" data-a="title" maxlength="120" value="${h(a.title)}"></label>
      <label class="field"><span>${h(t('plan.arc'))}</span><select data-a="arc">${['heartbeat', 'payoff', 'custom'].map(x => `<option value="${x}"${x === a.arc ? ' selected' : ''}>${h(t('plan.arc.' + x))}</option>`).join('')}</select></label></div>
    ${ta('pitch', t('plan.pitch'), a.pitch)}${ta('arc_note', t('plan.arc.note'), a.arc_note, 1)}
    <fieldset class="plan-box"><legend>${h(t('plan.hook'))}</legend>
      <div class="plan-grid two">${ta('hook.line', t('plan.hook.line'), a.hook.line)}${ta('hook.visual', t('plan.hook.visual'), a.hook.visual)}</div>
      ${hooks.length ? `<p class="meta">${h(t('plan.hooks.hint3'))}</p><div class="plan-hooks">${hooks.map((x, i) => `<button type="button" class="chip" data-act="hookset" data-i="${i}">${h(x)}</button>`).join('')}</div>` : ''}</fieldset>
    <h4>${h(t('plan.timing'))}</h4><div id="planTiming">${timingHtml()}</div>
    <ol class="plan-scenes">${a.structure.map(scene).join('')}</ol>
    <button type="button" class="btn plan-small" data-act="addscene"${a.structure.length >= 14 ? ' disabled' : ''}>＋ ${h(t('plan.scene.add'))}</button>
    <fieldset class="plan-box"><legend>${h(t('plan.ending'))}</legend>
      <textarea data-a="e.0" rows="2" maxlength="260" aria-label="${h(t('plan.ending'))}" placeholder="${h(t('plan.ending.ph'))}">${h(a.endings[0] || '')}</textarea>
      ${a.endings.length > 1 ? `<p class="meta">${h(t('plan.ending.other'))}</p><div class="plan-hooks">${a.endings.slice(1).map((x, i) => `<button type="button" class="chip" data-act="endpick" data-i="${i + 1}">${h(x)}</button>`).join('')}</div>` : ''}</fieldset>
    <div class="plan-box plan-warn" id="planWarn">${warnHtml()}</div>
    <div class="plan-box"><label class="field"><span>${h(t('plan.refine.notes'))}</span><textarea data-n="notes" rows="2" maxlength="2000" placeholder="${h(t('plan.refine.ph'))}">${h(P.notes)}</textarea></label>
      <div class="plan-actions"><button type="button" class="btn" data-act="refine"${key && !P.busy ? '' : ' disabled'}>${h(t('plan.refine'))}</button>${key ? '' : `<small class="hint">${h(t('plan.refine.nokey'))}</small>`}</div>
      ${last?.result?.changes?.length ? `<h4>${h(t('plan.changes.h'))}</h4><ul class="plan-changes">${last.result.changes.map(x => `<li>${h(x)}</li>`).join('')}</ul><p class="meta">${h(last.cached ? t('plan.by.cached', { m: last.served || last.model }) : t('plan.by', { m: last.served || last.model, s: Math.round((last.ms || 0) / 1000), n: last.attempts || 1 }))}</p>` : ''}
      ${refs.length ? `<h4>${h(t('plan.hist.h'))}</h4><div class="plan-hooks" role="group" aria-label="${h(t('plan.hist.aria'))}"><button type="button" class="chip" data-act="hist" data-i="-1">${h(t('plan.hist.orig'))}</button>${refs.map((x, i) => `<button type="button" class="chip" data-act="hist" data-i="${i}">${h(t('plan.hist.n', { n: i + 1 }))}</button>`).join('')}</div>` : ''}</div>
    <div class="plan-actions"><button type="button" class="btn" data-act="${ideaRounds(P.plan).length ? 'toangles' : 'toidea'}">${h(t(ideaRounds(P.plan).length ? 'plan.toangles' : 'plan.toidea'))}</button>
      <button type="button" class="btn primary" data-act="tobrief"${P.busy ? ' disabled' : ''}>${h(P.busy === 'brief' ? t('plan.saving') : t('plan.tobrief'))}</button></div></section>`;
}
function engines() {
  const s = state.status || {}, list = [];
  if (s.codex?.cli) list.push('codex');
  if (s.claude?.cli) list.push('cli');
  list.push('session');
  if (!list.includes(P.engine)) P.engine = defaultEngine(s);
  return list;
}
function briefHtml() {
  const b = P.plan?.brief; if (!b) return editHtml();
  const pl = b.plan, sent = P.plan.status === 'sent' && P.plan.jobId, x = P.exp;
  const row = (k, v) => (v ? `<div><dt>${h(k)}</dt><dd>${v}</dd></div>` : '');
  return `<section class="card plan-card">
    <h3>${h(t('plan.brief.h'))}</h3><p class="plan-lead">${h(t('plan.brief.lead'))}</p>${P.plan.autoNote ? `<p class="notice">${h(t('plan.auto.note'))}</p>` : ''}${planError()}
    <dl class="plan-brief">
      ${row(t('plan.b.topic'), h(b.topic))}
      ${row(t('plan.b.angle'), `<b>${h(pl.angle.title)}</b>${pl.angle.pitch ? `<br>${h(pl.angle.pitch)}` : ''}`)}
      ${row(t('plan.hook'), `<q>${h(pl.hook.line)}</q>${pl.hook.visual ? `<br><small>${h(pl.hook.visual)}</small>` : ''}`)}
      ${row(t('plan.b.format'), `${h(b.format)} · ${+b.duration} ${h(t('sec'))} (${h(t('plan.timing.sum', { s: pl.rhythm.total, d: b.duration }))})`)}
      ${row(t('plan.b.lang'), h(b.languages.join(' + ').toUpperCase()))}
      ${row(t('plan.b.look'), lookPicker(P.looks, b.look, t('plan.b.look.aria')))}
      ${row(t('plan.b.arc'), h(tk('plan.arc.' + b.arc, b.arc)))}
      ${row(t('plan.b.scenes'), `<ol class="plan-outline">${pl.structure.map(s => `<li><span class="chip beat">${h(beatName(s.beat))}</span> <span class="meta">${+s.seconds} ${h(t('sec'))} · ${h(t('plan.pace.' + s.pace))}</span><div>${h(s.summary)}</div>${s.say_sample ? `<q>${h(s.say_sample)}</q>` : ''}${s.visual_metaphor ? `<small>${h(s.visual_metaphor)}</small>` : ''}</li>`).join('')}</ol>`)}
      ${row(t('plan.b.ending'), pl.ending ? `<q>${h(pl.ending)}</q>` : '')}
      ${row(t('plan.risks.h'), pl.risk_notes.length ? `<ul>${pl.risk_notes.map(r => `<li>${h(r)}</li>`).join('')}</ul>` : '')}
      ${row(t('plan.b.refs'), (b.references || []).map(r => `${h(r.title || r.id)}${r.keep ? ` <small>(${h(r.keep)})</small>` : ''}`).join('<br>'))}
      ${row(t('plan.b.pack'), b.pack ? h(b.pack.title || b.pack.id) : '')}
    </dl>
    <div id="planProduction"></div>
    <details class="plan-notes"><summary>${h(t('plan.b.notes'))}</summary><pre>${h(b.notes)}</pre></details>
    <p class="meta">${h(pl.model ? t('plan.b.model', { m: pl.model, n: pl.rounds }) : t('plan.b.manual'))}</p>
    <fieldset class="plan-box"><legend>${h(t('plan.who'))}</legend>
      ${engines().map(e => `<label class="check"><input type="radio" name="planEngine" data-engine="${e}"${P.engine === e ? ' checked' : ''}> <span>${h(t('plan.eng.' + e))}</span></label>`).join('')}
      ${P.engine === 'codex' ? codexModelField(state.status?.codex, LS.get('codexModel', ''), 'planCodexModel') : ''}
      <label class="check"><input type="checkbox" data-c="autoRender"${P.autoRender ? ' checked' : ''}> <span>${h(t('plan.autorender'))}</span></label></fieldset>
    ${notice()}${sent ? `<p class="notice" role="status">${h(t('plan.sent', { id: P.plan.jobId }))} <button type="button" class="btn plan-small" data-act="studio">${h(t('plan.sent.open'))}</button></p>` : ''}
    <div class="plan-actions"><button type="button" class="btn" data-act="backedit">${h(t('plan.back.edit'))}</button>
      <button type="button" class="btn primary" data-act="send"${P.busy ? ' disabled' : ''}>${h(P.busy === 'send' ? t('plan.sending') : sent ? t('plan.again') : t('plan.send'))}</button></div>
    <div class="plan-box"><h4>${h(t('plan.export.h'))}</h4><p class="meta">${h(t('plan.export.hint'))}</p>
      <div class="plan-actions"><button type="button" class="btn" data-act="export" data-id="claude"${P.busy ? ' disabled' : ''}>${h(t('plan.export.claude'))}</button>
        <button type="button" class="btn" data-act="export" data-id="codex"${P.busy ? ' disabled' : ''}>${h(t('plan.export.codex'))}</button>${P.busy === 'export' ? `<span class="meta" role="status">${h(t('plan.exporting'))}</span>` : ''}</div>
      ${x ? (x.na ? `<p class="notice" role="status">${h(t('plan.export.na'))}</p>` : `<div class="plan-export" role="status"><p><b>${h(t('plan.export.dir', { d: x.dir || '' }))}</b></p>${x.files?.length ? `<p class="meta">${h(t('plan.export.files', { f: x.files.join(', ') }))}</p>` : ''}
        ${x.prompt ? `<label class="field"><span>${h(t('plan.prompt'))}</span><textarea id="planPrompt" rows="4" readonly>${h(x.prompt)}</textarea></label><button type="button" class="btn plan-small" data-act="copy">${h(t('plan.copy'))}</button> <span class="meta" id="planCopied" role="status"></span>` : ''}</div>`) : ''}</div></section>`;
}
function listHtml() {
  return `<section class="card plan-list"><div class="plan-top"><h3>${h(t('plan.mine'))}</h3><button type="button" class="btn plan-small" data-act="new">${h(t('plan.new'))}</button></div>
    ${P.plans.length ? `<ul>${P.plans.map(p => { const title = p.title || p.idea || p.id, st = stateOf(p);
      return `<li${p.id === P.plan?.id ? ' class="cur"' : ''}><button type="button" class="plan-open" data-act="open" data-id="${h(p.id)}" aria-label="${h(t('plan.open', { t: title }))}"${p.id === P.plan?.id ? ' aria-current="true"' : ''}>
        <span class="t">${h(p.idea || p.id)}</span><span class="meta"><span class="chip ${h(st === 'sent' ? 'done' : st === 'error' ? 'error' : st === 'brief' ? 'storyboard' : BUSY.includes(st) ? 'storyboarding' : 'brief')}">${h(tk('plan.st.' + st, st))}</span>
        ${p.title ? ` ${h(p.title)} ·` : ''} ${h(p.format || '')} · ${+p.duration || 0} ${h(t('sec'))} · ${h(new Date(p.updatedAt).toLocaleString(UI === 'ru' ? 'ru-RU' : 'en-GB', { day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit' }))}</span></button>
        <button type="button" class="link" data-act="del" data-id="${h(p.id)}" aria-label="${h(t('plan.del.aria', { t: title }))}">${h(t('plan.del'))}</button></li>`; }).join('')}</ul>` : `<p class="meta">${h(t('plan.mine.empty'))}</p>`}</section>`;
}
const shelfLooks = ['one-dot', 'paper-marker', 'word-stack', 'street-poster', 'exploded-layers', 'editorial', 'signal'];
let shelfPreview = 'word-stack';
function archiveShelf() {
  const looks = shelfLooks.map(lookOfId).filter(Boolean);
  if (!looks.length) return '';
  const selected = looks.find(look => look.id === shelfPreview) || looks[0];
  const applyLabel = t(P.draft.look === selected.id ? 'archive.apply' : 'archive.use');
  return `<section class="archive-shelf" aria-labelledby="archiveHeading">
    <div class="archive-intro">
      <h2 id="archiveHeading">${h(t('archive.title'))}</h2>
      <button type="button" class="btn" data-act="archiveStart">${h(t('archive.start'))}</button>
    </div>
    <div class="archive-stage">
      <button type="button" class="archive-arrow" data-act="archiveStep" data-v="-1" aria-label="${h(t('archive.prev'))}">←</button>
      <div class="archive-cases" role="group" aria-label="${h(t('archive.shelf'))}">${looks.map((look, index) =>
        `<button type="button" class="archive-case" data-act="archiveLook" data-v="${h(look.id)}" aria-pressed="${selected === look}"
          aria-label="${h(lookName(look.id))}">
          <span class="archive-spine" aria-hidden="true"><span>${String(index + 1).padStart(2, '0')}</span><b>${h(lookName(look.id))}</b></span>
          <span class="archive-cover" aria-hidden="true"><img src="/ui/look-${h(look.id)}.jpg" alt="" width="420" height="236">
            <b>${h(lookName(look.id))}</b><span>16:9 / 9:16</span></span>
        </button>`
      ).join('')}</div>
      <button type="button" class="archive-arrow" data-act="archiveStep" data-v="1" aria-label="${h(t('archive.next'))}">→</button>
    </div>
    <div class="archive-caption">
      <p class="archive-info" aria-live="polite"><strong>${h(lookName(selected.id))}</strong><span>${h(lookDescription(selected))}</span></p>
      <button type="button" class="btn primary" data-act="archiveApply"${P.draft.look === selected.id ? ' disabled' : ''}>${h(applyLabel)}</button>
    </div>
  </section>`;
}
function previewShelfLook(id) {
  const look = lookOfId(id);
  if (!look || !shelfLooks.includes(id)) return;
  shelfPreview = id;
  const shelf = root.querySelector('.archive-shelf');
  if (!shelf) return;
  shelf.querySelectorAll('.archive-case').forEach(button => button.setAttribute('aria-pressed', String(button.dataset.v === id)));
  shelf.querySelector('.archive-info strong').textContent = lookName(id);
  shelf.querySelector('.archive-info span').textContent = lookDescription(look);
  const apply = shelf.querySelector('[data-act=archiveApply]');
  apply.disabled = P.draft.look === id;
  apply.textContent = t(apply.disabled ? 'archive.apply' : 'archive.use');
}
function stepShelfLook(direction) {
  const choices = shelfLooks.filter(lookOfId);
  if (!choices.length) return;
  const index = Math.max(0, choices.indexOf(shelfPreview));
  previewShelfLook(choices[(index + direction + choices.length) % choices.length]);
}

function render() {
  if (!root) return;
  const busy = isBusy(P.plan);
  root.dataset.step = P.step;
  root.innerHTML = `<div class="plan-wrap">${P.step === 1 && !busy ? archiveShelf() : ''}<header class="plan-head"><h2>${h(t('plan.h'))}</h2><p class="plan-lead">${h(t('plan.lead'))}</p>${stepsHtml()}</header>
    ${busy ? busyHtml() : P.step === 4 ? briefHtml() : P.step === 3 ? editHtml() : P.step === 2 ? anglesHtml() : ideaHtml()}${listHtml()}</div>`;
  if (!busy && P.step === 4 && P.plan?.brief) {
    const brief = P.plan.brief;
    attachProduction(P.plan.id, root.querySelector('#planProduction'), { supported: !isMotionLook(brief.look), languages: brief.languages, template: lookOfId(brief.look)?.category === 'template' });
  }
  if (busy) { drawBusyLine(); const el = root.querySelector('#planElapsed'); if (el) el.textContent = t('plan.busy.sec', { s: Math.max(0, Math.round((Date.now() - P.t0) / 1000)) }); }
}

// ─── actions ─────────────────────────────────────────────────────────────────────────────────
let saveT = null;
function saveAngle(now) {   // the edited outline is kept on the server, quietly
  clearTimeout(saveT);
  const run = async () => { const p = P.plan; if (!p || !P.angle || isBusy(p)) return; const r = await api(`/api/plans/${p.id}/choose`, { method: 'POST', body: { angleId: p.chosen || P.angle.id, angle: P.angle } }).catch(() => null); if (r && P.plan?.id === r.id) P.plan = r; };
  if (now) return run(); saveT = setTimeout(run, 900);
}
function setPath(path, value) {
  const a = P.angle, k = path.split('.');
  if (k[0] === 's') a.structure[+k[1]][k[2]] = k[2] === 'seconds' ? Math.min(120, Math.max(1, parseFloat(value) || 1)) : value;
  else if (k[0] === 'e') { a.endings[+k[1]] = value; if (!value.trim() && a.endings.length === 1) a.endings = []; }
  else if (k[0] === 'hook') a.hook[k[1]] = value;
  else a[k[0]] = value;
}
async function dropEmpty() {   // a plan that never got an answer is not worth keeping in the list
  const p = P.plan; if (p && !p.rounds.length && !isBusy(p) && (!p.chosen || p.chosen === 'manual' && !p.angle?.title && !sumText(p.angle))) await api(`/api/plans/${p.id}/delete`, { method: 'POST' }).catch(() => {});
}
const sumText = a => (a?.structure || []).some(s => s.summary || s.say_sample || s.visual_metaphor);
async function start(path, extra = {}) {
  if (!P.draft.idea.trim()) { P.err = t('plan.need.idea'); render(); root.querySelector('#planIdea')?.focus(); return; }
  await dropEmpty();
  const plan = await call(path, { ...inputOf(), ...extra }, 'start');
  if (plan) { P.round = -1; P.hookPick = null; P.notes = ''; setPlan(plan); await loadPlans(); }
  render();
}
async function toBrief(overrides = {}) {
  const a = P.angle; if (!a) return;
  if (!a.title.trim() && !sumText(a)) { P.err = t('plan.need.scene'); return render(); }
  clearTimeout(saveT);
  const d = P.draft, plan = await call(`/api/plans/${P.plan.id}/brief`, { angle: a, overrides: { look: d.look, format: d.format, duration: +d.duration, languages: langsOf(d), notes: d.notes, references: d.references, pack: d.pack,
    ...Object.fromEntries(EXTRA.map(k => [k, d.extra[k] ?? null])), ...overrides } }, 'brief');
  if (plan) { setPlan(plan, true); P.step = 4; await loadPlans(); }
  render();
}
async function send(engine, quiet) {
  const plan = P.plan; if (!plan?.brief) return null;
  if (productionDraft(plan.id).pending.size) { P.err = t('production.reading'); render(); return null; }
  const production = productionPayload(plan.id, !isMotionLook(plan.brief.look), plan.brief.languages);
  const voices = { ...plan.brief.voices, ...production?.voices };
  const captions = plan.brief.captions ?? (lookOfId(plan.brief.look)?.category === 'template');
  P.err = ''; P.busy = quiet ? 'export' : 'send'; render();
  try {
    const job = await api('/api/jobs', { method: 'POST', body: { ...plan.brief, production, voices, captions, engine, ...(engine === 'codex' ? { codexModel: LS.get('codexModel', '') } : {}), autoRender: !!P.autoRender && !quiet, uiLang: UI, planId: plan.id } });
    const marked = await api(`/api/plans/${plan.id}/sent`, { method: 'POST', body: { jobId: job.id } }).catch(() => null);
    if (marked && P.plan?.id === marked.id) P.plan = marked;
    TVH.emit('jobs:changed', job); loadPlans().then(() => { if (state.view === 'plan') render(); });
    if (!quiet) { P.busy = ''; state.selected = job.id; LS.set('job', job.id); setView('studio'); refreshJobs(); refreshDetail(true); }
    return job;
  } catch (e) { P.err = e.message; return null; }
  finally { if (!quiet) { P.busy = ''; render(); } }
}
async function exportTo(target) {
  let jobId = P.plan.jobId;
  if (jobId && !(await api(`/api/jobs/${jobId}`).catch(() => null))) jobId = null;
  if (!jobId) jobId = (await send('session', true))?.id;   // an export needs a job folder: it waits for a chat session and runs nothing
  if (!jobId) { P.busy = ''; return render(); }
  P.busy = 'export'; render();
  try {
    const r = await fetch('/api/handoff/export', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ jobId, target, open: true }) }), j = await r.json().catch(() => ({}));
    if (r.status === 404 && !j.dir) P.exp = { na: true }; else if (!r.ok) P.err = j.error || r.statusText; else P.exp = j;
  } catch (e) { P.err = e.message; }
  P.busy = ''; render();
}
async function copyPrompt() {
  const ta = root.querySelector('#planPrompt'), out = root.querySelector('#planCopied'); if (!ta) return;
  let ok = false;
  try { await navigator.clipboard.writeText(ta.value); ok = true; } catch { try { ta.select(); ok = document.execCommand('copy'); } catch {} }
  if (out) out.textContent = t(ok ? 'plan.copied' : 'plan.copy.fail');
}
async function openPlan(id) {
  await saveAngle(true);
  const plan = await api(`/api/plans/${id}`).catch(() => null);
  P.err = ''; P.msg = ''; P.round = -1; P.hookPick = null; P.notes = '';
  if (plan) setPlan(plan); else { setPlan(null); P.step = 1; }
  render(); root.scrollIntoView({ block: 'start' });
}
function newPlan(draft) { stopPoll(); P.plan = null; P.angle = null; P.exp = null; LS.set('plan', null); P.draft = { ...blank(), ...(draft || {}) }; saveDraft(); P.step = 1; P.err = ''; P.msg = ''; P.round = -1; P.hookPick = null; P.notes = ''; }

const ACT = {
  archiveStart: () => root.querySelector('#planIdea')?.focus(),
  archiveLook: button => previewShelfLook(button.dataset.v),
  archiveStep: button => stepShelfLook(Number(button.dataset.v)),
  archiveApply: () => {
    P.draft.look = shelfPreview;
    saveDraft();
    render();
    root.querySelector('#planIdea')?.focus();
  },
  step: b => { const n = +b.dataset.i; if (n === P.step) return; if (P.step === 3) saveAngle(true); if (n === 4 && !(P.plan?.brief && ['brief', 'sent'].includes(P.plan.status))) return toBrief(); P.step = n; P.err = ''; P.msg = ''; render(); },
  ex: b => { P.draft.idea = t('plan.ex' + b.dataset.i); saveDraft(); render(); root.querySelector('#planIdea')?.focus(); },
  fmt: b => { P.draft.format = b.dataset.v; saveDraft(); render(); },
  lang: b => { P.draft.lang = b.dataset.v; saveDraft(); render(); },
  refs: () => setView('refs'),
  rmref: b => { P.draft.references.splice(+b.dataset.i, 1); saveDraft(); render(); },
  rmpack: () => { P.draft.pack = null; P.draft.extra = {}; saveDraft(); render(); },
  suggest: () => start('/api/plans'),
  auto: () => start('/api/plans/auto'),
  manual: () => start('/api/plans', { manual: true }),
  cancel: async () => { const p = await call(`/api/plans/${P.plan.id}/cancel`); stopPoll(); P.autoSend = false; if (p) { if (!p.rounds.length && !p.chosen) { await api(`/api/plans/${p.id}/delete`, { method: 'POST' }).catch(() => {}); const d = P.draft; newPlan(); P.draft = d; saveDraft(); } else setPlan(p); } await loadPlans(); render(); },
  toidea: () => { P.step = 1; render(); },
  toangles: () => { saveAngle(true); P.step = 2; render(); },
  backedit: () => { P.step = 3; render(); },
  round: b => { P.round = +b.dataset.v; render(); },
  hookpick: b => { const x = ideaRounds(P.plan)[Math.max(P.round, 0)]?.result?.hook_options?.[+b.dataset.i]; P.hookPick = P.hookPick === x ? null : x; render(); },
  pick: async b => {
    const r = ideaRounds(P.plan)[Math.max(P.round, 0)], a = r?.result?.angles?.find(x => x.id === b.dataset.id); if (!a) return;
    const angle = clone(a); if (P.hookPick) angle.hook.line = P.hookPick;
    const plan = await call(`/api/plans/${P.plan.id}/choose`, { angleId: a.id, angle }, 'pick');
    if (plan) { P.hookPick = null; setPlan(plan, true); P.step = 3; await loadPlans(); }
    render();
  },
  more: async () => { const plan = await call(`/api/plans/${P.plan.id}/more`, {}, 'more'); if (plan) { P.round = -1; setPlan(plan, true); P.step = 2; } render(); },
  up: b => { const i = +b.dataset.i, s = P.angle.structure; [s[i - 1], s[i]] = [s[i], s[i - 1]]; saveAngle(); render(); },
  down: b => { const i = +b.dataset.i, s = P.angle.structure; [s[i + 1], s[i]] = [s[i], s[i + 1]]; saveAngle(); render(); },
  delscene: b => { P.angle.structure.splice(+b.dataset.i, 1); saveAngle(); render(); },
  addscene: () => { P.angle.structure.push({ beat: 'proof', summary: '', say_sample: '', visual_metaphor: '', seconds: 8, pace: 'steady' }); saveAngle(); render(); root.querySelector('.plan-scene:last-child textarea')?.focus(); },
  pace: b => { P.angle.structure[+b.dataset.i].pace = b.dataset.v; saveAngle(); render(); },
  hookset: b => { const x = ideaRounds(P.plan).at(-1)?.result?.hook_options?.[+b.dataset.i]; if (x) { P.angle.hook.line = x; saveAngle(); render(); } },
  endpick: b => { const e = P.angle.endings, i = +b.dataset.i; [e[0], e[i]] = [e[i], e[0]]; saveAngle(); render(); },
  refine: async () => { clearTimeout(saveT); const plan = await call(`/api/plans/${P.plan.id}/refine`, { notes: P.notes, angle: P.angle }, 'refine'); if (plan) { P.notes = ''; setPlan(plan, true); } render(); },
  hist: b => { const i = +b.dataset.i, src = i < 0 ? [...ideaRounds(P.plan)].reverse().flatMap(r => r.result.angles).find(a => a.id === P.plan.chosen) : refineRounds(P.plan)[i]?.result?.angle; if (src) { P.angle = clone(src); saveAngle(); render(); } },
  tobrief: () => toBrief(),
  send: () => send(P.engine),
  export: b => exportTo(b.dataset.id),
  copy: copyPrompt,
  studio: () => { state.selected = P.plan.jobId; LS.set('job', P.plan.jobId); setView('studio'); refreshJobs(); refreshDetail(true); },
  open: b => openPlan(b.dataset.id),
  new: async () => { await saveAngle(true); newPlan(); render(); root.querySelector('#planIdea')?.focus(); },
  del: async b => { if (!confirm(t('plan.del.confirm'))) return; await api(`/api/plans/${b.dataset.id}/delete`, { method: 'POST' }).catch(() => {}); if (P.plan?.id === b.dataset.id) { const d = P.draft; newPlan(); P.draft = d; saveDraft(); } await loadPlans(); render(); },
};
if (root) {
  root.addEventListener('keydown', event => {
    if (!event.target.closest('.archive-cases') || !['ArrowLeft', 'ArrowRight'].includes(event.key)) return;
    event.preventDefault();
    stepShelfLook(event.key === 'ArrowLeft' ? -1 : 1);
    root.querySelector('.archive-case[aria-pressed=true]')?.focus();
  });
  root.addEventListener('click', async e => {
    const trigger = e.target.closest('[data-catalog]');
    if (trigger) {
      const final = P.step === 4;
      const looks = final ? P.looks : [{ id: 'auto', label: t('look.auto') }, ...P.looks];
      openLookCatalog({ looks, trigger, selected: final ? P.plan.brief.look : P.draft.look, onChoose: id => {
        if (final && id === P.plan.brief.look) return;
        const d = P.draft; d.look = id;
        if (isMotionLook(id)) { d.format = '9:16'; if (d.lang === 'both') d.lang = UI === 'ru' ? 'ru' : 'en'; }
        saveDraft();
        if (final) toBrief(); else render();
      } });
      return;
    }
    const b = e.target.closest('[data-act]'); if (!b || b.disabled || !root.contains(b)) return;
    const sel = `[data-act="${b.dataset.act}"]${b.dataset.i != null ? `[data-i="${b.dataset.i}"]` : ''}${b.dataset.v != null ? `[data-v="${b.dataset.v}"]` : ''}${b.dataset.id != null ? `[data-id="${b.dataset.id}"]` : ''}`;
    try { await ACT[b.dataset.act]?.(b); } catch (err) { P.err = err.message; P.busy = ''; render(); }
    if (!root.contains(document.activeElement) || document.activeElement === document.body) root.querySelector(sel)?.focus({ preventScroll: true });   // keyboard users stay where they were after a redraw
  });
  root.addEventListener('input', e => {
    const el = e.target;
    if (el.dataset.d) {
      P.draft[el.dataset.d] = el.dataset.d === 'duration' ? +el.value : el.value; saveDraft();
      if (el.dataset.d === 'duration') { const out = root.querySelector('#planDur'); if (out) out.textContent = `${el.value} ${t('sec')}`; }
      if (el.dataset.d === 'idea') { const ex = root.querySelector('#planEx'); if (ex) ex.hidden = !!el.value.trim(); }
    } else if (el.dataset.keep != null) { const r = P.draft.references[+el.dataset.keep]; if (r) { r.keep = el.value; saveDraft(); } }
    else if (el.dataset.a && P.angle) { setPath(el.dataset.a, el.value); saveAngle(); if (/seconds$|visual_metaphor$|summary$|^hook\.line$/.test(el.dataset.a)) drawTiming(); }
    else if (el.dataset.n) P[el.dataset.n] = el.value;
  });
  root.addEventListener('change', e => {
    const el = e.target;
    if (el.dataset.c) P[el.dataset.c] = el.checked;
    else if (el.id === 'planCodexModel') LS.set('codexModel', el.value);
    else if (el.dataset.engine) { P.engine = el.dataset.engine; LS.set('planEngine', P.engine); render(); root.querySelector('[data-engine="' + P.engine + '"]')?.focus(); }
    else if (el.dataset.a === 'arc' || /\.beat$/.test(el.dataset.a || '')) drawTiming();
  });
}

// ─── the tab and the bus ─────────────────────────────────────────────────────────────────────
const typing = () => root.contains(document.activeElement) && /^(TEXTAREA|INPUT|SELECT)$/.test(document.activeElement.tagName);
async function show() {
  if (!P.loaded) render();
  const [looks, st] = await Promise.all([P.looks.length ? null : api('/api/looks').catch(() => null), api('/api/ideation/status').catch(() => null), loadPlans()]);
  if (looks) P.looks = looks.looks || [];
  if (st) P.key = !!st.key;
  if (!P.loaded) {
    P.loaded = true;
    const id = LS.get('plan', null), plan = id && /^[\w-]+$/.test(id) ? await api(`/api/plans/${id}`).catch(() => null) : null;
    if (plan && !P.plan) setPlan(plan);
    render();
  } else if (!typing()) render();
}
TVH.view('plan', { show });
TVH.on('ui:lang', () => { if (P.loaded) render(); });
let planStatusSignature = '';
TVH.on('status', s => {
  const key = !!s.ideation, signature = JSON.stringify([key, s.codex, s.claude?.cli, s.claude?.cliLogin]);
  if (signature === planStatusSignature) return;
  planStatusSignature = signature; P.key = key;
  if (state.view === 'plan' && !typing()) render();
});
TVH.on('ref:use', r => {
  if (!r || typeof r !== 'object') return;
  const refs = P.draft.references, id = String(r.id || r.url || r.title || '');
  if (!refs.some(x => x.id === id)) {
    if (refs.length >= 8) { P.msg = t('plan.ref.max'); if (state.view === 'plan') render(); return; }
    refs.push({ id, title: String(r.title || ''), author: String(r.author || ''), url: String(r.url || ''), poster: String(r.poster || ''), tags: Array.isArray(r.tags) ? r.tags.slice(0, 12).map(String) : [], prompt: String(r.prompt || '').slice(0, 8000), keep: t('plan.ref.keep.def') });
    saveDraft();
  }
  P.msg = t('plan.ref.added', { t: r.title || t('plan.ref.untitled') });
  if (state.view === 'plan') render();
});
TVH.on('pack:apply', pack => {
  if (!pack || typeof pack !== 'object') return;
  const d = P.draft;
  d.pack = { id: String(pack.id || ''), title: String(pack.title || ''), notes: String(pack.notes || '') };
  if (pack.look) d.look = P.looks.some(l => l.id === pack.look) || !P.looks.length ? pack.look : d.look;
  if (pack.format === '9:16' || pack.format === '16:9') d.format = pack.format;
  if (+pack.duration) d.duration = Math.min(180, Math.max(15, +pack.duration));
  const ls = (pack.languages || []).filter(l => l === 'ru' || l === 'en'); if (ls.length) d.lang = ls.length > 1 ? 'both' : ls[0];
  d.extra = Object.fromEntries(EXTRA.filter(k => pack[k] != null && pack[k] !== '' && !(Array.isArray(pack[k]) && !pack[k].length)).map(k => [k, pack[k]]));
  for (const r of pack.references || []) if (r && d.references.length < 8 && !d.references.some(x => x.id === r.id)) d.references.push({ id: String(r.id || ''), title: String(r.title || ''), author: String(r.author || ''), url: String(r.url || ''), poster: String(r.poster || ''), tags: Array.isArray(r.tags) ? r.tags.map(String) : [], prompt: String(r.prompt || ''), keep: String(r.keep || t('plan.ref.keep.def')) });
  if (isMotionLook(d.look)) { d.format = '9:16'; if (d.lang === 'both') d.lang = UI === 'ru' ? 'ru' : 'en'; }
  saveDraft(); P.msg = t('plan.pack.applied', { t: d.pack.title || d.pack.id }); P.err = '';
  if (!isBusy(P.plan) && P.step !== 4) { if (!P.plan) P.step = 1; }
  if (state.view === 'plan') render(); else setView('plan');
});
TVH.on('plan:idea', x => {
  if (!x || typeof x !== 'object') return;
  saveAngle(true);
  newPlan({ idea: String(x.idea || '').slice(0, 2000), ...(x.look ? { look: String(x.look) } : {}), ...(x.format === '9:16' || x.format === '16:9' ? { format: x.format } : {}),
    references: (Array.isArray(x.references) ? x.references : []).slice(0, 8).map(r => ({ id: String(r.id || ''), title: String(r.title || ''), author: String(r.author || ''), url: String(r.url || ''), poster: String(r.poster || ''), tags: Array.isArray(r.tags) ? r.tags.map(String) : [], prompt: String(r.prompt || ''), keep: String(r.keep || t('plan.ref.keep.def')) })) });
  if (state.view === 'plan') render(); else setView('plan');
  root.querySelector('#planIdea')?.focus();
});
TVH.on('pack:capture', x => {
  if (typeof x?.reply !== 'function') return;
  const d = P.draft, b = P.plan?.brief;
  x.reply({ look: d.look === 'auto' ? b?.look || 'auto' : d.look, format: d.format, duration: +d.duration, languages: langsOf(d), music: d.extra.music || 'auto', arc: d.extra.arc || b?.arc || 'auto', captions: !!d.extra.captions, voices: d.extra.voices || {},
    library: d.extra.library || [], castIdeas: d.extra.castIdeas || '', worldIdeas: d.extra.worldIdeas || '', notes: d.notes, references: clone(d.references) });
});
})();
