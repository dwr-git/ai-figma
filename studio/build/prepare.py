#!/usr/bin/env python3
"""Готовит исходный проект (FigCraft) к сборке AI Макеты. Запускается перед trunk (packaging/web/package.sh).

Исходный код в репозитории лежит БЕЗ наших правок — ровно как в storytold/figcraft (ревизия в
studio/UPSTREAM). Всё, чем AI Макеты отличается внутри редактора, — точечные замены ниже; они делаются в
рабочей копии на машине сборки. Обновление на свежий исходный проект: заменить дерево исходников, оставить
studio/, apps/figcraft-web-boot/ и .github/, запустить сборку. Если исходный проект изменил место,
которое мы правим, сборка остановится здесь и назовёт его.

Мост страницы не нужен: свежий исходный проект сам даёт странице window.figcraft (команды) и режим
«хозяина» (data-host="page" на холсте: открытие и сохранение файлов событиями) — ими пользуется studio.js.

Повторный запуск ничего не портит: сделанная замена распознаётся и пропускается.
"""
import re
import pathlib
import shutil
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
NAME = 'AI Макеты'
UPSTREAM_NAME = 'FigCraft'
# Адрес-метка: по нему страница (studio/web/studio.js) узнаёт «Все приложения» и уходит на homeUrl.
HOME_MARK = 'https://studio.invalid/home'
done = []


def stop(path, what, detail):
    sys.exit(f'prepare.py: {path}: «{what}» — {detail}. Исходный проект изменил это место: поправьте studio/build/prepare.py.')


def edit(path, old, new, what, count=1):
    p = ROOT / path
    s = p.read_text(encoding='utf-8')
    grows = old in new  # замена дописывает к старому тексту: сделана, если новый текст уже есть
    if (new in s) if grows else (old not in s and (not new or new in s)):
        done.append(f'= {what}')
        return
    if s.count(old) != count:
        stop(path, what, f'ожидалось {count} вхождений, найдено {s.count(old)}')
    p.write_text(s.replace(old, new), encoding='utf-8')
    done.append(f'+ {what}')



W = 'apps/figcraft-web/src/'
U = 'crates/ui-egui/src/'

# 1. Русский интерфейс, пока язык не выбран в настройках («язык системы» = русский).
edit(W + 'web.rs', 'web_sys::window().and_then(|w| w.navigator().language())', 'Some("ru".to_string())', 'русский по умолчанию')

# 2. Наружу программа не ссылается.
edit(U + 'dialogs.rs', 'ui.hyperlink_to("getartcraft.com/apps/figcraft", "https://getartcraft.com/apps/figcraft");',
     f'ui.hyperlink_to("Все приложения", "{HOME_MARK}");', 'ссылка в «О программе»')
edit(U + 'dialogs.rs', '    ui.hyperlink_to(tr("Join us on Discord"), "https://discord.gg/artcraft");\n', '', 'без ссылки на Discord')
edit(U + 'dialogs.rs', 'const ISSUES: &str = "https://github.com/storytold/figcraft/issues";', 'const ISSUES: &str = "«Ошибка» (панель помощника)";', 'куда сообщать об ошибке')
edit(U + 'app/commands.rs', 'self.services.open_url("https://getartcraft.com/apps/figcraft")', f'self.services.open_url("{HOME_MARK}")', 'справка → «Все приложения»')

# 3. Значок и название программы (id, имена файлов и ключи настроек не трогаем).
for f in ('framework.rs', 'lib.rs'):
    edit(U + f, '../../../assets/app-icon/hicolor/128x128/apps/ai.storyteller.figcraft.png', '../../../studio/web/apple-touch-icon.png', f'значок программы ({f})')
edit(U + 'theme.rs', '../../../assets/app-icon/figcraft-64.png', '../../../studio/web/apple-touch-icon.png', 'значок программы (theme.rs)')
edit(U + 'framework.rs', 'AppInfo { id: "figcraft", name: "FigCraft",', f'AppInfo {{ id: "figcraft", name: "{NAME}",', 'название: framework.rs')
edit(U + 'channel.rs', 'if is_nightly() { "FigCraft Nightly" } else { "FigCraft" }', f'if is_nightly() {{ "FigCraft Nightly" }} else {{ "{NAME}" }}', 'название: channel.rs')

edit(U + 'theme.rs', 'painter.layout_no_wrap("Fig".into(), font.clone(), t.text)', 'painter.layout_no_wrap("AI ".into(), font.clone(), t.text)', 'надпись на стартовом экране (1)')
edit(U + 'theme.rs', 'egui::Align2::LEFT_CENTER, "Craft", font, t.accent_text)', 'egui::Align2::LEFT_CENTER, "Макеты", font, t.accent_text)', 'надпись на стартовом экране (2)')

