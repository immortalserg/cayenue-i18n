"""Optional language tab, installed separately from the CLI localizer."""
from pathlib import Path
import json
import sys
import subprocess

def inject(data):
    text = data.decode("utf-8")
    anchor = '        lytMain = QGridLayout(self)'
    if text.count(anchor) != 1:
        raise ValueError("Unsupported SettingsPanel layout")
    addition = '''        from pathlib import Path
        from runpy import run_path
        _i18n_dir = Path(__file__).resolve().parents[3] / ".cayenue-i18n" / "tool"
        run_path(str(_i18n_dir / "gui_integration.py"))["add_language_tab"](self.tab, _i18n_dir)

'''
    result = text.replace(anchor, addition + anchor).encode("utf-8")
    compile(result, "<language tab>", "exec")
    return result

LABELS = {
    "en": ("Language", "Interface language", "Apply on exit", "Language will be applied when Cayenue closes. Restart it afterwards.", "Cancel pending change"),
    "ru": ("Язык", "Язык интерфейса", "Применить при выходе", "Язык будет изменён при закрытии Cayenue. Затем запустите программу снова.", "Отменить изменение"),
    "fr": ("Langue", "Langue de l’interface", "Appliquer à la fermeture", "La langue sera appliquée à la fermeture de Cayenue. Relancez ensuite le logiciel.", "Annuler la modification"),
    "de": ("Sprache", "Oberflächensprache", "Beim Beenden anwenden", "Die Sprache wird beim Beenden von Cayenue geändert. Starten Sie es anschließend neu.", "Änderung abbrechen"),
    "lb": ("Sprooch", "Sprooch vun der Uewerfläch", "Beim Zoumaachen uwenden", "D’Sprooch gëtt beim Zoumaache vu Cayenue geännert. Start de Programm duerno nei.", "Ännerung ofbriechen"),
}

def add_language_tab(tab, tool):
    from PyQt6.QtWidgets import (QApplication, QWidget, QVBoxLayout, QLabel,
                                 QComboBox, QPushButton, QMessageBox)
    state = tool.parent
    root = state.parent / "cayenue"
    current = json.loads((state / "state.json").read_text()).get("language", "en")
    title, prompt, apply_label, notice, cancel_label = LABELS.get(current, LABELS["en"])
    page = QWidget(tab)
    layout = QVBoxLayout(page)
    layout.addWidget(QLabel(prompt))
    combo = QComboBox()
    for code, name in (("en", "English"), ("ru", "Русский"), ("fr", "Français"),
                       ("de", "Deutsch"), ("lb", "Lëtzebuergesch")):
        combo.addItem(name, code)
    combo.setCurrentIndex(max(0, combo.findData(current)))
    layout.addWidget(combo)
    button = QPushButton(apply_label)
    cancel = QPushButton(cancel_label)
    status = QLabel()
    status.setWordWrap(True)
    layout.addWidget(button)
    layout.addWidget(cancel)
    layout.addWidget(status)
    layout.addStretch()
    pending = {"language": None}
    def command(code):
        return [sys.executable, str(tool / "install.py"), code, "--path", str(root)]
    def schedule():
        code = combo.currentData()
        check = subprocess.run(command(code) + ["--dry-run"], capture_output=True, text=True)
        if check.returncode:
            QMessageBox.warning(page, title, check.stderr or check.stdout)
            return
        pending["language"] = code
        status.setText(notice)
    def clear():
        pending["language"] = None
        status.clear()
    def finish():
        if pending["language"] is None:
            return
        result = subprocess.run(command(pending["language"]), capture_output=True, text=True)
        (state / "last-language-change.log").write_text(result.stdout + result.stderr, encoding="utf-8")
        if result.returncode:
            QMessageBox.warning(page, title, result.stderr or result.stdout)
    button.clicked.connect(schedule)
    cancel.clicked.connect(clear)
    QApplication.instance().aboutToQuit.connect(finish)
    tab.addTab(page, title)