# 3a. Новый файл — сразу с русскими именами.
edit('crates/engine/src/session/new.rs', 'Document::new("Untitled")', 'Document::new("Без названия")', 'имя нового файла (1)')
edit('crates/engine/src/cmd/file.rs', '{ "Untitled board" } else { "Untitled" }', '{ "Доска" } else { "Без названия" }', 'имя нового файла (2)')
edit('crates/engine/src/cmd/file/load.rs', 'loaded.doc.name == "Untitled"', 'loaded.doc.name == "Untitled" || loaded.doc.name == "Без названия"', 'имя нового файла (3)', 2)
edit('crates/engine/src/cmd/page.rs', 'format!("Page {}", doc.pages.len() + 1)', 'format!("Страница {}", doc.pages.len() + 1)', 'имя страницы (1)')
edit('crates/doc/src/lib.rs', 'add_page("Page 1")', 'add_page("Страница 1")', 'имя страницы (2)', 2)

# 3b. О сохранении на сервер сообщает страница, под настоящим именем; второе сообщение не нужно.
edit(U + 'dialogs/export.rs', '    } else {\n        app.toast(trf("Saved {name}", &[("name", &result_file_name(result))]));\n    }\n',
     '    } else if !(cfg!(target_arch = "wasm32") && result_file_name(result).ends_with(".figcraft")) {\n        app.toast(trf("Saved {name}", &[("name", &result_file_name(result))]));\n    }\n', 'сообщение о сохранении')

# 4. Русский перевод (crates/ui-egui/locales/ru.toml): название программы и наши строки, которых там нет.
import re
ru = ROOT / 'crates/ui-egui/locales/ru.toml'
text = ru.read_text(encoding='utf-8')
KEY = re.compile(r'^("(?:[^"\\]|\\.)*")\s*=\s*(.*)$')
lines = text.split('\n')
have = set()
changed = 0
for i, line in enumerate(lines):
    m = KEY.match(line)
    if not m:
        continue
    have.add(m.group(1))
    if UPSTREAM_NAME in m.group(2):
        lines[i] = m.group(1) + ' = ' + m.group(2).replace(UPSTREAM_NAME, NAME)
        changed += 1
# Наши строки добавляются только в тот же раздел, где они лежали (разделы [..] каталога сохраняются).
extra = {}
section = ''
for line in (ROOT / 'studio/i18n/ru-extra.toml').read_text(encoding='utf-8').split('\n'):
    if line.startswith('['):
        section = line.strip()
        continue
    m = KEY.match(line)
    if m and m.group(1) not in have and '\n' not in line and not m.group(2).startswith('{'):
        have.add(m.group(1))
        extra.setdefault(section, []).append(m.group(1) + ' = ' + m.group(2).replace(UPSTREAM_NAME, NAME))
added = 0
out = []
section = ''
def flush(sec):
    global added
    rows = extra.pop(sec, [])
    added += len(rows)
    return rows
for line in lines:
    if line.startswith('['):
        while out and out[-1] == '':
            out.pop()
        out += flush(section) + ['']
        section = line.strip()
    out.append(line)
out += flush(section)
ru.write_text('\n'.join(out), encoding='utf-8')
done.append(f'+ переводы: название в {changed} строках, добавлено наших строк: {added} (не подошло по разделам: {sum(len(v) for v in extra.values())})')

# Слова общих элементов каркаса — по-русски (studio/bridge/framework_ru.rs и .tsv, одни на все наши программы).
for _e in ('rs', 'tsv'):
    shutil.copyfile(ROOT / f'studio/bridge/framework_ru.{_e}', ROOT / U / f'framework_ru.{_e}')
_c = (ROOT / 'crates/ui-egui/Cargo.toml').read_text(encoding='utf-8')
if 'craft-i18n' not in _c:
    _rev = re.search(r'^name = "craft-host"\n(?:.*\n)*?source = "git\+https://github\.com/storytold/craft-libs\?rev=([0-9a-f]{40})', (ROOT / 'Cargo.lock').read_text(encoding='utf-8'), re.M)
    if not _rev:
        stop('Cargo.lock', 'слова каркаса', 'не найдена ревизия craft-host')
    edit('crates/ui-egui/Cargo.toml', '\n[dependencies]\n', f'\n[dependencies]\ncraft-i18n = {{ git = "https://github.com/storytold/craft-libs", rev = "{_rev[1]}" }}\n', 'слова каркаса: зависимость')
edit(U + 'lib.rs', 'pub mod framework;\n', 'pub mod framework;\nmod framework_ru;\n', 'слова каркаса: модуль')
_p = ROOT / (U + 'framework.rs')
_s = _p.read_text(encoding='utf-8')
if 'framework_ru::words' in _s:
    done.append('= слова каркаса')
else:
    _s, _n = re.subn(r'Host::builder\((AppInfo \{[^{}]*\})\)', r'crate::framework_ru::words(Host::builder(\1))', _s)
    if _n != 1:
        stop(U + 'framework.rs', 'слова каркаса', f'мест: {_n}')
    _p.write_text(_s, encoding='utf-8')
    done.append('+ слова каркаса')

# === Фирменная тема внутри редактора ===

# Фирменная тема внутри редактора (studio/bridge/dwr_theme.rs, один на все наши программы): тёмная тема получает
# графитовые поверхности и приглушённый фиолетовый акцент, пока на странице выбрана «Фирменная».
U = 'crates/ui-egui/src/'
shutil.copyfile(ROOT / 'studio/bridge/dwr_theme.rs', ROOT / U / 'dwr_theme.rs')
edit(U + 'lib.rs', 'pub mod theme;\n', 'pub mod theme;\npub mod dwr_theme;\n', 'фирменная тема: модуль')
PAGE_BRAND = 'eframe::web_sys::window().and_then(|w| w.document()).and_then(|d| d.document_element()).is_some_and(|e| e.class_name().split_whitespace().any(|c| c == "studio-brand"))'


def brand_tokens(path, keep=(), **kinds):
    """Метод Tokens::brand(): каждое поле-цвет перекрашивается само (auto), кроме перечисленных."""
    s = (ROOT / path).read_text(encoding='utf-8')
    body = s.split('pub struct Tokens {', 1)[1].split('\n}', 1)[0]
    fields = [l.split(':')[0].replace('pub', '').strip() for l in body.splitlines() if l.strip().startswith('pub ') and l.strip().endswith(': Color32,')]
    how = {f: k for k, fs in kinds.items() for f in fs}
    lost = [f for f in list(how) + list(keep) if f not in fields]
    if lost or len(fields) < 15:
        stop(path, 'фирменная тема: цвета', f'нет полей: {lost}, всего {len(fields)}')
    fixed = {'solid': 'crate::dwr_theme::VIOLET', 'hover': 'crate::dwr_theme::VIOLET_HOVER', 'white': 'Color32::WHITE', 'ink': 'Color32::from_rgb(0x16, 0x12, 0x28)'}
    rows = ''.join(f'            {f}: ' + (fixed.get(how.get(f)) or f'crate::dwr_theme::{how.get(f, "auto")}(self.{f})') + ',\n' for f in fields if f not in keep)
    (ROOT / path).write_text(s + f"""
impl Tokens {{
    /// Эти же цвета в фирменной теме (crate::dwr_theme).
    pub(crate) fn brand(self) -> Self {{
        Tokens {{
{rows}            ..self
        }}
    }}
}}
""", encoding='utf-8')
    done.append(f'+ фирменная тема: {len(fields)} цветов')


brand_tokens(U + 'theme.rs', keep=('component', 'danger', 'success', 'warning', 'guide', 'padding_grip', 'padding_grip_border', 'shadow'), solid=('accent', 'menu_hover'), hover=('accent_hover', 'focus'), white=('accent_on',), vivid=('accent_text',), soft=('selected_row', 'selected_row_child'))
edit(U + 'theme.rs', '    pub fn dark() -> Self {\n', """    pub fn dark() -> Self {
        // Фирменная тема (crate::dwr_theme); посчитана один раз.
        static BRAND_TOKENS: std::sync::LazyLock<Tokens> = std::sync::LazyLock::new(|| Tokens::plain_dark().brand());
        if crate::dwr_theme::on() { *BRAND_TOKENS } else { Tokens::plain_dark() }
    }
    fn plain_dark() -> Self {
""", 'фирменная тема: тёмная палитра')
edit(U + 'framework.rs', '        let root = base_root().mode(mode).scale(Scale::new(self.ui.ui_scale.zoom)).direction(direction).ctrl_wheel_pinch(false);\n', """        let mut root = base_root().mode(mode).scale(Scale::new(self.ui.ui_scale.zoom)).direction(direction).ctrl_wheel_pinch(false);
        if crate::dwr_theme::on()
            && let Some(def) = crate::dwr_theme::theme("craft.pro")
        {
            root = root.library_theme(def);
        }
""", 'фирменная тема: корень')
edit(W + 'web.rs', '        self.fig.before_input(ctx);\n', '        if figcraft_ui_egui::dwr_theme::set(' + PAGE_BRAND + ') {\n            ctx.request_repaint();\n        }\n        self.fig.before_input(ctx);\n', 'фирменная тема: со страницы')
edit(U + 'theme.rs', '    v.text_cursor.stroke = Stroke::new(1.0, ACCENT);\n    v\n', '    v.text_cursor.stroke = Stroke::new(1.0, ACCENT);\n    crate::dwr_theme::visuals(&mut v);\n    v\n', 'фирменная тема: заголовки окон')

print('prepare.py:', NAME)
for d in done:
    print('  ', d)
